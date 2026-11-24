import gzip
import io
import logging
import unittest
from contextlib import ExitStack
from itertools import repeat
from unittest.mock import patch

import httpx

import zanshinsdk.client as sdk


class DownloadStream(httpx.SyncByteStream):
    def __init__(self, chunks, failure=None):
        self.chunks = chunks
        self.failure = failure
        self.closed = False

    def __iter__(self):
        yield from self.chunks
        if self.failure is not None:
            raise self.failure

    def close(self):
        self.closed = True


class OnboardingDownloadTest(unittest.TestCase):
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
        self.client = sdk.Client(
            profile=None, api_key="private-api-key", api_url="https://dev.example.test"
        )
        self.addCleanup(self.client.close)
        self.requests = []
        self.download_clients = []
        self.status = 200
        self.body = b"public-artifact"
        self.headers = {}
        self.stream = None
        real_client = httpx.Client

        def transport(**kwargs):
            client = real_client(transport=httpx.MockTransport(self.handle), **kwargs)
            self.download_clients.append(client)
            self.addCleanup(client.close)
            return client

        self.factory = self.context.enter_context(
            patch("zanshinsdk.client.httpx.Client", side_effect=transport)
        )

    def handle(self, request):
        self.requests.append(request)
        if self.stream is not None:
            return httpx.Response(self.status, stream=self.stream, headers=self.headers)
        return httpx.Response(self.status, content=self.body, headers=self.headers)

    def download(
        self,
        url="https://bucket.s3.example.test/public.pem?signature=private-query",
        **kwargs,
    ):
        return self.client.download_onboarding_artifact(
            url,
            allowed_hosts=kwargs.pop("allowed_hosts", ["*.s3.example.test"]),
            **kwargs,
        )

    def assert_closed(self):
        self.assertTrue(all(client.is_closed for client in self.download_clients))
        self.assertFalse(sdk._SDK_HTTPX_LOGGING.get())

    def test_download_uses_isolated_client_and_redacts_presigned_url(self):
        log = io.StringIO()
        logger = logging.getLogger("httpx")
        level = logger.level
        handler = logging.StreamHandler(log)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        self.addCleanup(logger.removeHandler, handler)
        self.addCleanup(logger.setLevel, level)
        self.client._client.cookies.set("private-session", "private-cookie")
        self.client._client.headers["x-customer-secret"] = "private-header"
        response = self.download()
        self.assertEqual(response.content, self.body)
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.requests[0].method, "GET")
        self.assertEqual(self.requests[0].url.params["signature"], "private-query")
        for header in ("authorization", "cookie", "x-customer-secret"):
            self.assertNotIn(header, self.requests[0].headers)
        self.assertNotIn("private-query", log.getvalue())
        self.assertNotIn("private-api-key", log.getvalue())
        self.factory.assert_called_once_with(
            follow_redirects=False, trust_env=False, timeout=60
        )
        self.assertEqual(self.client.api_url, "https://dev.example.test")
        self.assertFalse(self.client._client.is_closed)
        self.assert_closed()

    def test_exact_allowlist_explicit_https_port_and_no_query_download(self):
        self.assertEqual(
            self.download(
                "https://downloads.example.test:443/file",
                allowed_hosts=["downloads.example.test"],
            ).status_code,
            200,
        )
        self.assert_closed()

    def test_valid_allowlist_generator_is_supported(self):
        hosts = (host for host in ("unrelated.example.test", "*.s3.example.test"))
        self.assertEqual(self.download(allowed_hosts=hosts).content, self.body)
        self.assert_closed()

    def test_url_and_allowlist_validation_happens_before_network(self):
        for url in (
            None,
            "http://bucket.s3.example.test/file",
            "https:///file",
            "https://user@bucket.s3.example.test/file",
            "https://user:pass@bucket.s3.example.test/file",
            "https://@bucket.s3.example.test/file",
            "https://:@bucket.s3.example.test/file",
            "https://bucket.s3.example.test/file#fragment",
            "https://bucket.s3.example.test/file#",
            "https://bucket.s3.example.test:444/file",
            "https://bucket.s3.example.test:bad/file",
            "https://bucket.s3.example.test:/file",
            "https://bucket.s3.example.test/\nfile",
            "https://bucket.s3.example.test/\u00e9",
            "https://bucket.s3.example.test\\file",
            "https://bucket.s3.example.test%2eevil/file",
            "https://[invalid/file",
            "https://s3.example.test/file",
            "https://bucket.s3.example.test.evil.test/file",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.download(url)
        for hosts in (
            None,
            1,
            [],
            ["*"],
            ["*.com"] * 33,
            [None],
            ["127.0.0.1"],
            ["https://bucket.s3.example.test"],
        ):
            with self.subTest(hosts=hosts), self.assertRaises(ValueError):
                self.download(allowed_hosts=hosts)
        for limit in (0, True, 67108865, "4"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                self.download(max_response_bytes=limit)
        self.factory.assert_not_called()

    def test_unbounded_allowlist_iterator_is_stopped_after_33_items(self):
        consumed = []

        def hosts():
            for host in repeat("*.s3.example.test"):
                consumed.append(host)
                if len(consumed) > 33:
                    raise AssertionError("Unbounded allowlist consumption")
                yield host

        with self.assertRaisesRegex(ValueError, "allowlist"):
            self.download(allowed_hosts=hosts())
        self.assertEqual(len(consumed), 33)
        self.factory.assert_not_called()

    def test_maximum_allowlist_length_is_supported(self):
        hosts = [f"host{index}.example.test" for index in range(31)] + [
            "*.s3.example.test"
        ]
        self.assertEqual(self.download(allowed_hosts=hosts).content, self.body)

    def test_redirect_status_size_and_transport_failures_are_not_retried(self):
        for status in (302, 307, 403, 500):
            self.status = status
            self.headers = {"location": "https://other.example.test/file"}
            self.stream = DownloadStream([self.body])
            with self.subTest(status=status), self.assertRaises(httpx.HTTPStatusError):
                self.download()
            self.assertTrue(self.stream.closed)
            self.assert_closed()
        self.status = 200
        self.stream = DownloadStream([self.body])
        with self.assertRaisesRegex(ValueError, "size limit"):
            self.download(max_response_bytes=1)
        self.assertEqual(len(self.requests), 5)
        self.assertTrue(self.stream.closed)
        self.assert_closed()
        self.factory.side_effect = httpx.ConnectError("offline")
        with self.assertRaises(httpx.ConnectError):
            self.download()
        self.assertEqual(len(self.requests), 5)
        self.assert_closed()

    def test_empty_and_exact_limit_documents_preserve_response_metadata(self):
        for body in (b"", b"1234"):
            with self.subTest(body=body):
                self.stream = DownloadStream([body])
                self.headers = {
                    "content-type": "application/x-pem-file",
                    "x-artifact-version": "v1",
                }
                response = self.download(max_response_bytes=4)
                self.assertEqual(response.content, body)
                self.assertEqual(response.headers["content-length"], str(len(body)))
                self.assertEqual(
                    response.headers["content-type"], "application/x-pem-file"
                )
                self.assertEqual(response.headers["x-artifact-version"], "v1")
                self.assertTrue(self.stream.closed)
                self.assert_closed()

    def test_decoded_size_limit_is_applied_to_compressed_downloads(self):
        self.stream = DownloadStream([gzip.compress(b"x" * 90000)])
        self.headers = {"content-encoding": "gzip"}
        with self.assertRaisesRegex(ValueError, "size limit"):
            self.download(max_response_bytes=1024)
        self.assertTrue(self.stream.closed)
        self.assert_closed()
        self.assertEqual(len(self.requests), 1)

    def test_successful_decompression_removes_stale_encoding_and_length(self):
        compressed = gzip.compress(self.body)
        self.stream = DownloadStream([compressed])
        self.headers = {
            "content-encoding": "gzip",
            "content-length": str(len(compressed)),
        }
        response = self.download(max_response_bytes=len(self.body))
        self.assertEqual(response.content, self.body)
        self.assertNotIn("content-encoding", response.headers)
        self.assertEqual(response.headers["content-length"], str(len(self.body)))
        self.assertTrue(self.stream.closed)
        self.assert_closed()

    def test_midstream_failure_closes_response_and_client_without_retry(self):
        error = httpx.ReadTimeout("fixture stream interrupted")
        self.stream = DownloadStream([b"partial"], failure=error)
        with self.assertRaises(httpx.ReadTimeout) as caught:
            self.download()
        self.assertIs(caught.exception, error)
        self.assertEqual(len(self.requests), 1)
        self.assertTrue(self.stream.closed)
        self.assert_closed()

    def test_download_does_not_use_ambient_proxy_configuration(self):
        with patch.dict(
            "zanshinsdk.client.environ",
            {"HTTPS_PROXY": "not-a-proxy-url", "HTTP_PROXY": "not-a-proxy-url"},
        ):
            self.assertEqual(self.download().content, self.body)
        self.assert_closed()

    def test_logging_context_is_restored_when_download_is_nested(self):
        token = sdk._SDK_HTTPX_LOGGING.set(True)
        try:
            self.download()
            self.assertTrue(sdk._SDK_HTTPX_LOGGING.get())
        finally:
            sdk._SDK_HTTPX_LOGGING.reset(token)
        self.assert_closed()
