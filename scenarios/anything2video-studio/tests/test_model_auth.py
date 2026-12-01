import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from ma import Client


class ModelAuthorizationTests(unittest.TestCase):
    native = {"id": "doubao-seed-evolving"}
    external = {"id": "gpt-6.1-terra", "provider": "openrouter", "base_url": "https://www.tokenlinks.ai/v1/responses"}

    def client(self, model, tokenlinks=None, internal=None):
        # Test credentials are fixtures, never taken from the user's environment.
        env = {"ARK_API_KEY": "test-ark"}
        if internal:
            env["ARK_API_KEY_INTERNAL"] = internal
        if tokenlinks:
            env["TOKENLINKS_API_KEY"] = tokenlinks
        with patch.dict("os.environ", env, clear=True), patch("ma.load", return_value={}):
            return Client(model_config=model)

    def test_native_create_and_resume_use_only_ark_even_with_external_key(self):
        client = self.client(self.native, "test-tokenlinks")
        requests = []

        def respond(req, **kwargs):
            requests.append(req)
            return io.BytesIO(json.dumps({"id": "native", "agent": {"model": self.native}}).encode())

        with patch("urllib.request.urlopen", side_effect=respond):
            client.request("POST", "/sessions", {"agent": {"model": self.native}})
            client.request("POST", "/sessions/native/events", {"events": []})
        self.assertEqual([req.method for req in requests], ["POST", "GET", "POST"])
        for req in requests:
            self.assertEqual(req.headers["Authorization"], "Bearer test-ark")
            self.assertNotIn("X-user-model-header-authorization", req.headers)

    def test_native_without_tokenlinks_key(self):
        client = self.client(self.native)
        self.assertIsNone(client.model_key(self.native))
        with self.assertRaisesRegex(ValueError, "TOKENLINKS_API_KEY"):
            client.model_key(self.external)

    def test_old_session_uses_its_snapshot_after_default_switch(self):
        client = self.client(self.native, "test-tokenlinks")
        requests = []

        def respond(req, **kwargs):
            requests.append(req)
            if req.method == "GET":
                return io.BytesIO(json.dumps({"id": "old", "agent": {"model": self.external}}).encode())
            return io.BytesIO(b"{}")

        with patch("urllib.request.urlopen", side_effect=respond):
            client.request("POST", "/sessions/old/events", {"events": []})
        self.assertEqual([req.method for req in requests], ["GET", "POST"])
        self.assertNotIn("X-user-model-header-authorization", requests[0].headers)
        self.assertEqual(requests[1].headers["X-user-model-header-authorization"], "Bearer test-tokenlinks")

    def test_employee_endpoint_uses_its_own_key(self):
        path = Path(__file__).resolve().parents[1] / "config/model-ark-internal-sol.json"
        model = json.loads(path.read_text())
        with self.assertRaisesRegex(ValueError, "ARK_API_KEY_INTERNAL"):
            self.client(model, "test-tokenlinks").model_key(model)
        client = self.client(model, internal="employee-secret")
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b"{}")) as send:
            client.request("POST", "/sessions", {"agent": {"model": model}})
        headers = send.call_args.args[0].headers
        self.assertEqual(headers["Authorization"], "Bearer test-ark")
        self.assertEqual(headers["X-user-model-header-authorization"], "Bearer employee-secret")
        self.assertEqual(client.clean("employee-secret"), "[REDACTED]")

    def test_unbound_external_endpoint_is_rejected(self):
        client = self.client(self.native, "test-tokenlinks")
        with self.assertRaisesRegex(ValueError, "No credential binding"):
            client.model_key(dict(self.external, base_url="https://unconfigured.example/v1"))


if __name__ == "__main__":
    unittest.main()
