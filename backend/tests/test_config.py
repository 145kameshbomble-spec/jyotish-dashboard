import importlib

import backend.config as config_module


def test_allowed_origins_defaults_to_localhost_when_unset(monkeypatch):
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    reloaded = importlib.reload(config_module)
    assert reloaded.ALLOWED_ORIGINS == ["http://localhost:3000"]
    importlib.reload(config_module)  # restore original module state for other tests


def test_allowed_origins_parses_comma_separated_env_var(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://example.com, https://foo.vercel.app")
    reloaded = importlib.reload(config_module)
    assert reloaded.ALLOWED_ORIGINS == ["https://example.com", "https://foo.vercel.app"]
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    importlib.reload(config_module)


def test_ephe_path_and_places_db_path_are_overridable(monkeypatch, tmp_path):
    monkeypatch.setenv("EPHE_PATH", str(tmp_path / "ephe"))
    monkeypatch.setenv("GEONAMES_DATA", str(tmp_path / "places.sqlite3"))
    reloaded = importlib.reload(config_module)
    assert str(reloaded.EPHE_PATH) == str(tmp_path / "ephe")
    assert str(reloaded.PLACES_DB_PATH) == str(tmp_path / "places.sqlite3")
    monkeypatch.delenv("EPHE_PATH", raising=False)
    monkeypatch.delenv("GEONAMES_DATA", raising=False)
    importlib.reload(config_module)
