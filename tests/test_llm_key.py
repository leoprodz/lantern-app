import pytest

from lantern import llm


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    for name in llm.KEY_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(llm, "DOTENV", tmp_path / ".env")


def test_key_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("SUBQ_API_KEY", "from-env")
    assert llm._load_key() == "from-env"


def test_key_can_come_from_a_dotenv_file(tmp_path):
    (tmp_path / ".env").write_text('OTHER=1\nSUBQ_API_KEY="from-file"\n')
    assert llm._load_key() == "from-file"


def test_missing_key_gives_a_clear_error_without_private_paths():
    with pytest.raises(RuntimeError) as error:
        llm._load_key()
    message = str(error.value)
    assert "SUBQ_API_KEY" in message and ".env" in message
    assert "va" + "ult" not in message.lower() and "/Us" + "ers/" not in message
