"""Read statistics from the Pi-hole v6 API, using only the standard library."""

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

URL = "http://127.0.0.1"
# Written by Pi-hole for its own command line tool; readable by the "pihole" group.
PASSWORD_FILE = "/etc/pihole/cli_pw"


@dataclass(frozen=True)
class PiHoleStats:
    queries: int
    blocked: int
    percent_blocked: float
    domains: int
    clients: int
    blocking: bool


class PiHoleError(Exception):
    """The message is short enough to show on the display."""


class PiHole:
    def __init__(self, url=URL, password_file=PASSWORD_FILE, timeout=3.0):
        self._api = url.rstrip("/") + "/api/"
        self._password_file = Path(password_file)
        self._timeout = timeout
        self._session = None  # request headers once logged in

    def _request(self, path, method="GET", body=None):
        request = urllib.request.Request(
            self._api + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json", **(self._session or {})},
            method=method,
        )
        with urllib.request.urlopen(request, timeout=self._timeout) as response:
            text = response.read()
        return json.loads(text) if text else {}

    def _login(self):
        self._session = None
        try:
            password = self._password_file.read_text().strip()
        except PermissionError:
            raise PiHoleError("no permission") from None
        except FileNotFoundError:
            raise PiHoleError("no password file") from None
        try:
            session = self._request("auth", "POST", {"password": password})["session"]
        except urllib.error.HTTPError as err:
            if err.code != 401:
                raise
            raise PiHoleError("login rejected") from None
        if not session["valid"]:
            raise PiHoleError("login rejected")
        # A Pi-hole without a password gives a valid session with no id.
        self._session = {"X-FTL-SID": session["sid"]} if session["sid"] else {}

    def _get(self, path):
        if self._session is None:
            self._login()
        try:
            return self._request(path)
        except urllib.error.HTTPError as err:
            if err.code != 401:
                raise
        self._login()  # the session expired or Pi-hole restarted
        return self._request(path)

    def read(self):
        try:
            summary = self._get("stats/summary")
            blocking = self._get("dns/blocking")
            return PiHoleStats(
                queries=summary["queries"]["total"],
                blocked=summary["queries"]["blocked"],
                percent_blocked=summary["queries"]["percent_blocked"],
                domains=summary["gravity"]["domains_being_blocked"],
                clients=summary["clients"]["active"],
                blocking=blocking["blocking"] == "enabled",
            )
        except urllib.error.HTTPError as err:
            raise PiHoleError(f"HTTP error {err.code}") from None
        except OSError:  # includes URLError and timeouts
            raise PiHoleError("not reachable") from None
        except (ValueError, KeyError, TypeError):
            raise PiHoleError("bad response") from None

    def close(self):
        """Log out, so that the session does not use up one of Pi-hole's API seats."""
        if self._session:
            try:
                self._request("auth", "DELETE")
            except (OSError, ValueError):
                pass
        self._session = None
