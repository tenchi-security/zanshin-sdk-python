"""Legacy API payload and persistent-iterator regression tests."""

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import UUID

import httpx

from zanshinsdk.alerts_history import FilePersistentAlertsIterator
from zanshinsdk.client import Client
from zanshinsdk.common.enums import AlertSeverity, AlertState
from zanshinsdk.common.validators import validate_base_alert_filter
from zanshinsdk.following_alerts_history import FilePersistentFollowingAlertsIterator
from zanshinsdk.iterator import AbstractPersistentAlertsIterator, PersistenceEntry

ORG = "11111111-1111-4111-8111-111111111111"
TARGET = "22222222-2222-4222-8222-222222222222"
ALERT = "33333333-3333-4333-8333-333333333333"


class _ClientIOTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(
            os.environ,
            {
                "AWS_ACCESS_KEY_ID": "testing",
                "AWS_SECRET_ACCESS_KEY": "testing",
                "AWS_SESSION_TOKEN": "testing",
                "AWS_DEFAULT_REGION": "us-east-1",
                "AWS_EC2_METADATA_DISABLED": "true",
            },
            clear=True,
        )
        environment.start()
        self.addCleanup(environment.stop)
        network = patch(
            "socket.socket.connect",
            side_effect=AssertionError("SDK regression tests must not use the network"),
        )
        network.start()
        self.addCleanup(network.stop)
        self.client = Client(
            profile=None,
            api_key="test-api-key",
            api_url="https://sdk.example.test/base",
        )
        headers = dict(self.client._client.headers)
        self.client._client.close()
        self.requests = []
        self.responses = []
        self.client._client = httpx.Client(
            headers=headers, transport=httpx.MockTransport(self.respond)
        )
        self.addCleanup(self.client._client.close)

    def respond(self, request):
        self.requests.append(request)
        body = self.responses.pop(0) if self.responses else {"data": []}
        return httpx.Response(200, json=body)

    def assert_request(self, method, path, *, params=None, body=None):
        request = self.requests[-1]
        self.assertEqual(request.method, method)
        self.assertEqual(
            str(request.url).split("?")[0], "https://sdk.example.test/base" + path
        )
        self.assertEqual(dict(request.url.params), params or {})
        self.assertEqual(request.headers["Authorization"], "Bearer test-api-key")
        if body is None:
            self.assertEqual(request.content, b"")
        else:
            self.assertEqual(json.loads(request.content), body)


