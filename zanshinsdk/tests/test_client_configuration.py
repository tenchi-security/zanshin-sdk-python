import json
import unittest
from unittest.mock import patch

import zanshinsdk
from zanshinsdk.common.enums import Frequency


class TestClientConfiguration(unittest.TestCase):
    def setUp(self):
        with patch.dict("zanshinsdk.client.environ", {}, clear=True):
            self.client = zanshinsdk.Client(
                profile=None, api_key="test", api_url="https://api.example.test"
            )

    def tearDown(self):
        self.client._client.close()

    def test_client_context_manager_closes_connection_pool(self):
        with self.client as client:
            self.assertIs(client, self.client)
            self.assertFalse(client._client.is_closed)
        self.assertTrue(self.client._client.is_closed)

    def test_client_can_be_closed_explicitly(self):
        self.client.close()
        self.assertTrue(self.client._client.is_closed)

    def test_client_context_manager_closes_on_error_without_suppressing_it(self):
        with self.assertRaisesRegex(RuntimeError, "example failure"):
            with self.client:
                raise RuntimeError("example failure")
        self.assertTrue(self.client._client.is_closed)

    def test_schedule_serialization_handles_short_and_weekly_frequencies(self):
        every_six_hours = zanshinsdk.ScanTargetSchedule(frequency=Frequency.SIX_HOURS)
        self.assertEqual(every_six_hours.value(), {"frequency": "6h"})
        self.assertEqual(json.loads(every_six_hours.json()), {"frequency": "6h"})
        self.assertEqual(
            zanshinsdk.WEEKLY.value(),
            {"frequency": "7d", "timeOfDay": "NIGHT", "day": "SUNDAY"},
        )

    def test_missing_api_key_raises_before_creating_transport(self):
        with (
            patch.dict("zanshinsdk.client.environ", {}, clear=True),
            patch("zanshinsdk.client.isfile", return_value=False),
        ):
            with self.assertRaisesRegex(ValueError, "no API key found"):
                zanshinsdk.Client(
                    profile="default",
                    api_url="https://api.example.test",
                    user_agent="test",
                )

    def test_environment_fallback_uses_https_proxy_first(self):
        with patch.dict(
            "zanshinsdk.client.environ",
            {
                "ZANSHIN_API_KEY": "env-key",
                "ZANSHIN_API_URL": "https://env.example.test",
                "ZANSHIN_USER_AGENT": "env-agent",
                "HTTP_PROXY": "http://fallback.example.test",
                "HTTPS_PROXY": "http://secure.example.test",
            },
            clear=True,
        ):
            self.assertEqual(
                self.client._get_config_from_env_if_not_exists(None, None, None, None),
                (
                    "env-key",
                    "https://env.example.test",
                    "env-agent",
                    "http://secure.example.test",
                ),
            )

    def test_environment_fallback_uses_http_proxy_when_https_is_absent(self):
        with patch.dict(
            "zanshinsdk.client.environ",
            {"HTTP_PROXY": "http://fallback.example.test"},
            clear=True,
        ):
            self.assertEqual(
                self.client._get_config_from_env_if_not_exists(
                    "explicit", "https://api.example.test", "agent", None
                ),
                (
                    "explicit",
                    "https://api.example.test",
                    "agent",
                    "http://fallback.example.test",
                ),
            )

    def test_transport_is_recreated_if_previous_client_has_no_close_method(self):
        self.client._client.close()
        self.client._client = object()
        self.client._update_client()
        self.assertEqual(self.client._client.headers["Authorization"], "Bearer test")
