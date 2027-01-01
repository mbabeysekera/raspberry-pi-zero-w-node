"""Tests for the Pi-hole client, against a small fake API on this machine."""

import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tftstats.pihole import PiHole, PiHoleError, PiHoleStats

SUMMARY = {"queries": {"total": 200, "blocked": 50, "percent_blocked": 25.0},
           "gravity": {"domains_being_blocked": 1000}, "clients": {"active": 3}}


class FakeApi(BaseHTTPRequestHandler):
    def _reply(self, status, body=None):
        data = b"" if body is None else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body["password"] != "secret":
            return self._reply(401, {"session": {"valid": False, "sid": None}})
        self.server.logins += 1
        self.server.sid = f"sid{self.server.logins}"
        self._reply(200, {"session": {"valid": True, "sid": self.server.sid}})

    def do_GET(self):
        if self.headers["X-FTL-SID"] != self.server.sid:
            return self._reply(401, {})
        self._reply(200, SUMMARY if self.path == "/api/stats/summary" else {"blocking": "enabled"})

    def do_DELETE(self):
        self.server.sid = None
        self._reply(204)

    def log_message(self, *args):
        pass


class PiHoleTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        self.server.logins, self.server.sid = 0, None
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.password_file = Path(folder.name) / "cli_pw"
        self.password_file.write_text("secret\n")
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def client(self):
        return PiHole(self.url, self.password_file)

    def test_reads_stats_with_one_login(self):
        hole = self.client()
        self.assertEqual(hole.read(), PiHoleStats(200, 50, 25.0, 1000, 3, True))
        hole.read()
        self.assertEqual(self.server.logins, 1)

    def test_logs_in_again_when_the_session_is_gone(self):
        hole = self.client()
        hole.read()
        self.server.sid = "restarted"
        hole.read()
        self.assertEqual(self.server.logins, 2)

    def test_close_logs_out(self):
        hole = self.client()
        hole.read()
        hole.close()
        self.assertIsNone(self.server.sid)

    def test_wrong_password(self):
        self.password_file.write_text("wrong")
        with self.assertRaisesRegex(PiHoleError, "login rejected"):
            self.client().read()

    def test_missing_password_file(self):
        with self.assertRaisesRegex(PiHoleError, "no password file"):
            PiHole(self.url, self.password_file.with_name("nothing")).read()


if __name__ == "__main__":
    unittest.main()
