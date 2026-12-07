import json
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import httpx

from zanshinsdk import Client
from zanshinsdk.tests import test_live_organizations as live_reads
from zanshinsdk.tests.test_live_organizations import (
    LIVE_READ_EXCLUSIONS,
    READ_METHODS,
    READ_POST_PATH,
)

ORGANIZATION_ID = "00000000-0000-4000-8000-000000000001"
RESOURCE_ID = "00000000-0000-4000-8000-000000000002"


class TestLiveReadHarness(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {}, clear=True):
            client = Client(
                profile=None,
                api_key="fixture-key",
                api_url="https://example.test",
            )
        client._client.close()
        self.addCleanup(client.close)
        self.checks = live_reads.TestLiveOrganizations()
        self.checks.client = client
        self.checks.samples = {}
        self.requests = []

    def install_transport(self, handler):
        def handle(request):
            self.requests.append(request)
            return handler(request)

        self.checks.client._client = httpx.Client(
            base_url="https://example.test",
            transport=httpx.MockTransport(handle),
        )

    def test_all_public_read_methods_have_cases(self):
        methods = {
            name
            for name in dir(Client)
            if name.startswith(("get_", "iter_")) and callable(getattr(Client, name))
        }
        self.assertEqual(set(READ_METHODS) | set(LIVE_READ_EXCLUSIONS), methods)
        self.assertFalse(set(READ_METHODS) & set(LIVE_READ_EXCLUSIONS))
        self.assertEqual(len(READ_METHODS), len(set(READ_METHODS)))

    def test_every_registered_method_reaches_a_read_only_route(self):
        def argument(method_name, name):
            if name == "body":
                return {}
            if name == "questionnaire_version":
                return 1
            if name == "organization_id":
                return ORGANIZATION_ID
            if name == "email":
                return "fixture@example.test"
            return RESOURCE_ID

        with patch.object(self.checks, "_argument", side_effect=argument):
            for method_name in READ_METHODS:
                with self.subTest(method=method_name):
                    arguments = self.checks._arguments(method_name)
                    payload = {"id": ORGANIZATION_ID, "name": "Nice Rock"}
                    if method_name.startswith("iter_"):
                        if (
                            "size" in arguments
                            or "page_size" in arguments
                            or method_name == "iter_organization_scan_target_scans"
                        ):
                            payload = {"data": []}
                        else:
                            payload = []
                    self.install_transport(
                        lambda request, payload=payload: httpx.Response(
                            200, json=payload
                        )
                    )
                    try:
                        self.checks._check_method(method_name)
                    finally:
                        self.checks.client._client.close()

    def test_stops_before_third_request_and_advances_cursor(self):
        def handler(request):
            cursor = request.url.params.get("cursor")
            return httpx.Response(
                200,
                json={
                    "data": [{"id": RESOURCE_ID}],
                    "cursor": "second" if cursor is None else "third",
                },
            )

        self.install_transport(handler)
        result = self.checks._read("iter_organizations", {"size": 2})
        self.assertEqual(len(result), 2)
        self.assertEqual(len(self.requests), 2)
        self.assertNotIn("cursor", self.requests[0].url.params)
        self.assertEqual(self.requests[1].url.params["cursor"], "second")

    def test_overtime_summaries_send_required_filters(self):
        self.install_transport(lambda request: httpx.Response(200, json={}))
        methods = [name for name in READ_METHODS if name.endswith("_overtime_summary")]
        with (
            patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}),
            patch.object(live_reads, "datetime") as clock,
        ):
            clock.now.return_value = datetime(2026, 1, 2, tzinfo=timezone.utc)
            for name in methods:
                with self.subTest(method=name):
                    self.checks._check_method(name)
                    body = json.loads(self.requests[-1].content)
                    expected = {"dates": ["2026-01-01", "2026-01-02"]}
                    if "compliance" in name:
                        expected["compliance"] = {
                            "id": "ciscontrols",
                            "version": "8.0",
                        }
                    self.assertEqual(body, expected)

    def test_compliance_detail_summaries_send_required_framework(self):
        self.install_transport(lambda request: httpx.Response(200, json={}))
        with patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}):
            for name in (
                "get_compliance_detail_summary",
                "get_following_compliance_detail_summary",
            ):
                with self.subTest(method=name):
                    self.checks._check_method(name)
                    self.assertEqual(
                        json.loads(self.requests[-1].content),
                        {"compliance": {"id": "ciscontrols", "version": "8.0"}},
                    )

    def test_assessments_send_required_filters_and_select_received_assessments(self):
        self.install_transport(lambda request: httpx.Response(200, json={"data": []}))
        with patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}):
            self.checks._check_method("iter_assessments")
        self.assertEqual(
            json.loads(self.requests[0].content),
            {"questionnaireIds": [], "statuses": [], "senderIds": []},
        )

    def test_following_token_accepts_raw_uuid_response(self):
        self.install_transport(
            lambda request: httpx.Response(200, text=ORGANIZATION_ID)
        )
        with patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}):
            self.checks._check_method("get_organization_following_request_token")
        self.assertEqual(len(self.requests), 1)

    def test_short_listing_stops_naturally(self):
        self.install_transport(lambda request: httpx.Response(200, json={"data": []}))
        self.assertEqual(self.checks._read("iter_organizations", {"size": 2}), [])
        self.assertEqual(len(self.requests), 1)

    def test_page_size_is_checked(self):
        self.install_transport(
            lambda request: httpx.Response(200, json={"data": [{}, {}, {}]})
        )
        with self.assertRaises(AssertionError):
            self.checks._read("iter_organizations", {"size": 2})

    def test_invalid_page_shape_fails(self):
        self.install_transport(lambda request: httpx.Response(200, json="invalid"))
        with self.assertRaises(AssertionError):
            self.checks._read("iter_organizations", {"size": 2})

    def test_direct_document_array_is_not_treated_as_a_sized_page(self):
        documents = [{"id": RESOURCE_ID}] * 3
        self.install_transport(lambda request: httpx.Response(200, json=documents))
        self.assertEqual(self.checks._read("iter_documents", {"size": 2}), documents)
        self.assertEqual(len(self.requests), 1)

    def test_repeated_cursor_fails(self):
        self.install_transport(
            lambda request: httpx.Response(
                200, json={"data": [{"id": RESOURCE_ID}], "cursor": "same"}
            )
        )
        with self.assertRaises(ValueError):
            self.checks._read("iter_organizations", {"size": 2})
        self.assertEqual(len(self.requests), 2)

    def test_history_cursor_pagination_is_bounded(self):
        def handler(request):
            return httpx.Response(
                200, json={"data": [{"cursor": str(len(self.requests))}]}
            )

        self.install_transport(handler)
        result = self.checks._read(
            "iter_alerts_history",
            {"organization_id": ORGANIZATION_ID, "page_size": 2},
        )
        self.assertEqual(len(result), 2)
        self.assertEqual(len(self.requests), 2)
        self.assertIn(b'"cursor":"1"', self.requests[1].content)

    def test_numeric_history_pagination_is_bounded(self):
        self.install_transport(
            lambda request: httpx.Response(
                200, json={"data": [{"id": RESOURCE_ID}], "total": 300}
            )
        )
        result = self.checks._read(
            "iter_alert_history", {"alert_id": RESOURCE_ID, "page_size": 100}
        )
        self.assertEqual(len(result), 2)
        self.assertEqual(
            [request.url.params["page"] for request in self.requests], ["1", "2"]
        )

    def test_http_errors_are_not_skipped(self):
        self.install_transport(lambda request: httpx.Response(403, json={}))
        with self.assertRaises(httpx.HTTPStatusError):
            self.checks._read("iter_organizations", {"size": 2})

    def test_mutation_is_blocked_before_transport(self):
        self.install_transport(lambda request: httpx.Response(200, json={}))
        with self.assertRaises(AssertionError):
            self.checks._read(
                "delete_organization", {"organization_id": ORGANIZATION_ID}
            )
        self.assertEqual(self.requests, [])
        for path in (
            f"/organizations/{ORGANIZATION_ID}/alerts/status/batch",
            f"/organizations/{ORGANIZATION_ID}/assessments/{RESOURCE_ID}/status",
            "/me/apikeys",
        ):
            self.assertIsNone(READ_POST_PATH.fullmatch(path))

    def test_empty_parent_listing_skips_dependent_read(self):
        self.install_transport(lambda request: httpx.Response(200, json={"data": []}))
        with patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}):
            with self.assertRaises(unittest.SkipTest):
                self.checks._arguments("get_organization_member")

    def test_parent_listing_sample_is_cached(self):
        self.install_transport(
            lambda request: httpx.Response(200, json={"data": [{"id": RESOURCE_ID}]})
        )
        first = self.checks._resource("iter_documents")
        self.assertEqual(self.checks._resource("iter_documents"), first)
        self.assertEqual(len(self.requests), 1)

    def test_missing_identifier_reports_field_names_not_values(self):
        self.install_transport(
            lambda request: httpx.Response(
                200, json={"data": [{"documentId": "private-value"}]}
            )
        )
        with self.assertRaises(AssertionError) as raised:
            self.checks._resource("iter_documents")
        self.assertIn("available fields: documentId", str(raised.exception))
        self.assertNotIn("private-value", str(raised.exception))

    def test_nice_rock_is_selected_without_unbounded_discovery(self):
        self.install_transport(
            lambda request: httpx.Response(
                200, json={"data": [{"id": ORGANIZATION_ID, "name": "Nice Rock"}]}
            )
        )
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(self.checks._organization_id(), ORGANIZATION_ID)
        self.assertEqual(len(self.requests), 1)

    def test_explicit_organization_id_does_not_list_organizations(self):
        with patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}):
            self.assertEqual(self.checks._organization_id(), ORGANIZATION_ID)
        self.assertEqual(self.requests, [])

    def test_explicit_organization_id_accepts_a_different_name(self):
        self.install_transport(
            lambda request: httpx.Response(
                200, json={"id": ORGANIZATION_ID, "name": "Fixture Organization"}
            )
        )
        with patch.dict(os.environ, {}, clear=True):
            os.environ["ZANSHIN_LIVE_ORGANIZATION_ID"] = ORGANIZATION_ID
            self.checks._check_method("get_organization")
        self.assertEqual(len(self.requests), 1)

    def test_configured_name_is_used_for_discovery(self):
        self.install_transport(
            lambda request: httpx.Response(
                200,
                json={
                    "data": [{"id": ORGANIZATION_ID, "name": "Fixture Organization"}]
                },
            )
        )
        with patch.dict(os.environ, {}, clear=True):
            os.environ["ZANSHIN_LIVE_ORGANIZATION_NAME"] = "Fixture Organization"
            self.assertEqual(self.checks._organization_id(), ORGANIZATION_ID)

    def test_configured_name_mismatch_fails(self):
        self.install_transport(
            lambda request: httpx.Response(
                200, json={"id": ORGANIZATION_ID, "name": "Other Organization"}
            )
        )
        with patch.dict(
            os.environ,
            {
                "ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID,
                "ZANSHIN_LIVE_ORGANIZATION_NAME": "Fixture Organization",
            },
        ):
            with self.assertRaises(AssertionError):
                self.checks._check_method("get_organization")

    def test_arguments_for_every_case_resolve_from_parent_samples(self):
        def sample(method_name):
            return [
                {
                    "id": RESOURCE_ID,
                    "userId": RESOURCE_ID,
                    "slot": "2026-01-01T00:00:00Z",
                    "name": "Nice Rock",
                    "email": "fixture@example.test",
                    "token": RESOURCE_ID,
                    "version": 1,
                    "kind": "GWORKSPACE",
                }
            ]

        with (
            patch.dict(
                os.environ,
                {
                    "ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID,
                    "ZANSHIN_LIVE_ATTACHMENT_ID": RESOURCE_ID,
                    "ZANSHIN_LIVE_BUSINESS_SEARCH_TERM": "fixture",
                },
            ),
            patch.object(self.checks, "_sample", side_effect=sample),
        ):
            for method_name in READ_METHODS:
                with self.subTest(method=method_name):
                    try:
                        arguments = self.checks._arguments(method_name)
                    except unittest.SkipTest:
                        self.assertIn(
                            method_name,
                            {
                                "get_scan_target_group_oauth_link",
                                "get_scan_target_group_script",
                                "iter_scan_target_group_compartments",
                            },
                        )
                    else:
                        self.assertIsInstance(arguments, dict)

    def test_member_get_uses_user_id_from_listing(self):
        def handler(request):
            if request.url.path.endswith("/members"):
                return httpx.Response(200, json={"data": [{"userId": RESOURCE_ID}]})
            self.assertTrue(request.url.path.endswith(f"/members/{RESOURCE_ID}"))
            return httpx.Response(200, json={"userId": RESOURCE_ID})

        self.install_transport(handler)
        with patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}):
            self.checks._check_method("get_organization_member")
        self.assertEqual(len(self.requests), 2)

    def test_scan_get_uses_slot_from_listing(self):
        slot = "2026-01-01T00:00:00Z"

        def handler(request):
            if request.url.path.endswith("/scantargets"):
                return httpx.Response(200, json={"data": [{"id": RESOURCE_ID}]})
            if request.url.path.endswith("/scans"):
                return httpx.Response(200, json={"data": [{"slot": slot}]})
            self.assertTrue(request.url.path.endswith(f"/scans/{slot}"))
            return httpx.Response(200, json={"slot": slot})

        self.install_transport(handler)
        with patch.dict(os.environ, {"ZANSHIN_LIVE_ORGANIZATION_ID": ORGANIZATION_ID}):
            self.checks._check_method("get_organization_scan_target_scan")
        self.assertEqual(len(self.requests), 3)
