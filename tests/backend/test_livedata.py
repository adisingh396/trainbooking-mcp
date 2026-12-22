import json
from urllib.parse import quote
import sys
from pathlib import Path
import types
import importlib
import pytest
from fastapi.testclient import TestClient

# Ensure project root is importable even if CWD changes
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def import_app(module_name: str):
    mod = importlib.import_module(module_name)
    app = getattr(mod, "app", None)
    assert app is not None, f"{module_name} has no 'app'"
    return mod, app


def test_root_works():
    mod, app = import_app("livedata")
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body, dict)
    assert body.get("message") == "Hello World"


def test_trainsearch_matches_from_cache_or_file(tmp_path, monkeypatch):
    # Prepare a tiny livedata.json to avoid network
    tiny = {
        "data": [
            {"train_name": "Lucknow Shatabdi"},
            {"train_name": "Gomti Express"},
        ]
    }
    tmp_file = tmp_path / "livedata.json"
    tmp_file.write_text(json.dumps(tiny))

    monkeypatch.chdir(tmp_path)

    mod, app = import_app("livedata")
    # Disable redis cache for test stability
    monkeypatch.setattr(mod, "CACHE_ENABLED", False, raising=False)

    client = TestClient(app)
    resp = client.get("/trainsearch/Shatabdi")
    assert resp.status_code == 200
    data = resp.json()
    assert any("Shatabdi" in name for name in data)



def test_cached_empty_result_skips_file(tmp_path, monkeypatch):
    mod, app = import_app("livedata")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(mod, "CACHE_ENABLED", True)
    monkeypatch.setattr(mod, "cachedata", lambda method, content: [])
    assert TestClient(app).get("/trainsearch/absent").json() == []


def test_search_uses_bundled_snapshot_outside_project(tmp_path, monkeypatch):
    mod, app = import_app("livedata")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(mod, "CACHE_ENABLED", False)
    module_dir = tmp_path / "backend"
    module_dir.mkdir()
    monkeypatch.setattr(mod, "__file__", str(module_dir / "livedata.py"))
    name = "Gomti Express"
    (module_dir / "livedata.json").write_text(json.dumps({"data": [{"train_name": name}]}))
    assert name in TestClient(app).get("/trainsearch/" + quote(name, safe="")).json()