class TestLegacyOptionalPayloads(_ClientIOTests):
    def test_account_update_omits_absent_fields_but_preserves_explicit_empty_strings(
        self,
    ):
        cases = (
            ({}, {}),
            ({"name": "Renamed"}, {"name": "Renamed"}),
            (
                {"picture": "https://images.example.test/avatar.png"},
                {"picture": "https://images.example.test/avatar.png"},
            ),
            ({"name": "", "picture": ""}, {"name": "", "picture": ""}),
        )
        for arguments, expected in cases:
            with self.subTest(arguments=arguments):
                self.responses = [{"id": TARGET, **expected}]
                self.assertEqual(
                    self.client.update_me(**arguments), {"id": TARGET, **expected}
                )
                self.assert_request("PUT", "/me", body=expected)

    def test_first_pages_do_not_send_a_null_or_stale_cursor(self):
        cases = (
            ("iter_invites", (), "/me/invites"),
            ("iter_api_keys", (), "/me/apikeys"),
            ("iter_organizations", (), "/organizations"),
            ("iter_organization_members", (ORG,), f"/organizations/{ORG}/members"),
            (
                "iter_organization_members_invites",
                (ORG,),
                f"/organizations/{ORG}/invites",
            ),
            ("iter_organization_followers", (ORG,), f"/organizations/{ORG}/followers"),
            (
                "iter_organization_follower_requests",
                (ORG,),
                f"/organizations/{ORG}/followers/requests",
            ),
            ("iter_organization_following", (ORG,), f"/organizations/{ORG}/following"),
            (
                "iter_organization_scan_targets",
                (ORG,),
                f"/organizations/{ORG}/scantargets",
            ),
            (
                "iter_organization_scan_target_groups",
                (ORG,),
                f"/organizations/{ORG}/scantargetgroups",
            ),
        )
        for name, arguments, path in cases:
            with self.subTest(method=name):
                self.requests.clear()
                self.assertEqual(
                    list(getattr(self.client, name)(*arguments, size=17)), []
                )
                self.assertEqual(len(self.requests), 1)
                self.assert_request("GET", path, params={"size": "17"})

    def test_cursor_pagination_retains_size_and_returns_every_item(self):
        self.responses = [
            {"data": [{"id": TARGET}], "cursor": "opaque-next"},
            {"data": [{"id": ALERT}]},
        ]
        self.assertEqual(
            list(self.client.iter_organization_scan_targets(ORG, size=1)),
            [{"id": TARGET}, {"id": ALERT}],
        )
        self.assertEqual(len(self.requests), 2)
        self.assertEqual(dict(self.requests[0].url.params), {"size": "1"})
        self.assert_request(
            "GET",
            f"/organizations/{ORG}/scantargets",
            params={"size": "1", "cursor": "opaque-next"},
        )

    def test_unfiltered_alert_pages_send_only_requested_page_size(self):
        for name, path in (
            ("iter_alerts", f"/organizations/{ORG}/alerts"),
            ("iter_following_alerts", f"/organizations/{ORG}/followings/alerts"),
        ):
            with self.subTest(method=name):
                self.assertEqual(list(getattr(self.client, name)(ORG, size=23)), [])
                self.assert_request("POST", path, params={"size": "23"}, body={})

    def test_alert_filter_sequences_preserve_all_values_without_modifying_inputs(self):
        cases = (
            (
                "iter_alerts",
                "scan_target_ids",
                "scan_target_tags",
                "scanTargetIds",
                "scanTargetTags",
                f"/organizations/{ORG}/alerts",
            ),
            (
                "iter_following_alerts",
                "following_ids",
                "following_tags",
                "followingIds",
                "followingTags",
                f"/organizations/{ORG}/followings/alerts",
            ),
        )
        for name, id_argument, tag_argument, id_field, tag_field, path in cases:
            with self.subTest(method=name):
                ids = [UUID(TARGET), ALERT]
                tags = ["production", "shared"]
                states = [AlertState.OPEN, AlertState.CLOSED]
                severities = [AlertSeverity.HIGH, AlertSeverity.CRITICAL]
                arguments = {
                    id_argument: ids,
                    tag_argument: tags,
                    "states": states,
                    "severities": severities,
                }
                self.assertEqual(
                    list(getattr(self.client, name)(ORG, size=13, **arguments)), []
                )
                self.assert_request(
                    "POST",
                    path,
                    params={"size": "13"},
                    body={
                        id_field: [TARGET, ALERT],
                        tag_field: ["production", "shared"],
                        "states": ["OPEN", "CLOSED"],
                        "severities": ["HIGH", "CRITICAL"],
                    },
                )
                self.assertEqual(ids, [UUID(TARGET), ALERT])
                self.assertEqual(tags, ["production", "shared"])
                self.assertEqual(states, [AlertState.OPEN, AlertState.CLOSED])
                self.assertEqual(
                    severities, [AlertSeverity.HIGH, AlertSeverity.CRITICAL]
                )

    def test_empty_alert_filter_sequences_are_omitted(self):
        for name, id_argument, tag_argument, path in (
            (
                "iter_alerts",
                "scan_target_ids",
                "scan_target_tags",
                f"/organizations/{ORG}/alerts",
            ),
            (
                "iter_following_alerts",
                "following_ids",
                "following_tags",
                f"/organizations/{ORG}/followings/alerts",
            ),
        ):
            with self.subTest(method=name):
                arguments = {
                    id_argument: [],
                    tag_argument: [],
                    "states": [],
                    "severities": [],
                    "rules": [],
                }
                self.assertEqual(
                    list(getattr(self.client, name)(ORG, size=10, **arguments)), []
                )
                self.assert_request("POST", path, params={"size": "10"}, body={})

    def test_grouped_alerts_without_optional_size_or_filters(self):
        self.assertEqual(list(self.client.iter_grouped_alerts(ORG, size=None)), [])
        self.assert_request("POST", f"/organizations/{ORG}/alerts/rules", body={})
        self.assertEqual(
            list(self.client.iter_grouped_following_alerts(ORG, size=11)), []
        )
        self.assert_request(
            "POST",
            f"/organizations/{ORG}/followings/alerts/rules",
            params={"size": "11"},
            body={},
        )

    def test_grouped_filters_accept_lists_and_do_not_require_sorting(self):
        for name, arguments, expected, path in (
            (
                "iter_grouped_alerts",
                {
                    "scan_target_ids": [TARGET],
                    "scan_target_tags": ["production", "shared"],
                },
                {"scanTargetIds": [TARGET], "scanTargetTags": ["production", "shared"]},
                f"/organizations/{ORG}/alerts/rules",
            ),
            (
                "iter_grouped_following_alerts",
                {"following_ids": [TARGET], "following_tags": ["production", "shared"]},
                {"followingIds": [TARGET], "followingTags": ["production", "shared"]},
                f"/organizations/{ORG}/followings/alerts/rules",
            ),
        ):
            with self.subTest(method=name):
                self.assertEqual(
                    list(getattr(self.client, name)(ORG, size=12, **arguments)), []
                )
                self.assert_request("POST", path, params={"size": "12"}, body=expected)

    def test_alert_update_does_not_overwrite_unrequested_fields(self):
        for state, labels, comment, expected in (
            (None, None, None, {}),
            (None, None, "reviewed", {"comment": "reviewed"}),
            (AlertState.CLOSED, None, None, {"state": "CLOSED"}),
            (None, ["triaged"], None, {"labels": ["triaged"]}),
        ):
            with self.subTest(expected=expected):
                self.responses = [{"id": ALERT}]
                result = self.client.update_alert(
                    ORG, TARGET, ALERT, state=state, labels=labels, comment=comment
                )
                self.assertEqual(result, {"id": ALERT})
                self.assert_request(
                    "PUT",
                    f"/organizations/{ORG}/scantargets/{TARGET}/alerts/{ALERT}",
                    body=expected,
                )

    def test_summary_without_kind_or_severity_filters_does_not_narrow_results(self):
        for name, arguments, expected, path in (
            (
                "get_scan_targets_following_summary",
                {"following_ids": [TARGET]},
                {"followingIds": [TARGET]},
                f"/organizations/{ORG}/followings/summaries/scantargets/details",
            ),
            (
                "get_scan_target_detail_summary",
                {"scan_target_ids": [TARGET]},
                {"scanTargetIds": [TARGET]},
                f"/organizations/{ORG}/summaries/scantargets/details",
            ),
        ):
            with self.subTest(method=name):
                self.responses = [{"count": 7}]
                self.assertEqual(
                    getattr(self.client, name)(ORG, **arguments), {"count": 7}
                )
                self.assert_request("POST", path, body=expected)
                getattr(self.client, name)(
                    ORG, scan_target_kinds=[], alert_severities=[]
                )
                self.assert_request("POST", path, body={})


