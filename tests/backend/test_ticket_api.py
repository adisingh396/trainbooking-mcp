import json
import sys
from pathlib import Path
import importlib
import pytest
from fastapi.testclient import TestClient

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def import_app(module_name: str):
    mod = importlib.import_module(module_name)
    app = getattr(mod, "app", None)
    assert app is not None, f"{module_name} has no 'app'"
    return mod, app


def test_root_hello():
    _, app = import_app("ticket_api")
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json() == "sup bitch!!"


def test_trainsearch_requires_session(monkeypatch):
    mod, app = import_app("ticket_api")
    client = TestClient(app)

    # Force load_session to return None to simulate no session
    monkeypatch.setattr(mod, "load_session", lambda: None)
    resp = client.get("/trainsearch/?from_stn=LKO&to_stn=GZB&date=29-09-2025")
    assert resp.status_code == 200
    assert resp.json() == "OTP"

