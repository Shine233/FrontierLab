"""The CLI process sees selected context, not the host workspace or home."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from workspace_codex import build_invocation, model_catalog, probe_cli, sandbox_command
from workspace_common import WorkspaceError

PRESET_MODELS = [{"id": name, "label": name, "reasoning_efforts": ["ultra", "xhigh"],
                  "default_reasoning_effort": "ultra", "source": "workspace_preset"}
                 for name in ("gpt-6.3-astra", "gpt-6-astra", "gpt-6.1-sol", "gpt-5.6-sol", "gpt-6.2-sol")]


def test_model_catalog_reads_only_safe_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    (tmp_path / "config.toml").write_text('model = "configured-model"\nmodel_reasoning_effort = "high"\n[model_providers.private]\nbase_url = "https://secret.example"\nexperimental_bearer_token = "config-secret"\n')
    (tmp_path / "models_cache.json").write_text(json.dumps({
        "identity": {"token": "identity-secret"},
        "models": [{"slug": "example", "display_name": "Example", "default_reasoning_level": "medium",
                    "supported_reasoning_levels": [{"effort": "low", "description": "level-secret"}, {"effort": "high"}, {"effort": "https://secret.example/token"}, {"effort": 3}],
                    "auth": "model-secret"}],
    }))
    assert model_catalog() == {
        "default_model": "configured-model", "default_reasoning_effort": "high", "source": "workspace_presets + models_cache.json",
        "models": PRESET_MODELS + [{"id": "example", "label": "Example", "reasoning_efforts": ["low", "high"], "default_reasoning_effort": "medium"}],
    }
    assert "secret" not in json.dumps(model_catalog())


def test_invalid_config_does_not_block_library_bootstrap(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    (tmp_path / "config.toml").write_text('model = "unterminated')
    assert model_catalog() == {"models": PRESET_MODELS, "default_model": "", "default_reasoning_effort": "", "source": "workspace_presets"}


@pytest.mark.parametrize("content", [None, "{invalid", '[]', '{"models": {}}', b'\xff'])
def test_model_catalog_handles_missing_or_invalid_cache(tmp_path, monkeypatch, content):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    if content is not None:
        (tmp_path / "models_cache.json").write_bytes(content if isinstance(content, bytes) else content.encode())
    assert model_catalog() == {"default_model": "", "default_reasoning_effort": "", "models": PRESET_MODELS, "source": "workspace_presets"}


def test_preferred_models_survive_stale_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    (tmp_path / "models_cache.json").write_text(json.dumps({"models": [
        {"slug": "gpt-6.2-sol", "supported_reasoning_levels": [{"effort": "low"}]},
    ]}))
    assert model_catalog()["models"] == PRESET_MODELS


@pytest.mark.skipif(not shutil.which("bwrap"), reason="bwrap unavailable")
def test_os_boundary_denies_host_reads_and_work_writes(tmp_path):
    job = tmp_path / "jobs/t/attempts/1"
    job.mkdir(parents=True)
    (job / "selected.txt").write_text("selected")
    home = tmp_path / "codex-home"
    home.mkdir()
    secret = tmp_path / "private.txt"
    secret.write_text("host-only")
    command = sandbox_command(Path("/usr/bin/python3"), job, home, None)
    script = f"from pathlib import Path;assert Path('/work/selected.txt').read_text()=='selected';assert not Path({str(secret)!r}).exists();assert not Path('/Workspace/FrontierLab').exists();Path('/codex/runtime').write_text('ok');\ntry:Path('/work/forbidden').write_text('bad')\nexcept OSError:pass\nelse:raise AssertionError('work writable')"
    result = subprocess.run(command + ["-c", script], capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert (home / "runtime").read_text() == "ok"
    assert not (job / "forbidden").exists()


def test_exec_resume_keep_security_policy_and_no_secret_argv(tmp_path, monkeypatch):
    host_home = tmp_path / "user-home"
    host_home.mkdir()
    (host_home / "config.toml").write_text('model_reasoning_effort = "high"\n')
    monkeypatch.setenv("CODEX_HOME", str(host_home))
    job = tmp_path / "jobs/t/attempts/1"
    job.mkdir(parents=True)
    schema = job / "schema.json"
    schema.write_text('{}')
    settings = {"cli_path": shutil.which("codex"), "model": "", "network": False}
    for session in (None, "12345678-1234-1234-1234-123456789abc"):
        command, env = build_invocation(settings, job, session, schema)
        assert "bwrap" in command[0]
        assert "--ignore-user-config" in command and "--ignore-rules" in command
        assert "--last" not in command
        assert "danger-full-access" not in " ".join(command)
        assert "sandbox_mode=\"read-only\"" in command
        assert "features.shell_tool=false" in command
        assert "features.multi_agent=false" in command
        assert "web_search=\"disabled\"" in command
        assert 'model_reasoning_effort="high"' in command
        assert env["CODEX_HOME"] == "/codex"
        if session:
            assert "resume" in command and session in command
    with pytest.raises(WorkspaceError):
        build_invocation(settings, job, "--last", schema)
    command, _ = build_invocation({**settings, "reasoning_effort": "low"}, job, None, schema)
    assert 'model_reasoning_effort="low"' in command
    command, _ = build_invocation({**settings, "effective_model": "queued-model", "effective_reasoning_effort": "medium"}, job, None, schema)
    assert 'model="queued-model"' in command and 'model_reasoning_effort="medium"' in command


def test_probe_never_calls_model_or_echoes_auth():
    result = probe_cli(shutil.which("codex"))
    assert "version" in result
    assert result["isolation"] in ("verified", "blocked")
    assert "token" not in str(result).lower()
