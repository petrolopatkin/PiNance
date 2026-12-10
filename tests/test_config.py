import pytest
import importlib
import app.config
import dotenv
def test_secret_key_is_missing(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(ValueError, match="SECRET_KEY is not set"):
        monkeypatch.setattr(dotenv, "load_dotenv", lambda: None)
        importlib.reload(app.config)