import unittest
from unittest.mock import Mock, patch

import zanshinsdk

ORG = "11111111-1111-4111-8111-111111111111"
ITEM = "22222222-2222-4222-8222-222222222222"
OTHER = "33333333-3333-4333-8333-333333333333"
DATE_FIELDS = (
    "opened_at_start",
    "opened_at_end",
    "resolved_at_start",
    "resolved_at_end",
    "created_at_start",
    "created_at_end",
    "updated_at_start",
    "updated_at_end",
)


class TestClientFilters(unittest.TestCase):
    def setUp(self):
        with patch.dict("zanshinsdk.client.environ", {}, clear=True):
            self.client = zanshinsdk.Client(
                profile=None, api_key="test", api_url="https://api.example.test"
            )
        self.response = Mock()
        self.response.json.return_value = {"data": [{"id": ITEM}]}
        self.client._request = Mock(return_value=self.response)

    def tearDown(self):
        self.client._client.close()

    def assert_dates(self, body):
        for name in (
            "openedAtStart",
            "openedAtEnd",
            "resolvedAtStart",
            "resolvedAtEnd",
            "createdAtStart",
            "createdAtEnd",
            "updatedAtStart",
            "updatedAtEnd",
        ):
            with self.subTest(date_filter=name):
                self.assertEqual(body[name], "2026-10-21T00:00:00")

    def test_alert_filter_accepts_plain_tags_and_all_documented_fields(self):
        dates = {name: "2026-10-21" for name in DATE_FIELDS}
        result = self.client._get_alerts_page(
            ORG,
            scan_target_ids=ITEM,
            scan_target_tags="production",
            include_empty_scan_target_tags=False,
            rules=["rule-a"],
            states=zanshinsdk.AlertState.OPEN,
            severities=zanshinsdk.AlertSeverity.HIGH,
            lang=zanshinsdk.Language.EN_US,
            search="database",
            cursor="next",
            order=zanshinsdk.AlertOrder.SEVERITY,
            sort=zanshinsdk.SortOrder.DESC,
            size=25,
            **dates,
        )
        self.assertEqual(result, {"data": [{"id": ITEM}]})
        self.client._request.assert_called_once()
        args, kwargs = self.client._request.call_args
        self.assertEqual(args, ("POST", f"/organizations/{ORG}/alerts"))
        self.assertEqual(kwargs["params"], {"size": 25, "cursor": "next"})
        body = kwargs["body"]
        self.assertEqual(body["scanTargetIds"], [ITEM])
        self.assertEqual(body["scanTargetTags"], ["production"])
        self.assertIs(body["includeEmptyScanTargetTags"], False)
        self.assertEqual(body["rules"], ["rule-a"])
        self.assertEqual(body["states"], ["OPEN"])
        self.assertEqual(body["severities"], ["HIGH"])
        self.assertEqual(body["lang"], "en-US")
        self.assertEqual(body["search"], "database")
        self.assertEqual(body["order"], "severity")
        self.assertEqual(body["sort"], "DESC")
        self.assert_dates(body)

    def test_following_alert_filter_accepts_plain_tags_and_all_dates(self):
        dates = {name: "2026-10-21" for name in DATE_FIELDS}
        self.client._get_following_alerts_page(
            ORG,
            following_ids=ITEM,
            following_tags="priority",
            include_empty_following_tags=False,
            rules=["rule-a"],
            states=zanshinsdk.AlertState.OPEN,
            severities=zanshinsdk.AlertSeverity.CRITICAL,
            lang=zanshinsdk.Language.PT_BR,
            search="endpoint",
            cursor="next",
            order=zanshinsdk.AlertOrder.UPDATED_AT,
            sort=zanshinsdk.SortOrder.ASC,
            size=50,
            **dates,
        )
        args, kwargs = self.client._request.call_args
        self.assertEqual(args, ("POST", f"/organizations/{ORG}/followings/alerts"))
        self.assertEqual(kwargs["params"], {"size": 50, "cursor": "next"})
        body = kwargs["body"]
        self.assertEqual(body["followingIds"], [ITEM])
        self.assertEqual(body["followingTags"], ["priority"])
        self.assertIs(body["includeEmptyFollowingTags"], False)
        self.assertEqual(body["rules"], ["rule-a"])
        self.assertEqual(body["states"], ["OPEN"])
        self.assertEqual(body["severities"], ["CRITICAL"])
        self.assertEqual(body["lang"], "pt-BR")
        self.assertEqual(body["order"], "updatedAt")
        self.assertEqual(body["sort"], "ASC")
        self.assert_dates(body)

    def test_grouped_alert_filter_encodes_selected_targets_and_sorting(self):
        self.client._get_grouped_alerts_page(
            ORG,
            scan_target_ids=ITEM,
            scan_target_tags="production",
            include_empty_scan_target_tags=False,
            order=zanshinsdk.GroupedAlertOrder.TOTAL,
            sort=zanshinsdk.SortOrder.DESC,
            cursor="next",
            size=20,
        )
        args, kwargs = self.client._request.call_args
        self.assertEqual(args, ("POST", f"/organizations/{ORG}/alerts/rules"))
        self.assertEqual(kwargs["params"], {"size": 20, "cursor": "next"})
        self.assertEqual(
            kwargs["body"],
            {
                "scanTargetIds": [ITEM],
                "scanTargetTags": ["production"],
                "includeEmptyScanTargetTags": False,
                "order": "total",
                "sort": "DESC",
            },
        )

    def test_grouped_following_filter_encodes_selected_followings(self):
        self.client._get_grouped_following_alerts_page(
            ORG,
            following_ids=ITEM,
            following_tags="priority",
            include_empty_following_tags=False,
            order=zanshinsdk.GroupedAlertOrder.TOTAL,
            cursor="next",
            size=20,
        )
        args, kwargs = self.client._request.call_args
        self.assertEqual(
            args, ("POST", f"/organizations/{ORG}/followings/alerts/rules")
        )
        self.assertEqual(kwargs["params"], {"size": 20, "cursor": "next"})
        self.assertEqual(
            kwargs["body"],
            {
                "followingIds": [ITEM],
                "followingTags": ["priority"],
                "includeEmptyFollowingTags": False,
                "order": "total",
            },
        )

    def test_batch_update_merges_pages_and_preserves_false_filter(self):
        first = Mock()
        first.json.return_value = {"count": 2, "remaining": 1}
        second = Mock()
        second.json.return_value = {"count": 1, "remaining": 0}
        self.client._request.side_effect = [first, second]
        result = self.client.batch_update_alerts_state(
            ORG,
            zanshinsdk.AlertState.CLOSED,
            False,
            "reviewed",
            scan_target_ids=[ITEM],
            alert_ids=[OTHER],
            states=[zanshinsdk.AlertState.OPEN],
            rules=["rule-a"],
            severities=[zanshinsdk.AlertSeverity.HIGH],
            include_empty_scan_target_tags=False,
            scan_target_tags=["production"],
        )
        self.assertEqual(result, {"count": 3, "dry_run": False, "remaining": 0})
        self.assertEqual(self.client._request.call_count, 2)
        first_call = self.client._request.call_args_list[0]
        self.assertEqual(
            first_call.args, ("PUT", f"/organizations/{ORG}/alerts/status/batch")
        )
        condition = first_call.kwargs["body"]["condition"]
        self.assertEqual(condition["scanTargetIds"], [ITEM])
        self.assertEqual(condition["states"], ["OPEN"])
        self.assertEqual(condition["severities"], ["HIGH"])
        self.assertEqual(condition["scanTargetTags"], ["production"])
        self.assertEqual(
            condition["selection"], {"rules": ["rule-a"], "alertIds": [OTHER]}
        )
        self.assertIs(condition["includeEmptyScanTargetTags"], False)
        self.assertEqual(
            self.client._request.call_args_list[1].kwargs["body"],
            first_call.kwargs["body"],
        )

    def test_batch_update_dry_run_stops_after_first_response(self):
        self.response.json.return_value = {"count": 3, "remaining": 7}
        result = self.client.batch_update_alerts_state(
            ORG, zanshinsdk.AlertState.CLOSED, True, "reviewed"
        )
        self.assertEqual(result, {"count": 3, "remaining": 7})
        self.client._request.assert_called_once()
        self.assertEqual(
            self.client._request.call_args.kwargs["body"]["condition"],
            {"dryRun": True, "selection": {}},
        )

    def test_alert_history_and_comments_use_the_requested_page(self):
        result = self.client._get_alert_history_page(ITEM, page=2, page_size=100)
        self.assertEqual(result, {"data": [{"id": ITEM}]})
        self.client._request.assert_called_once_with(
            "GET", f"/alerts/{ITEM}/history", params={"page": 2, "size": 100}
        )
        self.client._request.reset_mock()
        self.client._get_alert_comment_page(ITEM, cursor="next", size=25)
        self.client._request.assert_called_once_with(
            "GET", f"/alerts/{ITEM}/comments", params={"size": 25, "cursor": "next"}
        )

    def test_history_iterators_reject_repeated_item_cursors(self):
        cases = (
            ("iter_alerts_history", "_get_alerts_history_page"),
            ("iter_alerts_following_history", "_get_alerts_following_history_page"),
        )
        for iterator_name, page_name in cases:
            for initial_cursor in (None, "first"):
                with self.subTest(iterator=iterator_name, cursor=initial_cursor):
                    fetch_page = Mock(return_value={"data": [{"cursor": "first"}]})
                    setattr(self.client, page_name, fetch_page)
                    iterator = getattr(self.client, iterator_name)(
                        ORG, cursor=initial_cursor
                    )
                    if initial_cursor is None:
                        self.assertEqual(next(iterator), {"cursor": "first"})
                    with self.assertRaisesRegex(
                        ValueError, "Repeated pagination cursor"
                    ):
                        next(iterator)
                    self.assertEqual(
                        fetch_page.call_count, 2 if initial_cursor is None else 1
                    )

    def test_history_iterators_reject_missing_continuation_cursor(self):
        for iterator_name, page_name in (
            ("iter_alerts_history", "_get_alerts_history_page"),
            ("iter_alerts_following_history", "_get_alerts_following_history_page"),
        ):
            for value in ("", None, "  ", 0):
                with self.subTest(iterator=iterator_name, cursor=value):
                    fetch_page = Mock(return_value={"data": [{"cursor": value}]})
                    setattr(self.client, page_name, fetch_page)
                    iterator = getattr(self.client, iterator_name)(ORG)
                    with self.assertRaisesRegex(ValueError, "continuation cursor"):
                        next(iterator)
                    self.assertEqual(fetch_page.call_count, 1)

    def test_history_iterators_accept_top_level_continuation_cursor(self):
        fetch_page = Mock(
            side_effect=[
                {"data": [{"cursor": ""}], "cursor": "next"},
                {"data": []},
            ]
        )
        self.client._get_alerts_history_page = fetch_page
        self.assertEqual(list(self.client.iter_alerts_history(ORG)), [{"cursor": ""}])
        self.assertEqual(fetch_page.call_args.kwargs["cursor"], "next")

    def test_scan_target_summaries_accept_optional_filters(self):
        self.client.get_scan_targets_following_summary(
            ORG,
            following_ids=[ITEM],
            following_tags=["production"],
            scan_target_kinds=[zanshinsdk.ScanTargetKind.AWS],
            alert_severities=[zanshinsdk.AlertSeverity.HIGH],
            include_empty_following_tags=False,
        )
        self.client._request.assert_called_once_with(
            "POST",
            f"/organizations/{ORG}/followings/summaries/scantargets/details",
            body={
                "followingIds": [ITEM],
                "followingTags": ["production"],
                "scanTargetKinds": [zanshinsdk.ScanTargetKind.AWS],
                "alertSeverities": [zanshinsdk.AlertSeverity.HIGH],
                "includeEmptyFollowingTags": False,
            },
        )
        self.client._request.reset_mock()
        self.client.get_scan_target_detail_summary(
            ORG,
            scan_target_ids=[ITEM],
            scan_target_tags=["production"],
            scan_target_kinds=[zanshinsdk.ScanTargetKind.AWS],
            alert_severities=[zanshinsdk.AlertSeverity.HIGH],
        )
        self.client._request.assert_called_once_with(
            "POST",
            f"/organizations/{ORG}/summaries/scantargets/details",
            body={
                "scanTargetIds": [ITEM],
                "scanTargetTags": ["production"],
                "scanTargetKinds": [zanshinsdk.ScanTargetKind.AWS],
                "alertSeverities": [zanshinsdk.AlertSeverity.HIGH],
            },
        )
