import unittest
from contextlib import ExitStack
from unittest.mock import Mock, patch
from uuid import UUID

import httpx

from zanshinsdk import Client

ORGANIZATION = "11111111-1111-4111-8111-111111111111"
TARGET = "22222222-2222-4222-8222-222222222222"
ENDPOINT = "https://dev.example.test/api"


class CertificateContractTest(unittest.TestCase):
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
        self.certificate = {
            "downloadLink": "https://download.example.test/public.pem?signature=private-query"
        }
        self.reply = Mock(return_value=httpx.Response(200, json=self.certificate))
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

    def generate(self, organization=ORGANIZATION, target=TARGET):
        return self.client.generate_organization_scan_target_certificate(
            organization, target
        )

    def test_certificate_issuance_uses_target_specific_route_and_sdk_transport(self):
        self.assertEqual(self.generate(), self.certificate)
        self.assertEqual(len(self.requests), 1)
        request = self.requests[0]
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.url.host, "dev.example.test")
        self.assertEqual(
            request.url.path,
            f"/api/organizations/{ORGANIZATION}/scantargets/{TARGET}/genCertificate",
        )
        self.assertEqual(request.content, b"")
        self.assertEqual(request.headers["authorization"], "Bearer fixture-key")
        self.assertEqual(self.client.api_url, ENDPOINT)
        self.assertFalse(self.client._client.follow_redirects)

    def test_uuid_objects_use_the_same_route(self):
        self.assertEqual(
            self.generate(UUID(ORGANIZATION), UUID(TARGET)), self.certificate
        )
        self.assertEqual(len(self.requests), 1)
        self.assertTrue(self.requests[0].url.path.endswith(f"/{TARGET}/genCertificate"))

    def test_invalid_ids_fail_before_the_transport(self):
        for organization, target in (("invalid", TARGET), (ORGANIZATION, "../invalid")):
            with (
                self.subTest(organization=organization, target=target),
                self.assertRaises(ValueError),
            ):
                self.generate(organization, target)
        self.assertFalse(self.requests)

    def test_redirects_and_api_errors_do_not_retry_certificate_issuance(self):
        for status in (302, 400, 401, 403, 404, 409, 429, 500):
            with self.subTest(status=status):
                self.reply.return_value = httpx.Response(
                    status, headers={"location": "https://another.example.test"}
                )
                count = len(self.requests)
                with self.assertRaises(httpx.HTTPStatusError) as caught:
                    self.generate()
                self.assertEqual(caught.exception.response.status_code, status)
                self.assertEqual(len(self.requests), count + 1)

    def test_transport_failure_is_not_retried(self):
        error = httpx.ReadTimeout("fixture timeout")
        self.reply.side_effect = error
        with self.assertRaises(httpx.ReadTimeout) as caught:
            self.generate()
        self.assertIs(caught.exception, error)
        self.assertEqual(len(self.requests), 1)

    def test_invalid_json_does_not_retry_the_mutation(self):
        self.reply.return_value = httpx.Response(200, content=b"not-json")
        with self.assertRaises(ValueError):
            self.generate()
        self.assertEqual(len(self.requests), 1)