class TestFilterSequenceValidation(unittest.TestCase):
    def test_state_and_severity_sequences_are_serialized_and_original_body_is_independent(
        self,
    ):
        original = {"selection": {"rules": ["rule-one"]}}
        states = [AlertState.OPEN, AlertState.CLOSED]
        severities = (AlertSeverity.HIGH, AlertSeverity.CRITICAL)
        result = validate_base_alert_filter(
            original, states=states, severities=severities
        )
        self.assertEqual(
            result,
            {
                "selection": {"rules": ["rule-one"]},
                "states": ["OPEN", "CLOSED"],
                "severities": ["HIGH", "CRITICAL"],
            },
        )
        result["selection"]["rules"].append("rule-two")
        self.assertEqual(original, {"selection": {"rules": ["rule-one"]}})
        self.assertEqual(states, [AlertState.OPEN, AlertState.CLOSED])
        self.assertEqual(severities, (AlertSeverity.HIGH, AlertSeverity.CRITICAL))

    def test_invalid_sequence_members_raise_instead_of_sending_partial_filters(self):
        for arguments in (
            {"states": [AlertState.OPEN, "CLOSED"]},
            {"severities": [AlertSeverity.HIGH, "CRITICAL"]},
        ):
            with self.subTest(arguments=arguments), self.assertRaises(TypeError):
                validate_base_alert_filter({}, **arguments)


