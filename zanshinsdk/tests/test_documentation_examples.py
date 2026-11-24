"""Keep the introductory code blocks executable without a live API key."""

import json
import os
import re
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import httpx

ROOT = Path(__file__).resolve().parents[2]
ORGANIZATION = "00000000-0000-0000-0000-000000000000"
TARGET = "22222222-2222-4222-8222-222222222222"
ALERT = "33333333-3333-4333-8333-333333333333"


class TestDocumentationExamples(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.me_status = 200
        real_client = httpx.Client

        def make_client(**kwargs):
            return real_client(
                transport=httpx.MockTransport(self.respond), trust_env=False, **kwargs
            )

        env = patch.dict(os.environ, {"ZANSHIN_API_KEY": "example-key"}, clear=True)
        no_config = patch("zanshinsdk.client.isfile", return_value=False)
        transport = patch("zanshinsdk.client.httpx.Client", side_effect=make_client)
        for patcher in (env, no_config, transport):
            patcher.start()
            self.addCleanup(patcher.stop)

    def respond(self, request):
        self.requests.append(request)
        self.assertEqual(request.headers["authorization"], "Bearer example-key")
        if request.url.path == "/me":
            return httpx.Response(self.me_status, json={"id": "person"})
        if request.url.path == "/organizations":
            return httpx.Response(
                200, json={"data": [{"id": ORGANIZATION, "name": "Example"}]}
            )
        if request.url.path == f"/organizations/{ORGANIZATION}/scantargets":
            if request.method == "POST":
                return httpx.Response(201, json={"id": TARGET})
            return httpx.Response(
                200,
                json={"data": [{"id": TARGET, "name": "Example", "kind": "DOMAIN"}]},
            )
        if request.url.path == f"/organizations/{ORGANIZATION}/alerts":
            return httpx.Response(
                200, json={"data": [{"id": ALERT, "severity": "HIGH"}]}
            )
        return httpx.Response(404, json={"error": "unexpected route"})

    def run_example(self, file_name, index=0):
        path = ROOT / file_name
        blocks = re.findall(r"```python\n(.*?)\n```", path.read_text(), re.DOTALL)
        output = StringIO()
        with redirect_stdout(output):
            exec(compile(blocks[index], str(path), "exec"), {})
        return output.getvalue()

    def test_read_only_examples(self):
        self.assertIn(ORGANIZATION, self.run_example("README.md"))
        self.assertIn(ORGANIZATION, self.run_example("docs/how-to-start.md"))
        self.assertIn(ORGANIZATION, self.run_example("docs/workflows.md"))
        self.assertIn(TARGET, self.run_example("docs/workflows.md", 1))
        self.assertIn(ALERT, self.run_example("docs/workflows.md", 2))

    def test_scan_target_example(self):
        self.assertIn(TARGET, self.run_example("docs/scan-targets.md"))
        request = self.requests[-1]
        self.assertEqual(request.method, "POST")
        self.assertEqual(
            json.loads(request.content)["credential"], {"domain": "your-domain.example"}
        )
        self.assertEqual(self.run_example("zanshinsdk/docs/README.md"), "")
        self.assertEqual(
            json.loads(self.requests[-1].content)["credential"],
            {"domain": "your-domain.example"},
        )

    def test_error_example(self):
        self.me_status = 503
        self.assertIn(
            "Zanshin API returned HTTP 503", self.run_example("docs/workflows.md", 3)
        )
