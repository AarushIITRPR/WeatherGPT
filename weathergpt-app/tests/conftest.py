import pytest
from backend import credentials, agent


@pytest.fixture(autouse=True)
def isolate_credentials(tmp_path, monkeypatch):
    # Never read, overwrite or delete the user's saved key during tests.
    monkeypatch.setattr(credentials, 'FILE', tmp_path / 'model-credentials.dpapi')
    for key in (*credentials.KEY_NAMES.values(), 'MODEL_PROVIDER', 'GEMINI_MODEL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(agent, 'CONNECTION', {'verified': False, 'available_models': []})
    monkeypatch.setattr(agent, 'USAGE', {'requests': 0, 'successful_requests': 0, 'total_tokens': 0})