class _MemoryAlertsIterator(AbstractPersistentAlertsIterator):
    def __init__(self, client, record, events):
        super().__init__(
            "scan_target_ids", client, ORG, filter_ids=[TARGET], cursor="initial"
        )
        self.record = record
        self.events = events
        self.load_count = 0
        self.alert_load_count = 0
        self.saved = None

    def _load(self):
        self.load_count += 1
        return self.record

    def _load_alerts(self):
        self.alert_load_count += 1
        return iter(self.events)

    def _save(self):
        self.saved = self.persistence_entry.cursor


class TestPersistentIteratorRegressions(_ClientIOTests):
    def test_matching_checkpoint_accepts_uuid_objects_and_is_loaded_only_once(self):
        record = PersistenceEntry(UUID(ORG), [UUID(TARGET)], cursor="saved")
        iterator = _MemoryAlertsIterator(self.client, record, [])
        self.assertIs(iterator.persistence_entry, record)
        self.assertIs(iterator.persistence_entry, record)
        self.assertEqual(iterator.load_count, 1)
        self.assertEqual(iterator.persistence_entry.cursor, "saved")

    def test_multiple_next_calls_reuse_loaded_alerts_and_advance_checkpoint(self):
        events = [{"id": TARGET, "cursor": "first"}, {"id": ALERT, "cursor": "second"}]
        iterator = _MemoryAlertsIterator(self.client, None, events)
        self.assertEqual(next(iterator), events[0])
        self.assertEqual(iterator.persistence_entry.cursor, "first")
        self.assertEqual(next(iterator), events[1])
        self.assertEqual(iterator.persistence_entry.cursor, "second")
        self.assertEqual(iterator.alert_load_count, 1)
        self.assertEqual(iterator.load_count, 1)
        iterator.save()
        self.assertEqual(iterator.saved, "second")
        with self.assertRaises(StopIteration):
            next(iterator)
        self.assertEqual(iterator.persistence_entry.cursor, "second")
        self.assertEqual(iterator.alert_load_count, 1)

    def test_reset_reloads_persistence_and_alert_source(self):
        record = PersistenceEntry(ORG, [TARGET], cursor="saved")
        iterator = _MemoryAlertsIterator(self.client, record, [{"cursor": "first"}])
        next(iterator)
        iterator.load()
        iterator.events = [{"cursor": "second"}]
        self.assertEqual(next(iterator), {"cursor": "second"})
        self.assertEqual(iterator.persistence_entry.cursor, "second")
        self.assertEqual(iterator.load_count, 2)
        self.assertEqual(iterator.alert_load_count, 2)

    def test_history_files_without_cursor_use_initial_scope_and_cursor(self):
        cases = (
            (FilePersistentAlertsIterator, "scan_target_ids"),
            (FilePersistentFollowingAlertsIterator, "following_ids"),
        )
        with TemporaryDirectory() as directory:
            for iterator_class, filter_name in cases:
                with self.subTest(iterator=iterator_class.__name__):
                    path = Path(directory) / f"{filter_name}.json"
                    path.write_text(
                        json.dumps({"organization_id": ALERT, filter_name: TARGET}),
                        encoding="utf-8",
                    )
                    iterator = iterator_class(
                        filename=str(path),
                        client=self.client,
                        organization_id=ORG,
                        cursor="initial",
                        **{filter_name: [TARGET]},
                    )
                    self.assertIsNone(iterator._load())
                    self.assertEqual(iterator.persistence_entry.organization_id, ORG)
                    self.assertEqual(iterator.persistence_entry.filter_ids, [TARGET])
                    self.assertEqual(iterator.persistence_entry.cursor, "initial")
                    self.assertEqual(self.requests, [])

    def test_history_iterators_roundtrip_checkpoint_and_resume_without_replaying(self):
        cases = (
            (
                FilePersistentAlertsIterator,
                "scan_target_ids",
                "scanTargetIds",
                "/alerts/history",
            ),
            (
                FilePersistentFollowingAlertsIterator,
                "following_ids",
                "followingIds",
                "/alerts/history/following",
            ),
        )
        with TemporaryDirectory() as directory:
            for iterator_class, filter_name, body_field, path in cases:
                for scope, filter_ids in (
                    ("single", [TARGET]),
                    ("multiple", [TARGET, ALERT]),
                    ("empty", []),
                    ("uuid_objects", [UUID(TARGET), UUID(ALERT)]),
                ):
                    with self.subTest(iterator=iterator_class.__name__, scope=scope):
                        filename = Path(directory) / f"{filter_name}-{scope}.json"
                        serialized_ids = [str(filter_id) for filter_id in filter_ids]
                        arguments = {
                            "filename": str(filename),
                            "client": self.client,
                            "organization_id": UUID(ORG),
                            filter_name: filter_ids,
                        }
                        iterator = iterator_class(**arguments)
                        self.responses = [
                            {"data": [{"cursor": "first"}, {"cursor": "second"}]},
                            {"data": []},
                        ]
                        self.assertEqual(next(iterator), {"cursor": "first"})
                        self.assertEqual(next(iterator), {"cursor": "second"})
                        iterator.save()
                        self.assertEqual(
                            json.loads(filename.read_text(encoding="utf-8")),
                            {
                                "organization_id": ORG,
                                filter_name: ",".join(serialized_ids),
                                "cursor": "second",
                            },
                        )
                        with self.assertRaises(StopIteration):
                            next(iterator)
                        resumed = iterator_class(**arguments)
                        self.assertEqual(resumed.persistence_entry.organization_id, ORG)
                        self.assertEqual(
                            resumed.persistence_entry.filter_ids, serialized_ids
                        )
                        self.assertEqual(resumed.persistence_entry.cursor, "second")
                        self.assertEqual(list(resumed), [])
                        expected_body = {
                            "organizationId": ORG,
                            "pageSize": 100,
                            "cursor": "second",
                        }
                        if serialized_ids:
                            expected_body[body_field] = serialized_ids
                        self.assert_request("POST", path, body=expected_body)

    def test_history_loads_comma_and_legacy_whitespace_filters_and_saves_canonical_format(
        self,
    ):
        cases = (
            (
                FilePersistentAlertsIterator,
                "scan_target_ids",
                "scanTargetIds",
                "/alerts/history",
            ),
            (
                FilePersistentFollowingAlertsIterator,
                "following_ids",
                "followingIds",
                "/alerts/history/following",
            ),
        )
        formats = (
            ("commas", f"{TARGET},{ALERT}", [TARGET, ALERT]),
            ("spaces", f"{TARGET} {ALERT}", [TARGET, ALERT]),
            ("whitespace", f"\t{TARGET}\n {ALERT}\r\n", [TARGET, ALERT]),
            ("mixed", f" {TARGET}, \t{ALERT}\n", [TARGET, ALERT]),
            ("empty", "", []),
            ("empty_whitespace", " \t\n", []),
        )
        with TemporaryDirectory() as directory:
            for iterator_class, filter_name, body_field, path in cases:
                for format_name, stored_ids, expected_ids in formats:
                    with self.subTest(
                        iterator=iterator_class.__name__, format=format_name
                    ):
                        filename = Path(directory) / f"{filter_name}-{format_name}.json"
                        checkpoint = {
                            "organization_id": ORG,
                            filter_name: stored_ids,
                            "cursor": "saved",
                        }
                        filename.write_text(json.dumps(checkpoint), encoding="utf-8")
                        arguments = {
                            "filename": str(filename),
                            "client": self.client,
                            "organization_id": ORG,
                            filter_name: expected_ids,
                        }
                        iterator = iterator_class(**arguments)
                        self.assertEqual(
                            iterator.persistence_entry.organization_id, ORG
                        )
                        self.assertEqual(
                            iterator.persistence_entry.filter_ids, expected_ids
                        )
                        self.assertEqual(iterator.persistence_entry.cursor, "saved")
                        self.assertEqual(list(iterator), [])
                        expected_body = {
                            "organizationId": ORG,
                            "pageSize": 100,
                            "cursor": "saved",
                        }
                        if expected_ids:
                            expected_body[body_field] = expected_ids
                        self.assert_request("POST", path, body=expected_body)
                        iterator.save()
                        checkpoint[filter_name] = ",".join(expected_ids)
                        self.assertEqual(
                            json.loads(filename.read_text(encoding="utf-8")), checkpoint
                        )
                        resumed = iterator_class(**arguments)
                        self.assertEqual(
                            resumed.persistence_entry.filter_ids, expected_ids
                        )
                        self.assertEqual(resumed.persistence_entry.cursor, "saved")
