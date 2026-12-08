import pytest

from artworker import cli


def test_spinner_reports_success(capsys):
    with cli.spinner("Loading", "Loaded", "Failed"):
        pass
    output = capsys.readouterr().out
    assert "Loaded" in output and "Failed" not in output


def test_spinner_reports_failure_and_reraises(capsys):
    with pytest.raises(RuntimeError), cli.spinner("Loading", "Loaded", "Failed"):
        raise RuntimeError("boom")
    output = capsys.readouterr().out
    assert "Failed" in output and "Loaded" not in output


def test_main_returns_non_zero_exit_code_on_errors(monkeypatch, capsys):
    def run():
        raise cli.UserAbort("No albums found")

    monkeypatch.setattr(cli, "run", run)
    assert cli.main() == 1
    assert "No albums found" in capsys.readouterr().out
