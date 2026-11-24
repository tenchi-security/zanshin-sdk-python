"""Cursor safety and real SDK pagination with offline HTTPX responses."""

import copy
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, call, patch

import httpx

from zanshinsdk import Client

ORGANIZATION = "11111111-1111-4111-8111-111111111111"
TARGET = "22222222-2222-4222-8222-222222222222"
ENDPOINT = "https://dev.example.invalid/api"


class TestPaginationSafety(unittest.TestCase):
    def setUp(self):
        self.context = ExitStack()
        self.addCleanup(self.context.close)
        self.context.enter_context(
            patch.dict("zanshinsdk.client.environ", {}, clear=True)
        )
        self.context.enter_context(
            patch("socket.socket.connect", side_effect=AssertionError("Network access"))
        )
        self.context.enter_context(
            patch(
                "zanshinsdk.client.RawConfigParser",
                side_effect=AssertionError("Customer configuration read"),
            )
        )
        self.requests = []
        self.reply = Mock(return_value=httpx.Response(200, json={"data": []}))
        http_client = httpx.Client

        def handle(request):
            self.requests.append(request)
            return self.reply(request)

        def transport(**kwargs):
            client = http_client(
                transport=httpx.MockTransport(handle), trust_env=False, **kwargs
            )
            self.addCleanup(client.close)
            return client

        self.context.enter_context(
            patch("zanshinsdk.client.httpx.Client", side_effect=transport)
        )
        self.client = Client(profile=None, api_key="fixture-key", api_url=ENDPOINT)

    def test_empty_initial_and_intermediate_pages_continue_until_cursor_ends(self):
        fetch = Mock(
            side_effect=[
                {"data": [], "cursor": "first"},
                {"data": ["one"], "cursor": "second"},
                {"data": [], "cursor": "third"},
                {"data": ["two"]},
            ]
        )
        self.assertEqual(list(self.client._paginate(fetch, size=7)), ["one", "two"])
        self.assertEqual(
            fetch.call_args_list,
            [
                call(size=7),
                call(size=7, cursor="first"),
                call(size=7, cursor="second"),
                call(size=7, cursor="third"),
            ],
        )

    def test_missing_data_with_cursor_does_not_terminate_iteration(self):
        fetch = Mock(side_effect=[{"cursor": "next"}, {"data": ["found"]}])
        self.assertEqual(list(self.client._paginate(fetch)), ["found"])
        self.assertEqual(fetch.call_count, 2)

    def test_terminal_cursor_forms_preserve_empty_and_nonempty_last_pages(self):
        for cursor in ({}, {"cursor": None}, {"cursor": ""}):
            for data in ([], ["last"]):
                with self.subTest(cursor=cursor, data=data):
                    fetch = Mock(return_value={"data": data, **cursor})
                    self.assertEqual(list(self.client._paginate(fetch)), data)
                    fetch.assert_called_once_with(size=1000)

    def test_legacy_empty_object_and_bare_list_responses_are_preserved(self):
        for page, expected in (({}, []), ([], []), (["one", "two"], ["one", "two"])):
            with self.subTest(page=page):
                fetch = Mock(return_value=page)
                self.assertEqual(list(self.client._paginate(fetch)), expected)
                fetch.assert_called_once_with(size=1000)

    def test_terminal_bare_list_is_supported_after_a_cursor_page(self):
        fetch = Mock(side_effect=[{"data": [], "cursor": "next"}, ["legacy"]])
        self.assertEqual(list(self.client._paginate(fetch)), ["legacy"])
        self.assertEqual(fetch.call_count, 2)

    def test_filters_size_initial_cursor_and_response_objects_are_not_mutated(self):
        kwargs = {
            "cursor": "resume",
            "organization_id": ORGANIZATION,
            "filters": {"kind": ["AWS"]},
        }
        original = copy.deepcopy(kwargs)
        pages = [
            {"data": [], "cursor": " next/+= &?# "},
            {"data": ["found"], "cursor": None},
        ]
        original_pages = copy.deepcopy(pages)
        fetch = Mock(side_effect=pages)
        self.assertEqual(
            list(self.client._paginate(fetch, size=19, **kwargs)), ["found"]
        )
        self.assertEqual(kwargs, original)
        self.assertEqual(pages, original_pages)
        self.assertEqual(
            fetch.call_args_list,
            [
                call(size=19, **kwargs),
                call(size=19, **{**kwargs, "cursor": " next/+= &?# "}),
            ],
        )

    def test_invalid_initial_cursor_fails_before_fetching(self):
        for cursor in (0, 1, False, True, [], {}, 1.25, " ", "\t\r\n"):
            with self.subTest(cursor=cursor):
                fetch = Mock()
                with self.assertRaisesRegex(ValueError, "Invalid pagination cursor"):
                    list(self.client._paginate(fetch, cursor=cursor))
                fetch.assert_not_called()

    def test_none_and_empty_initial_cursor_are_preserved_for_the_fetch_function(self):
        for cursor in (None, ""):
            with self.subTest(cursor=cursor):
                fetch = Mock(return_value={"data": []})
                self.assertEqual(list(self.client._paginate(fetch, cursor=cursor)), [])
                fetch.assert_called_once_with(size=1000, cursor=cursor)

    def test_invalid_response_cursor_fails_before_yielding_its_items(self):
        for cursor in (0, 1, False, True, [], {}, 1.25, " ", "\t\r\n"):
            with self.subTest(cursor=cursor):
                fetch = Mock(
                    return_value={"data": ["must not escape"], "cursor": cursor}
                )
                iterator = self.client._paginate(fetch)
                with self.assertRaisesRegex(ValueError, "Invalid pagination cursor"):
                    next(iterator)
                fetch.assert_called_once_with(size=1000)

    def test_repeated_resume_cursor_is_rejected_without_leaking_cursor(self):
        cursor = "private-opaque-resume-cursor"
        fetch = Mock(return_value={"data": ["duplicate"], "cursor": cursor})
        with self.assertRaisesRegex(ValueError, "Repeated pagination cursor") as caught:
            next(self.client._paginate(fetch, cursor=cursor))
        self.assertNotIn(cursor, str(caught.exception))
        self.assertEqual(fetch.call_count, 1)

    def test_repeated_empty_page_cursor_stops_instead_of_looping(self):
        fetch = Mock(return_value={"data": [], "cursor": "same"})
        with self.assertRaisesRegex(ValueError, "Repeated pagination cursor"):
            list(self.client._paginate(fetch))
        self.assertEqual(fetch.call_count, 2)

    def test_longer_cursor_cycle_is_rejected_before_duplicate_page_items_escape(self):
        fetch = Mock(
            side_effect=[
                {"data": ["one"], "cursor": "a"},
                {"data": ["two"], "cursor": "b"},
                {"data": ["duplicate"], "cursor": "a"},
            ]
        )
        iterator = self.client._paginate(fetch)
        self.assertEqual(next(iterator), "one")
        self.assertEqual(next(iterator), "two")
        with self.assertRaisesRegex(ValueError, "Repeated pagination cursor"):
            next(iterator)
        self.assertEqual(fetch.call_count, 3)

    def test_invalid_page_shapes_fail_closed(self):
        for page in (None, "private-body", False, 0, 1.25):
            with self.subTest(page=page):
                fetch = Mock(return_value=page)
                with self.assertRaisesRegex(ValueError, "Invalid pagination response"):
                    list(self.client._paginate(fetch))
                self.assertEqual(fetch.call_count, 1)

    def test_invalid_data_shapes_fail_closed(self):
        for data in (None, "private-body", {}, False, 0, 1.25):
            with self.subTest(data=data):
                fetch = Mock(return_value={"data": data, "cursor": "next"})
                with self.assertRaisesRegex(ValueError, "Invalid pagination data"):
                    list(self.client._paginate(fetch))
                self.assertEqual(fetch.call_count, 1)

    def test_iteration_remains_lazy_and_closing_does_not_fetch_another_page(self):
        fetch = Mock(return_value={"data": ["one", "two"], "cursor": "next"})
        iterator = self.client._paginate(fetch)
        fetch.assert_not_called()
        self.assertEqual(next(iterator), "one")
        self.assertEqual(next(iterator), "two")
        self.assertEqual(fetch.call_count, 1)
        iterator.close()
        self.assertEqual(fetch.call_count, 1)

    def test_fetch_failures_propagate_without_retry(self):
        error = RuntimeError("fixture transport failure")
        fetch = Mock(side_effect=[{"data": ["one"], "cursor": "next"}, error])
        iterator = self.client._paginate(fetch)
        self.assertEqual(next(iterator), "one")
        with self.assertRaises(RuntimeError) as caught:
            next(iterator)
        self.assertIs(caught.exception, error)
        self.assertEqual(fetch.call_count, 2)

    def test_sdk_target_iterator_finds_existing_target_after_empty_pages(self):
        target = {"id": TARGET, "kind": "AWS", "account": "123456789012"}
        cursor = "opaque/+= &?#"
        self.reply.side_effect = [
            httpx.Response(200, json={"data": [], "cursor": cursor}),
            httpx.Response(200, json={"data": [], "cursor": "last"}),
            httpx.Response(200, json={"data": [target]}),
        ]
        self.assertEqual(
            list(self.client.iter_organization_scan_targets(ORGANIZATION, size=3)),
            [target],
        )
        self.assertEqual(
            [dict(request.url.params) for request in self.requests],
            [
                {"size": "3"},
                {"size": "3", "cursor": cursor},
                {"size": "3", "cursor": "last"},
            ],
        )
        for request in self.requests:
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.host, "dev.example.invalid")
            self.assertEqual(
                request.url.path, f"/api/organizations/{ORGANIZATION}/scantargets"
            )
            self.assertEqual(request.headers["authorization"], "Bearer fixture-key")

    def test_sdk_target_iterator_rejects_repeated_cursor_without_more_requests(self):
        self.reply.return_value = httpx.Response(
            200, json={"data": [], "cursor": "loop"}
        )
        with self.assertRaisesRegex(ValueError, "Repeated pagination cursor"):
            list(self.client.iter_organization_scan_targets(ORGANIZATION))
        self.assertEqual(len(self.requests), 2)

    def test_sdk_target_iterator_does_not_turn_malformed_cursor_into_empty_results(
        self,
    ):
        self.reply.return_value = httpx.Response(
            200, json={"data": [], "cursor": {"bad": "shape"}}
        )
        with self.assertRaisesRegex(ValueError, "Invalid pagination cursor"):
            list(self.client.iter_organization_scan_targets(ORGANIZATION))
        self.assertEqual(len(self.requests), 1)

    def test_sdk_target_iterator_preserves_legacy_bare_list_response(self):
        target = {"id": TARGET}
        self.reply.return_value = httpx.Response(200, json=[target])
        self.assertEqual(
            list(self.client.iter_organization_scan_targets(ORGANIZATION)), [target]
        )
        self.assertEqual(len(self.requests), 1)

    def test_sdk_target_iterator_stops_on_http_failure_without_retry(self):
        self.reply.side_effect = [
            httpx.Response(200, json={"data": [], "cursor": "next"}),
            httpx.Response(403, json={"message": "forbidden"}),
        ]
        with self.assertRaises(httpx.HTTPStatusError):
            list(self.client.iter_organization_scan_targets(ORGANIZATION))
        self.assertEqual(len(self.requests), 2)
