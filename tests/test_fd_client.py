"""football-data.org client retries and which fetch failures fail the daily run.

No network: the HTTP session is replaced by a stub, and sleeps are skipped.
"""
import json

import pytest
import requests

import fd_client
import fetch_fd


class Resp:
    def __init__(self, status, body=None):
        self.status_code = status
        self._body = body or {}

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")


class Session:
    """Plays back a list of responses; an exception in the list is raised instead."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = 0
        self.headers = {}

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(fd_client.time, "sleep", lambda s: None)


def client(script):
    c = fd_client.Client(token="test")
    c.session = Session(script)
    return c


def test_dropped_connection_is_retried():
    c = client([requests.ConnectionError("Remote end closed connection without response"),
                Resp(200, {"ok": 1})])
    assert c.get("/x") == {"ok": 1}
    assert c.session.calls == 2


def test_server_error_and_rate_limit_are_retried():
    c = client([Resp(500), Resp(429), Resp(200, {"ok": 2})])
    assert c.get("/x") == {"ok": 2}


def test_gives_up_after_three_attempts():
    c = client([Resp(503), Resp(503), Resp(503)])
    with pytest.raises(requests.HTTPError):
        c.get("/x")
    assert c.session.calls == fd_client.ATTEMPTS


def test_connection_error_raised_after_last_attempt():
    c = client([requests.ConnectionError("a"), requests.ConnectionError("b"), requests.ConnectionError("c")])
    with pytest.raises(requests.ConnectionError):
        c.get("/x")


def test_client_error_is_not_retried():
    c = client([Resp(403), Resp(200)])
    with pytest.raises(requests.HTTPError):
        c.get("/x")
    assert c.session.calls == 1


def test_failed_head_to_head_does_not_fail_the_run(tmp_path, monkeypatch):
    """The 28 Nov failure: every competition fetched, one head-to-head call dropped, exit 1."""
    monkeypatch.setattr(fetch_fd, "RAW", tmp_path)
    monkeypatch.setattr(fetch_fd, "HISTORY", tmp_path / "history")
    monkeypatch.setattr(fetch_fd, "H2H", tmp_path / "h2h_cache.json")
    monkeypatch.setattr(fetch_fd, "H2H_NEXT", tmp_path / "h2h_next.json")

    class Fake:
        def get(self, path, **params):
            if "head2head" in path:
                raise requests.ConnectionError("Remote end closed connection without response")
            if path.endswith("/matches") and "season" in params:
                return {"matches": []}
            if path.endswith("/matches"):
                return {"filters": {"season": "2026"}, "matches": [{
                    "id": 1, "utcDate": "2099-01-01T20:00:00Z", "status": "TIMED",
                    "homeTeam": {"id": 81, "name": "FC Barcelona"},
                    "awayTeam": {"id": 558, "name": "RC Celta de Vigo"}}]}
            return {"standings": [], "scorers": []}

    monkeypatch.setattr(fetch_fd, "Client", Fake)
    monkeypatch.setattr(fetch_fd, "datetime", _FixedNow)
    assert fetch_fd.main() == 0
    meta = json.loads((tmp_path / "_fetched_at.json").read_text())
    assert any("head2head" in f for f in meta["failures"])


def test_failed_competition_fetch_still_fails_the_run(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch_fd, "RAW", tmp_path)
    monkeypatch.setattr(fetch_fd, "HISTORY", tmp_path / "history")
    monkeypatch.setattr(fetch_fd, "H2H", tmp_path / "h2h_cache.json")
    monkeypatch.setattr(fetch_fd, "H2H_NEXT", tmp_path / "h2h_next.json")

    class Fake:
        def get(self, path, **params):
            if path == "/competitions/PL/standings":
                raise requests.HTTPError("500")
            if path.endswith("/matches"):
                return {"filters": {"season": "2026"}, "matches": []}
            return {"standings": [], "scorers": []}

    monkeypatch.setattr(fetch_fd, "Client", Fake)
    assert fetch_fd.main() == 1


class _FixedNow(fetch_fd.datetime):
    """Keeps the 2099 fixture inside the scoring window."""

    @classmethod
    def now(cls, tz=None):
        return fetch_fd.datetime(2098, 12, 30, tzinfo=tz)
