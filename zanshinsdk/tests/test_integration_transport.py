"""Real SDK transport tests using in-memory HTTPX responses only."""

import gzip
import io
import json
import logging
import os
import tempfile
import traceback
import unittest
import warnings
import zlib
from collections import UserDict
from concurrent.futures import ThreadPoolExecutor
from contextvars import Context
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

import httpx
from zanshinsdk import DAILY, Client
from zanshinsdk.common.enums import ScanTargetGroupKind, ScanTargetKind
from zanshinsdk.common.targets import ScanTargetAWS, ScanTargetGroupCredentialListORACLE

REAL_HTTPX_CLIENT = httpx.Client
ORGANIZATION = "11111111-1111-4111-8111-111111111111"
TARGET = "22222222-2222-4222-8222-222222222222"
GROUP = "33333333-3333-4333-8333-333333333333"


class TrackedStream(httpx.SyncByteStream):
    def __init__(self, chunks, failure=None):
        self.chunks = chunks
        self.failure = failure
        self.reads = 0
        self.closed = False

    def __iter__(self):
        for chunk in self.chunks:
            self.reads += 1
            yield chunk
        if self.failure is not None:
            raise self.failure

    def close(self):
        self.closed = True


class TestIntegrationTransport(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.configuration = self.directory / "config"
        self.patch(patch.dict(os.environ, {}, clear=True))
        self.patch(patch("zanshinsdk.client.CONFIG_FILE", self.configuration))
        self.requests = []
        self.http_clients = []
        self.reply = lambda request: httpx.Response(200, json={"ok": True})

        def factory(**kwargs):
            # The SDK still builds the actual HTTPX client and all its headers.
            # Only the network transport is replaced; SDK request code is untouched.
            client = REAL_HTTPX_CLIENT(
                transport=httpx.MockTransport(self.handle), trust_env=False, **kwargs
            )
            self.http_clients.append(client)
            self.addCleanup(client.close)
            return client

        self.patch(patch("zanshinsdk.client.httpx.Client", side_effect=factory))
        self.client = self.make_client()

    def patch(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def make_client(self, **kwargs):
        return Client(
            **{
                "profile": None,
                "api_key": "private-api-key",
                "api_url": "https://api.example.test",
                **kwargs,
            }
        )

    def handle(self, request):
        self.requests.append(request)
        return self.reply(request)

    def profile(self, endpoint="https://profile.example.test/dev/"):
        self.configuration.write_text(
            "[test]\napi_key=private-profile-key\napi_url=" + endpoint + "\n",
            encoding="utf-8",
        )

    def last_body(self):
        return json.loads(self.requests[-1].content)

    def test_public_request_preserves_sdk_headers_method_body_and_origin(self):
        self.client.api_url = "https://API.EXAMPLE.TEST:443/dev/"
        response = self.client.request(
            "PATCH",
            "/fixture",
            params={"scope": "project/a", "key": "literal & value"},
            body={"token": "private-credential"},
        )
        self.assertIsInstance(response, httpx.Response)
        self.assertEqual(response.json(), {"ok": True})
        request = self.requests[0]
        self.assertEqual(request.method, "PATCH")
        self.assertEqual(request.url.scheme, "https")
        self.assertEqual(request.url.host, "api.example.test")
        self.assertEqual(request.url.path, "/dev/fixture")
        self.assertEqual(
            dict(request.url.params), {"scope": "project/a", "key": "literal & value"}
        )
        self.assertEqual(self.last_body(), {"token": "private-credential"})
        self.assertEqual(request.headers["authorization"], "Bearer private-api-key")
        self.assertEqual(request.headers["accept"], "application/json")
        self.assertEqual(request.headers["accept-encoding"], "gzip, deflate")
        self.assertIn("Zanshin Python SDK", request.headers["user-agent"])
        self.assertFalse(self.http_clients[0].follow_redirects)

    def test_existing_query_string_is_supported_without_changing_origin(self):
        self.client.request(
            "GET", "/fixture?cursor=opaque%2Fnext&return=https%3A%2F%2Felsewhere.test"
        )
        request = self.requests[0]
        self.assertEqual(request.url.host, "api.example.test")
        self.assertEqual(request.url.params["cursor"], "opaque/next")
        self.assertEqual(request.url.params["return"], "https://elsewhere.test")

    def test_following_request_token_supports_raw_uuid_and_json_responses(self):
        for response, expected in (
            (httpx.Response(200, text=ORGANIZATION), ORGANIZATION),
            (httpx.Response(200, json=ORGANIZATION), ORGANIZATION),
            (httpx.Response(200, json={"token": ORGANIZATION}), {"token": ORGANIZATION}),
        ):
            with self.subTest(format=response.headers.get("content-type")):
                self.reply = lambda request, response=response: response
                self.assertEqual(
                    self.client.get_organization_following_request_token(ORGANIZATION),
                    expected,
                )

    def test_following_request_token_rejects_malformed_non_json_response(self):
        self.reply = lambda request: httpx.Response(200, text="invalid-private-token")
        with self.assertRaisesRegex(
            ValueError, "^Invalid following request token response$"
        ):
            self.client.get_organization_following_request_token(ORGANIZATION)

    def test_following_request_token_preserves_http_failures(self):
        self.reply = lambda request: httpx.Response(403, text=ORGANIZATION)
        with self.assertRaises(httpx.HTTPStatusError):
            self.client.get_organization_following_request_token(ORGANIZATION)

    def test_query_arguments_are_data_not_authority_or_path(self):
        self.client.request(
            "GET",
            "/fixture",
            params=[("tag", "a"), ("tag", "b"), ("next", "//elsewhere.test/#fragment")],
        )
        request = self.requests[0]
        self.assertEqual(request.url.path, "/fixture")
        self.assertEqual(request.url.host, "api.example.test")
        self.assertEqual(request.url.params.get_list("tag"), ["a", "b"])
        self.assertEqual(request.url.params["next"], "//elsewhere.test/#fragment")

    def test_public_path_rejects_absolute_origin_fragment_controls_and_dot_segments(
        self,
    ):
        paths = [
            "",
            "relative",
            "https://elsewhere.test/fixture",
            "//elsewhere.test/fixture",
            "/fixture#fragment",
            "/\\elsewhere.test",
            "/fixture\n",
            "/fixture\r",
            "/fixture\t",
            "/fixture\x00",
            "/fixture\x7f",
            "/two words",
            "/\u00a0",
            "/fixture//other",
            "/../fixture",
            "/./fixture",
            "/fixture/..",
            "/fixture/.",
        ]
        for path in paths:
            with self.subTest(path=repr(path)), self.assertRaises(ValueError):
                self.client.request("GET", path)
        for path in (None, 1, b"/fixture", [], {}):
            with self.subTest(path=path), self.assertRaises(TypeError):
                self.client.request("GET", path)
        self.assertEqual(self.requests, [])

    def test_nested_encoded_paths_cannot_escape_validation(self):
        paths = [
            "/%2e%2e/fixture",
            "/%2E/fixture",
            "/%252e%252e/fixture",
            "/%25252E/fixture",
            "/fixture%2fother",
            "/%252felsewhere.test",
            "/fixture%5cother",
            "/fixture%255Cother",
            "/fixture%3fquery",
            "/fixture%253fquery",
            "/fixture%23fragment",
            "/fixture%2523fragment",
            "/fixture%20space",
            "/fixture%250Aline",
            "/fixture%7F",
            "/fixture%00",
            "/fixture%",
            "/fixture%2",
            "/fixture%gg",
            "/fixture%25zz",
            "/fixture%ff",
        ]
        for path in paths:
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.client.request("GET", path)
        self.assertEqual(self.requests, [])

    def test_safe_encoded_ids_are_not_decoded_into_new_request_paths(self):
        self.client.request("GET", "/fixture/%61/%C3%A9/%2561")
        self.assertEqual(self.requests[0].url.raw_path, b"/fixture/%61/%C3%A9/%2561")
        self.assertEqual(self.requests[0].url.host, "api.example.test")

    def test_explicit_environment_and_profile_endpoints_normalize_with_precedence(self):
        self.profile()
        os.environ.update(
            ZANSHIN_API_URL="https://ENV.EXAMPLE.TEST:443/env/",
            ZANSHIN_API_KEY="private-env-key",
        )
        explicit = self.make_client(
            profile="test",
            api_url="https://EXPLICIT.EXAMPLE.TEST:443/base/",
            api_key="private-explicit-key",
        )
        self.assertEqual(explicit.api_url, "https://explicit.example.test/base")
        self.assertEqual(explicit.api_key, "private-explicit-key")
        environment = self.make_client(profile="test", api_url=None, api_key=None)
        self.assertEqual(environment.api_url, "https://env.example.test/env")
        self.assertEqual(environment.api_key, "private-env-key")
        del os.environ["ZANSHIN_API_URL"]
        del os.environ["ZANSHIN_API_KEY"]
        configured = self.make_client(profile="test", api_url=None, api_key=None)
        self.assertEqual(configured.api_url, "https://profile.example.test/dev")
        self.assertEqual(configured.api_key, "private-profile-key")
        default = self.make_client(api_url=None)
        self.assertEqual(default.api_url, "https://api.zanshin.tenchisecurity.com")
        self.assertEqual(self.requests, [])

    def test_explicit_empty_endpoint_does_not_fall_back_to_environment(self):
        os.environ["ZANSHIN_API_URL"] = "https://env.example.test"
        with self.assertRaisesRegex(ValueError, "Invalid API URL"):
            self.make_client(api_url="")
        os.environ["ZANSHIN_API_URL"] = ""
        with self.assertRaisesRegex(ValueError, "Invalid API URL"):
            self.make_client(api_url=None)

    def test_endpoint_validation_applies_equally_to_profile_and_environment(self):
        self.profile("https://profile.example.test/%252e%252e/other")
        with self.assertRaisesRegex(ValueError, "Invalid API URL"):
            self.make_client(profile="test", api_url=None)
        os.environ["ZANSHIN_API_URL"] = "https://env.example.test/?token=private-token"
        with self.assertRaisesRegex(ValueError, "Invalid API URL"):
            self.make_client(api_url=None)

    def test_endpoint_rejects_credentials_query_fragment_port_and_unsafe_basepaths(
        self,
    ):
        endpoints = [
            "",
            "ftp://api.example.test",
            "https:///fixture",
            "https://api.example.test?",
            "https://api.example.test#",
            "https://private-user@api.example.test",
            "https://:private-password@api.example.test",
            "https://api.example.test:0",
            "https://api.example.test:65536",
            "https://api.example.test:invalid",
            "https://api.example.test:",
            "https://api%2eexample.test",
            "https://api.example.test\\other",
            "https://api.example.test/space here",
            "https://api.example.test\n",
            "https://api.example.test/\x7f",
            "https://api.example.test/..",
            "https://api.example.test/%252e%252e/other",
            "https://api.example.test/base%252Fother",
            "https://[invalid",
            "https://api.example.test/base//other",
            1,
            {},
            b"https://api.example.test",
        ]
        for endpoint in endpoints:
            with self.subTest(endpoint=repr(endpoint)), self.assertRaisesRegex(
                ValueError, "Invalid API URL"
            ) as caught:
                self.client.api_url = endpoint
            self.assertNotIn(
                "private-", "".join(traceback.format_exception(caught.exception))
            )
            self.assertEqual(self.client.api_url, "https://api.example.test")
        with self.assertRaisesRegex(ValueError, "cannot be null"):
            self.client.api_url = None

    def test_http_loopback_and_ipv6_endpoints_preserve_explicit_ports(self):
        for endpoint, normalized in (
            ("http://127.0.0.1:8080/dev/", "http://127.0.0.1:8080/dev"),
            ("https://[::1]:8443/base/", "https://[::1]:8443/base"),
        ):
            self.client.api_url = endpoint
            self.assertEqual(self.client.api_url, normalized)
            self.client.request("GET", "/fixture")
            self.assertEqual(str(self.requests[-1].url), normalized + "/fixture")

    def test_proxy_sanitization_handles_absent_credentials_password_and_port(self):
        for proxy, sanitized in (
            ("http://proxy.example.test", "http://proxy.example.test"),
            (
                "http://operator@proxy.example.test",
                "http://operator@proxy.example.test",
            ),
            (
                "http://operator:private-proxy@proxy.example.test:8080",
                "http://operator:***@proxy.example.test:8080",
            ),
        ):
            with self.subTest(sanitized=sanitized):
                client = self.make_client(proxy_url=proxy)
                self.assertEqual(client._get_sanitized_proxy_url(), sanitized)
                self.assertNotIn("private-proxy", client._get_sanitized_proxy_url())
        self.assertEqual(self.requests, [])

    def test_redirects_never_forward_credentials_even_when_client_default_changes(self):
        self.client._client.follow_redirects = True
        for method in (self.client.request, self.client._request):
            for status in (301, 302, 303, 307, 308):
                for destination in (
                    "/same-origin",
                    "https://elsewhere.test/credentials",
                ):
                    self.requests.clear()
                    self.reply = lambda request, code=status, location=destination: httpx.Response(
                        code, headers={"location": location}
                    )
                    with self.subTest(
                        status=status, destination=destination
                    ), self.assertRaises(httpx.HTTPStatusError) as caught:
                        method(
                            "POST", "/fixture", body={"secret": "private-credential"}
                        )
                    self.assertEqual(caught.exception.response.status_code, status)
                    self.assertEqual(len(self.requests), 1)
                    self.assertEqual(self.requests[0].url.host, "api.example.test")

    def test_timeouts_preserve_default_or_forward_httpx_overrides(self):
        for timeout, expected in (
            (None, {"connect": 60, "read": 60, "write": 60, "pool": 60}),
            (2.5, {"connect": 2.5, "read": 2.5, "write": 2.5, "pool": 2.5}),
            (
                httpx.Timeout(connect=1, read=2, write=3, pool=4),
                {"connect": 1, "read": 2, "write": 3, "pool": 4},
            ),
        ):
            self.client.request("GET", "/fixture", timeout=timeout)
            self.assertEqual(self.requests[-1].extensions["timeout"], expected)
        self.client._request("GET", "/fixture", timeout=7)
        self.assertEqual(self.requests[-1].extensions["timeout"]["read"], 7)

    def test_transport_timeouts_propagate_without_retrying_mutations(self):
        for exception in (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.ConnectError):

            def fail(request):
                raise exception("synthetic transport failure", request=request)

            self.reply = fail
            self.requests.clear()
            with self.subTest(exception=exception), self.assertRaises(exception):
                self.client.request(
                    "POST", "/fixture", body={"secret": "private-credential"}
                )
            self.assertEqual(len(self.requests), 1)

    def test_http_errors_propagate_without_body_consumption_or_retries(self):
        for status in (400, 401, 403, 404, 429, 500, 503):
            stream = TrackedStream([b"private-response"])
            self.reply = lambda request, code=status: httpx.Response(
                code, stream=stream
            )
            self.requests.clear()
            with self.subTest(status=status), self.assertRaises(
                httpx.HTTPStatusError
            ) as caught:
                self.client.request("POST", "/fixture")
            self.assertEqual(caught.exception.response.status_code, status)
            self.assertEqual(stream.reads, 0)
            self.assertTrue(stream.closed)
            self.assertEqual(len(self.requests), 1)

    def test_204_text_and_binary_responses_are_preserved_without_json_parsing(self):
        cases = [
            (204, b"", {}),
            (200, b"plain text", {"content-type": "text/plain"}),
            (200, b"PK\x03\x04\x00\xff", {"content-type": "application/zip"}),
        ]
        for status, data, headers in cases:
            stream = TrackedStream([data] if data else [])
            self.reply = lambda request, code=status, fields=headers: httpx.Response(
                code, headers=fields, stream=stream
            )
            response = self.client.request("GET", "/fixture")
            self.assertEqual(response.status_code, status)
            self.assertEqual(response.content, data)
            self.assertEqual(response.headers["content-length"], str(len(data)))
            self.assertTrue(response.is_stream_consumed)
            self.assertTrue(response.is_closed)
            self.assertTrue(stream.closed)
        self.assertEqual(len(self.requests), 3)

    def test_gzip_and_deflate_are_decoded_once_with_correct_result_headers(self):
        data = b"package content \xff" * 128
        for encoding, encoded in (
            ("gzip", gzip.compress(data)),
            ("deflate", zlib.compress(data)),
        ):
            stream = TrackedStream([encoded[:5], encoded[5:]])
            self.reply = lambda request, name=encoding: httpx.Response(
                200,
                headers={
                    "content-encoding": name,
                    "content-type": "application/octet-stream",
                    "content-length": str(len(encoded)),
                },
                stream=stream,
                extensions={"http_version": b"HTTP/1.1"},
            )
            response = self.client.request(
                "GET", "/fixture", max_response_bytes=len(data)
            )
            self.assertEqual(response.content, data)
            self.assertNotIn("content-encoding", response.headers)
            self.assertEqual(response.headers["content-length"], str(len(data)))
            self.assertEqual(response.extensions["http_version"], b"HTTP/1.1")
            self.assertEqual(response.request.url.host, "api.example.test")
            self.assertTrue(stream.closed)

    def test_size_limit_validates_type_range_and_exact_boundary(self):
        for limit in (None, True, False, 0, -1, 1.0, "1", 64 * 1024 * 1024 + 1):
            with self.subTest(limit=limit), self.assertRaisesRegex(
                ValueError, "response size limit"
            ):
                self.client.request("GET", "/fixture", max_response_bytes=limit)
        self.assertEqual(self.requests, [])
        self.reply = lambda request: httpx.Response(200, stream=TrackedStream([b"a"]))
        for limit in (1, 64 * 1024 * 1024):
            self.assertEqual(
                self.client.request(
                    "GET", "/fixture", max_response_bytes=limit
                ).content,
                b"a",
            )

    def test_default_16_mib_limit_stops_and_closes_stream_early(self):
        stream = TrackedStream(b"x" * 65536 for _ in range(300))
        self.reply = lambda request: httpx.Response(200, stream=stream)
        with self.assertRaisesRegex(ValueError, "exceeds its size limit"):
            self.client.request("GET", "/fixture")
        self.assertEqual(stream.reads, 257)
        self.assertTrue(stream.closed)
        self.assertEqual(len(self.requests), 1)

    def test_response_limit_counts_decoded_gzip_bytes_not_compressed_length(self):
        payload = b"x" * 262144
        encoded = gzip.compress(payload)
        self.assertLess(len(encoded), 1024)
        stream = TrackedStream([encoded])
        self.reply = lambda request: httpx.Response(
            200, headers={"content-encoding": "gzip"}, stream=stream
        )
        with self.assertRaisesRegex(ValueError, "exceeds its size limit"):
            self.client.request("GET", "/fixture", max_response_bytes=1024)
        self.assertTrue(stream.closed)

    def test_response_limit_ignores_missing_or_dishonest_content_length(self):
        for headers in ({}, {"content-length": "1"}, {"content-length": "999999999"}):
            stream = TrackedStream([b"abc"])
            self.reply = lambda request, fields=headers: httpx.Response(
                200, headers=fields, stream=stream
            )
            with self.subTest(headers=headers), self.assertRaises(ValueError):
                self.client.request("GET", "/fixture", max_response_bytes=2)
            self.assertTrue(stream.closed)

    def test_stream_read_and_decoding_errors_close_without_retry(self):
        failures = [
            (
                TrackedStream(
                    [b"partial"], httpx.ReadTimeout("synthetic stream timeout")
                ),
                {},
                httpx.ReadTimeout,
            ),
            (
                TrackedStream([b"not gzip"]),
                {"content-encoding": "gzip"},
                httpx.DecodingError,
            ),
        ]
        for stream, headers, exception in failures:
            self.reply = lambda request, fields=headers: httpx.Response(
                200, headers=fields, stream=stream
            )
            self.requests.clear()
            with self.subTest(exception=exception), self.assertRaises(exception):
                self.client.request("GET", "/fixture")
            self.assertTrue(stream.closed)
            self.assertEqual(len(self.requests), 1)

    def test_sdk_debug_logs_do_not_contain_sensitive_request_or_response_data(self):
        self.reply = lambda request: httpx.Response(
            200, json={"token": "private-response"}
        )
        with self.assertLogs("zanshinsdk", level="DEBUG") as captured:
            self.client.request(
                "POST",
                "/invitations/private-path",
                params={"token": "private-query"},
                body={"token": "private-body"},
            )
            self.client._request(
                "POST", "/invitations/private-legacy", body={"token": "private-body"}
            )
        messages = "\n".join(captured.output)
        self.assertNotIn("private-", messages)
        self.assertIn("200", messages)

    def test_httpx_logging_does_not_leak_sensitive_urls_when_debug_is_enabled(self):
        output = io.StringIO()
        logger = logging.getLogger("httpx")
        handler = logging.StreamHandler(output)
        previous = logger.level
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG)
        try:
            self.client.request(
                "POST",
                "/invitations/private-path",
                params={"token": "private-query"},
                body={"token": "private-body"},
            )
            self.client._request(
                "POST", "/invitations/private-legacy", params={"token": "private-query"}
            )
        finally:
            logger.removeHandler(handler)
            logger.setLevel(previous)
        self.assertNotIn("private-", output.getvalue())

    def external_request(self, label="outside-visible"):
        with REAL_HTTPX_CLIENT(
            transport=httpx.MockTransport(lambda request: httpx.Response(200)),
            trust_env=False,
        ) as client:
            client.get("https://unrelated.example.test/" + label)

    def test_httpx_logging_outside_sdk_requests_and_configuration_are_unchanged(self):
        logger = logging.getLogger("httpx")
        before = (
            logger.level,
            tuple(logger.handlers),
            tuple(logger.filters),
            logger.propagate,
        )
        with self.assertLogs("httpx", level="DEBUG") as captured:
            self.external_request("before-visible")
            self.make_client().request("GET", "/private-sdk-path")
            self.external_request("after-visible")
        messages = "\n".join(captured.output)
        self.assertIn("https://unrelated.example.test/before-visible", messages)
        self.assertIn("https://unrelated.example.test/after-visible", messages)
        self.assertNotIn("private-sdk-path", messages)
        self.assertEqual(
            before,
            (
                logger.level,
                tuple(logger.handlers),
                tuple(logger.filters),
                logger.propagate,
            ),
        )

    def test_httpx_context_resets_after_transport_errors_and_interruptions(self):
        for method in (self.client.request, self.client._request):
            for failure in (httpx.ReadTimeout("private-timeout"), KeyboardInterrupt()):

                def fail(request):
                    raise failure

                self.reply = fail
                with self.assertLogs("httpx", level="DEBUG") as captured:
                    with self.assertRaises(type(failure)):
                        method("POST", "/private-sdk-path")
                    self.external_request()
                self.assertIn(
                    "https://unrelated.example.test/outside-visible",
                    "\n".join(captured.output),
                )

    def test_httpx_context_resets_after_http_and_stream_failures(self):
        for status in (401, 503):
            self.reply = lambda request: httpx.Response(status)
            with self.assertLogs("httpx", level="DEBUG") as captured:
                with self.assertRaises(httpx.HTTPStatusError):
                    self.client.request("GET", "/private-sdk-path")
                self.external_request()
            self.assertNotIn("private-sdk-path", "\n".join(captured.output))
            self.assertIn("outside-visible", "\n".join(captured.output))
        self.reply = lambda request: httpx.Response(
            200, stream=TrackedStream([b"oversize"])
        )
        with self.assertLogs("httpx", level="DEBUG") as captured:
            with self.assertRaises(ValueError):
                self.client.request("GET", "/private-sdk-path", max_response_bytes=1)
            self.external_request()
        self.assertIn("outside-visible", "\n".join(captured.output))
        self.assertNotIn("private-sdk-path", "\n".join(captured.output))

    def test_nested_sdk_requests_restore_outer_redaction_context(self):
        def nested(request):
            if request.url.path == "/private-outer":
                self.client.request("GET", "/private-inner")
            return httpx.Response(200)

        self.reply = nested
        with self.assertLogs("httpx", level="DEBUG") as captured:
            self.client.request("GET", "/private-outer")
            self.external_request()
        self.assertEqual(len(captured.records), 3)
        self.assertNotIn("private-", "\n".join(captured.output))
        self.assertIn("outside-visible", "\n".join(captured.output))

    def test_independent_concurrent_httpx_context_is_not_redacted(self):
        def concurrent(request):
            with ThreadPoolExecutor(max_workers=1) as executor:
                executor.submit(
                    Context().run, self.external_request, "concurrent-visible"
                ).result(timeout=5)
            return httpx.Response(200)

        self.reply = concurrent
        with self.assertLogs("httpx", level="DEBUG") as captured:
            self.client.request("GET", "/private-sdk-path")
        messages = "\n".join(captured.output)
        self.assertIn("https://unrelated.example.test/concurrent-visible", messages)
        self.assertNotIn("private-sdk-path", messages)

    def test_httpx_exception_and_stack_details_are_redacted_inside_sdk_context(self):
        def report(request):
            try:
                raise ValueError("private-exception")
            except ValueError:
                logging.getLogger("httpx").exception("private-message", stack_info=True)
            return httpx.Response(200)

        self.reply = report
        with self.assertLogs("httpx", level="DEBUG") as captured:
            self.client.request("GET", "/private-sdk-path")
        self.assertNotIn("private-", "\n".join(captured.output))
        record = captured.records[0]
        self.assertIsNone(record.exc_info)
        self.assertIsNone(record.exc_text)
        self.assertIsNone(record.stack_info)

    def test_new_target_kind_accepts_generic_mapping_and_keeps_required_defaults(self):
        credential = MappingProxyType(
            {"tenant": "tenant-a", "token": "private-credential"}
        )
        self.client.create_organization_scan_target(
            ORGANIZATION, "FUTURE_PROVIDER_V2", "New provider", credential
        )
        self.assertEqual(self.requests[-1].method, "POST")
        self.assertEqual(
            self.requests[-1].url.path, f"/organizations/{ORGANIZATION}/scantargets"
        )
        self.assertEqual(
            self.last_body(),
            {
                "kind": "FUTURE_PROVIDER_V2",
                "name": "New provider",
                "credential": dict(credential),
                "schedule": DAILY.value(),
                "share": {"mode": "NONE"},
                "tags": [],
            },
        )
        self.assertEqual(credential["token"], "private-credential")

    def test_legacy_target_kind_and_credential_helpers_still_serialize(self):
        self.client.create_organization_scan_target(
            ORGANIZATION,
            ScanTargetKind.AWS,
            "Legacy",
            ScanTargetAWS("123456789012"),
            schedule=None,
        )
        self.assertEqual(self.last_body()["kind"], "AWS")
        self.assertEqual(self.last_body()["credential"], {"account": "123456789012"})
        self.assertNotIn("schedule", self.last_body())
        self.client.create_organization_scan_target(
            ORGANIZATION,
            "FUTURE_PROVIDER",
            "No credential",
            credential=None,
            schedule=None,
        )
        self.assertNotIn("credential", self.last_body())

    def test_group_create_accepts_new_kind_and_non_dict_mapping(self):
        credential = UserDict({"tenant": "tenant-a", "token": "private-credential"})
        self.client.create_scan_target_group(
            ORGANIZATION,
            "FUTURE_GROUP_V2",
            "Group",
            credential=credential,
            schedule=DAILY,
            notification=["HIGH"],
        )
        self.assertEqual(
            self.requests[-1].url.path,
            f"/organizations/{ORGANIZATION}/scantargetgroups",
        )
        self.assertEqual(
            self.last_body(),
            {
                "kind": "FUTURE_GROUP_V2",
                "name": "Group",
                "credential": dict(credential),
                "schedule": DAILY.value(),
                "notification": ["HIGH"],
            },
        )
        for kind in (ScanTargetGroupKind.ORACLE, ScanTargetKind.ORACLE):
            self.client.create_scan_target_group(ORGANIZATION, kind, "Oracle group")
            self.assertEqual(
                self.last_body(), {"kind": "ORACLE", "name": "Oracle group"}
            )

    def test_generic_credential_update_and_sign_helpers_use_existing_routes(self):
        credential = MappingProxyType({"token": "private-credential"})
        self.reply = lambda request: httpx.Response(204)
        self.assertIsNone(
            self.client.update_scan_target_group_credential(
                ORGANIZATION, GROUP, credential
            )
        )
        self.assertEqual(self.requests[-1].method, "PUT")
        self.assertEqual(
            self.requests[-1].url.path,
            f"/organizations/{ORGANIZATION}/scantargetgroups/{GROUP}/credential",
        )
        self.assertEqual(self.last_body(), {"credential": dict(credential)})
        self.assertIsNone(
            self.client.sign_scan_target_group(ORGANIZATION, GROUP, credential)
        )
        self.assertEqual(self.requests[-1].method, "POST")
        self.assertEqual(
            self.requests[-1].url.path,
            f"/organizations/{ORGANIZATION}/scantargetgroups/{GROUP}",
        )
        legacy = ScanTargetGroupCredentialListORACLE(
            "region", "tenancy", "user", "fingerprint"
        )
        self.assertIsNone(
            self.client.insert_scan_target_group_credential(ORGANIZATION, GROUP, legacy)
        )
        self.assertEqual(self.last_body(), {"credential": dict(legacy)})

    def test_target_update_accepts_mapping_and_preserves_status_only_operations(self):
        credential = UserDict({"token": "private-credential"})
        self.client.update_organization_scan_target(
            ORGANIZATION, TARGET, credential=credential, status="SUSPENDED"
        )
        self.assertEqual(self.requests[-1].method, "PUT")
        self.assertEqual(
            self.requests[-1].url.path,
            f"/organizations/{ORGANIZATION}/scantargets/{TARGET}",
        )
        self.assertEqual(
            self.last_body(), {"credential": dict(credential), "status": "SUSPENDED"}
        )
        self.client.update_organization_scan_target(
            ORGANIZATION, TARGET, status="SUSPENDED"
        )
        self.assertEqual(self.last_body(), {"status": "SUSPENDED"})

    def test_invalid_kinds_and_credential_mappings_fail_before_transport(self):
        for kind in (1, None, object(), "", "lowercase", "WITH-DASH", "A/B", "UPPER\n"):
            with self.subTest(kind=kind), self.assertRaises((TypeError, ValueError)):
                self.client.create_organization_scan_target(
                    ORGANIZATION, kind, "Invalid"
                )
        for credential in (
            "private-credential",
            [],
            [("token", "private")],
            UserDict({1: "private"}),
        ):
            with self.subTest(credential=credential), self.assertRaises(TypeError):
                self.client.create_organization_scan_target(
                    ORGANIZATION, "FUTURE_PROVIDER", "Invalid", credential
                )
        self.assertEqual(self.requests, [])

    def test_alert_iterators_advance_an_existing_cursor_across_pages(self):
        for method in (self.client.iter_alerts, self.client.iter_following_alerts):
            for cursor in (None, "resume-cursor"):
                with self.subTest(method=method.__name__, cursor=cursor):
                    self.requests.clear()
                    pages = iter(
                        [
                            {"data": [{"id": "first"}], "cursor": "next-cursor"},
                            {"data": [{"id": "second"}]},
                        ]
                    )
                    self.reply = lambda request: httpx.Response(200, json=next(pages))
                    self.assertEqual(
                        list(method(ORGANIZATION, cursor=cursor, size=7)),
                        [{"id": "first"}, {"id": "second"}],
                    )
                    self.assertEqual(len(self.requests), 2)
                    self.assertEqual(self.requests[0].url.params.get("cursor"), cursor)
                    self.assertEqual(
                        dict(self.requests[1].url.params),
                        {"size": "7", "cursor": "next-cursor"},
                    )
                    self.assertEqual(self.requests[0].content, self.requests[1].content)

    def test_alert_iterator_page_size_alias_uses_existing_http_routes(self):
        for method, path, size in (
            (self.client.iter_alerts, "alerts", 25),
            (self.client.iter_following_alerts, "followings/alerts", 1000),
        ):
            self.reply = lambda request: httpx.Response(
                200, json={"data": [{"id": "alert-a"}]}
            )
            with self.subTest(method=method.__name__), self.assertWarnsRegex(
                DeprecationWarning, "page_size is deprecated; use size instead"
            ) as warning:
                self.assertEqual(
                    list(method(ORGANIZATION, page_size=size)), [{"id": "alert-a"}]
                )
            self.assertEqual(warning.filename, __file__)
            request = self.requests[-1]
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, f"/organizations/{ORGANIZATION}/{path}")
            self.assertEqual(dict(request.url.params), {"size": str(size)})
            self.assertEqual(self.last_body(), {})

    def test_alert_iterator_page_size_alias_overrides_defaults_or_agrees_with_size(
        self,
    ):
        self.reply = lambda request: httpx.Response(200, json={"data": []})
        for method, default in (
            (self.client.iter_alerts, 1000),
            (self.client.iter_following_alerts, 100),
        ):
            for size in (default, 17):
                with self.subTest(method=method.__name__, size=size), self.assertWarns(
                    DeprecationWarning
                ):
                    self.assertEqual(
                        list(method(ORGANIZATION, size=size, page_size=17)), []
                    )
                self.assertEqual(dict(self.requests[-1].url.params), {"size": "17"})

    def test_alert_iterator_none_alias_preserves_size_defaults_without_warning(self):
        self.reply = lambda request: httpx.Response(200, json={"data": []})
        for method, default in (
            (self.client.iter_alerts, 1000),
            (self.client.iter_following_alerts, 100),
        ):
            for kwargs, expected in (
                ({}, default),
                ({"page_size": None}, default),
                ({"size": 17}, 17),
            ):
                with self.subTest(
                    method=method.__name__, kwargs=kwargs
                ), warnings.catch_warnings(record=True) as captured:
                    warnings.simplefilter("always")
                    self.assertEqual(list(method(ORGANIZATION, **kwargs)), [])
                self.assertEqual(captured, [])
                self.assertEqual(
                    dict(self.requests[-1].url.params), {"size": str(expected)}
                )

    def test_alert_iterator_page_size_conflicts_fail_before_http(self):
        for method in (self.client.iter_alerts, self.client.iter_following_alerts):
            for size in (17, None):
                with self.subTest(
                    method=method.__name__, size=size
                ), self.assertRaisesRegex(
                    ValueError, "size and page_size must not conflict"
                ):
                    list(method(ORGANIZATION, size=size, page_size=18))
        self.assertEqual(self.requests, [])

    def test_alert_iterator_page_size_alias_retains_existing_size_validation(self):
        for method in (self.client.iter_alerts, self.client.iter_following_alerts):
            for size in (0, -1, "1000", 1.5):
                with self.subTest(method=method.__name__, size=size), self.assertWarns(
                    DeprecationWarning
                ):
                    with self.assertRaises((TypeError, ValueError)):
                        list(method(ORGANIZATION, page_size=size))
        self.assertEqual(self.requests, [])

    def test_alert_iterator_size_position_is_unchanged_and_alias_is_keyword_only(self):
        self.reply = lambda request: httpx.Response(200, json={"data": []})
        args = (ORGANIZATION, *([None] * 19), 17)
        for method in (self.client.iter_alerts, self.client.iter_following_alerts):
            with self.subTest(method=method.__name__):
                self.assertEqual(list(method(*args)), [])
                self.assertEqual(dict(self.requests[-1].url.params), {"size": "17"})
                with self.assertWarns(DeprecationWarning):
                    self.assertEqual(list(method(*args, page_size=17)), [])
                self.assertEqual(dict(self.requests[-1].url.params), {"size": "17"})
                with self.assertRaisesRegex(
                    ValueError, "size and page_size must not conflict"
                ):
                    list(method(*args, page_size=18))
                count = len(self.requests)
                with self.assertRaises(TypeError):
                    list(method(*args, 17))
                self.assertEqual(len(self.requests), count)


if __name__ == "__main__":
    unittest.main()
