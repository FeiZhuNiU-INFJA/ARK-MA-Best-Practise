import json
import unittest
from unittest.mock import patch

from common.a2v_gateway import tos_download


class TokenLifetimeTests(unittest.TestCase):
    def setUp(self):
        self.now = 100000
        self.clock = self.enterContext(patch.object(tos_download.time, "time", return_value=self.now))
        self.cli = self.enterContext(patch.object(tos_download.subprocess, "run"))
        self.factory = self.enterContext(patch("tos.TosClientV2"))
        self.enterContext(patch.object(tos_download, "_account", None))
        for field in ("_client", "_expires_at", "_refresh_at"):
            self.enterContext(patch.object(tos_download, field))

    def token(self, lifetime):
        result = dict(ExpiredTimestamp=self.now + lifetime, AccessKey="a", SecretKey="s", SessionToken="t")
        self.cli.return_value.stdout = json.dumps({"status": "success", "data": {"Result": result}})

    def sign(self):
        tos_download._sign("account", "bucket", "file")
        return self.factory.return_value.pre_signed_url.call_args.kwargs["expires"]

    def test_short_lifetime_caps_link_and_reuses_client(self):
        self.token(936)
        self.assertEqual(self.sign(), 876)
        self.clock.return_value += 30
        self.assertEqual(self.sign(), 846)
        self.cli.assert_called_once()
        self.clock.return_value += 450
        self.token(7200)
        self.assertEqual(self.sign(), 900)
        self.assertEqual(self.cli.call_count, 2)

    def test_one_day_links_respect_both_limits(self):
        for lifetime, expected in ((2 * 86400, 86400), (21600, 21540)):
            self.token(lifetime)
            with patch.object(tos_download, "private_object", return_value=(str(lifetime), "bucket", "file")):
                tos_download.download_url({}, None, max_age=86400)
            self.assertEqual(self.factory.return_value.pre_signed_url.call_args.kwargs["expires"], expected)

    def test_insufficient_lifetime(self):
        for lifetime in (-1, 60):
            self.token(lifetime)
            with self.assertRaises(RuntimeError):
                self.sign()
        self.factory.assert_not_called()
