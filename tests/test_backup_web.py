import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import create_app
import backup
from test_app import HiddenInputs


class BackupWebTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only",
            "TEAM_MODE": True, "VISITOR_DATABASE_DIR": Path(temp.name) / "visitors"})
        self.client = self.app.test_client()
        self.other = self.app.test_client()
        self.client.post("/setup", data={**self.form("/setup"), "scenario": "student",
                                       "start_day": "2024-01-01"})

    def form(self, path="/backup", client=None):
        return HiddenInputs((client or self.client).get(path).get_data(as_text=True)).values

    def upload(self, raw, client=None, extra=None):
        client = client or self.client
        data = {**self.form(client=client), "confirm": "yes",
                "backup_file": (io.BytesIO(raw), "account.json")}
        data.update(extra or {})
        return client.post("/backup", data=data, follow_redirects=True)

    def test_download_cross_browser_restore_isolation_and_csrf_rotation(self):
        response = self.client.get("/backup/download")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        original = response.data
        old_csrf = self.form(client=self.other)["csrf"]
        page = self.upload(original, self.other)
        self.assertIn("계좌를 복원", page.get_data(as_text=True))
        self.assertNotEqual(old_csrf, self.form(client=self.other)["csrf"])
        self.assertEqual(self.other.get("/backup/download").json, json.loads(original))
        self.assertEqual(self.client.get("/backup/download").data, original)

    def test_reject_invalid_confirm_csrf_and_large_file_without_mutation(self):
        original = self.client.get("/backup/download").data
        for raw, extra in [(b"bad json", {}), (original, {"confirm": ""}),
                           (original, {"csrf": "wrong"}),
                           (b"x" * (backup.MAX_BYTES + 1), {})]:
            self.upload(raw, extra=extra)
            self.assertEqual(self.client.get("/backup/download").data, original)
        response = self.upload(b"x" * (backup.MAX_BYTES + 100000))
        self.assertEqual(response.status_code, 413)
        self.assertEqual(self.client.get("/backup/download").data, original)

    def test_large_valid_multipart_and_routes_on_both_screens(self):
        original = self.client.get("/backup/download").data
        # Exceeds the normal 8192-byte request limit but fits the backup limit.
        page = self.upload(original + b" " * 12000)
        self.assertIn("계좌를 복원", page.get_data(as_text=True))
        self.assertIn('href="/backup"', self.client.get("/dashboard").get_data(as_text=True))
        self.assertIn('href="/backup"', self.other.get("/setup").get_data(as_text=True))
        self.assertEqual(self.other.get("/backup/download").status_code, 302)
