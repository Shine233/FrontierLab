"""OS-isolated Codex invocation, independent of the queue and web settings."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib

from workspace_common import WorkspaceError, atomic_write

DISABLED = (
    "shell_tool", "unified_exec", "hooks", "plugins", "remote_plugin", "apps",
    "multi_agent", "multi_agent_v2", "multi_agent_v2_dynamic_tools", "code_mode",
    "code_mode_host", "computer_use", "browser_use", "browser_use_external",
    "in_app_browser", "view_image", "image_generation", "memories", "skill_search",
    "skill_mcp_dependency_install", "sleep_tool", "goals", "runtime_agent_instances",
)
PROVIDER_KEYS = {"name", "base_url", "wire_api", "env_key", "requires_openai_auth",
                 "request_max_retries", "stream_max_retries", "stream_idle_timeout_ms"}
PREFERRED_MODELS = ("gpt-6.3-astra", "gpt-6-astra", "gpt-6.1-sol", "gpt-5.6-sol", "gpt-6.2-sol")


def _native(cli):
    if not cli:
        raise WorkspaceError("本机没有 Codex CLI", 409)
    path = Path(cli).resolve()
    if not path.is_file() or not os.access(path, os.X_OK):
        raise WorkspaceError("Codex CLI 路径不可执行", 409)
    with path.open("rb") as file:
        header = file.read(4)
    if header == b"\x7fELF":
        return path
    if path.name == "codex.js" and path.parent.name == "bin":
        package = path.parent.parent
        candidates = list(package.glob("node_modules/@openai/codex-linux-*/vendor/*/bin/codex"))
        candidates += list(package.glob("vendor/*/bin/codex"))
        if len(candidates) == 1 and candidates[0].is_file():
            return candidates[0].resolve()
    raise WorkspaceError("需要已安装的原生 Codex 二进制；不执行自定义 shell 包装器", 409)


def sandbox_command(binary, job, cli_home, auth_path):
    """Mount only runtime libraries, this attempt and its CLI state."""
    bwrap = shutil.which("bwrap")
    if not bwrap:
        raise WorkspaceError("缺少 bwrap；已阻止未隔离的 AI 执行", 409)
    binary, job, cli_home = Path(binary).resolve(), Path(job).resolve(), Path(cli_home).resolve()
    command = [bwrap, "--die-with-parent", "--new-session", "--unshare-pid", "--unshare-ipc",
               "--unshare-uts", "--cap-drop", "ALL", "--proc", "/proc", "--dev", "/dev",
               "--tmpfs", "/tmp", "--dir", "/etc", "--dir", "/home", "--dir", "/home/worker"]
    for path in ("/usr", "/lib", "/lib64"):
        if Path(path).exists():
            command += ["--ro-bind", path, path]
    for path in ("/etc/ssl", "/etc/resolv.conf", "/etc/hosts", "/etc/nsswitch.conf"):
        if Path(path).exists():
            command += ["--ro-bind", str(Path(path).resolve()), path]
    command += ["--ro-bind", str(binary), "/codex-bin", "--ro-bind", str(job), "/work",
                "--bind", str(cli_home), "/codex"]
    if auth_path and Path(auth_path).is_file():
        command += ["--ro-bind", str(Path(auth_path).resolve()), "/codex/auth.json"]
    command += ["--chdir", "/work", "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
                "--setenv", "HOME", "/home/worker", "--setenv", "CODEX_HOME", "/codex",
                "--setenv", "LANG", "C.UTF-8"]
    for key in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "all_proxy", "no_proxy"):
        if os.environ.get(key):
            command += ["--setenv", key, os.environ[key]]
    return command + ["--", "/codex-bin"]


def _host_config():
    home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).resolve()
    path = home / "config.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, ValueError) as error:
        raise WorkspaceError("无法读取本机 Codex 的模型配置", 409) from error
    return home, data


def model_catalog():
    result = {
        "default_model": "",
        "default_reasoning_effort": "",
        "models": [{"id": name, "label": name, "reasoning_efforts": ["ultra", "xhigh"],
                    "default_reasoning_effort": "ultra", "source": "workspace_preset"}
                   for name in PREFERRED_MODELS],
        "source": "workspace_presets",
    }
    try:
        home, config = _host_config()
    except WorkspaceError:
        return result
    result.update(default_model=config.get("model") if isinstance(config.get("model"), str) else "",
                  default_reasoning_effort=config.get("model_reasoning_effort") if isinstance(config.get("model_reasoning_effort"), str) else "")
    try:
        cache = json.loads((home / "models_cache.json").read_text(encoding="utf-8"))
        if not isinstance(cache, dict) or not isinstance(cache.get("models"), list):
            return result
        for model in cache["models"]:
            if not isinstance(model, dict) or not isinstance(model.get("slug"), str) or not model["slug"]:
                continue
            if model["slug"] in PREFERRED_MODELS:
                continue
            levels = model.get("supported_reasoning_levels")
            result["models"].append({
                "id": model["slug"],
                "label": model.get("display_name") if isinstance(model.get("display_name"), str) else model["slug"],
                "reasoning_efforts": [level["effort"] for level in levels if isinstance(level, dict) and isinstance(level.get("effort"), str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", level["effort"])] if isinstance(levels, list) else [],
                "default_reasoning_effort": model.get("default_reasoning_level") if isinstance(model.get("default_reasoning_level"), str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", model["default_reasoning_level"]) else "",
            })
        result["source"] = "workspace_presets + models_cache.json"
    except (OSError, UnicodeError, ValueError):
        pass
    return result


def _prepare_home(cli_home, host_home, config):
    cli_home.mkdir(parents=True, exist_ok=True)
    cli_home.chmod(0o700)
    # Authentication is mounted read-only; no user instructions, hooks or MCP are copied.
    provider_name = config.get("model_provider")
    provider = config.get("model_providers", {}).get(provider_name, {})
    private_env = {}
    if provider.get("experimental_bearer_token"):
        private_env["FRONTIERLAB_PROVIDER_KEY"] = provider["experimental_bearer_token"]
    elif provider.get("env_key") and os.environ.get(provider["env_key"]):
        private_env["FRONTIERLAB_PROVIDER_KEY"] = os.environ[provider["env_key"]]
    return provider_name, provider, private_env


def build_invocation(settings, job, session_id, schema):
    binary = _native(settings.get("cli_path") or shutil.which("codex"))
    job, schema = Path(job).resolve(), Path(schema).resolve()
    if not schema.is_relative_to(job) or not schema.is_file():
        raise WorkspaceError("任务 schema 必须位于本次输入快照目录")
    if session_id is not None and not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", session_id):
        raise WorkspaceError("续聊需要明确 Codex 会话 UUID")
    task_dir = job.parent.parent if job.parent.name == "attempts" else job.parent
    state_dir = task_dir.parent.parent if task_dir.parent.name == "jobs" else task_dir.parent
    cli_home = state_dir / "cli" / task_dir.name
    host_home, config = _host_config()
    provider_name, provider, private_env = _prepare_home(cli_home, host_home, config)
    command = sandbox_command(binary, job, cli_home, host_home / "auth.json")
    # A private profile retains only the selected provider's credentials and URL.
    if private_env:
        # bwrap --setenv would expose secrets in /proc/cmdline; use the selected
        # provider's native token in private Codex config instead.
        lines = ["[model_providers.frontierlab]", 'name = "Host configured provider"']
        for key in sorted(PROVIDER_KEYS - {"name", "env_key"}):
            if key in provider:
                lines.append(key + " = " + json.dumps(provider[key]))
        lines.append("experimental_bearer_token = " + json.dumps(private_env["FRONTIERLAB_PROVIDER_KEY"]))
        atomic_write(cli_home / "config.toml", "\n".join(lines) + "\n")
        (cli_home / "config.toml").chmod(0o600)
    command += ["exec"]
    if session_id:
        command += ["resume"]
    # CODEX_HOME is a new task-private directory, never the host's config directory.
    # --ignore-user-config also ignores explicit provider profiles in CLI 0.172.0.
    if not private_env:
        command += ["--ignore-user-config"]
    command += ["--json", "--ignore-rules", "--skip-git-repo-check",
                "--output-schema", "/work/" + schema.relative_to(job).as_posix()]
    configs = {"sandbox_mode": "read-only", "approval_policy": "never", "web_search": "live" if settings.get("network") else "disabled",
               "project_doc_max_bytes": 0, "mcp_servers": {}, "skills.config": [],
               "agents.enabled": False, "skills.include_instructions": False,
               "skills.bundled.enabled": False, "features.skip_host_skill_discovery": True}
    configs.update({"features." + name: False for name in DISABLED})
    model = settings.get("effective_model", settings.get("model") or config.get("model"))
    if model:
        configs["model"] = model
    reasoning_effort = settings.get("effective_reasoning_effort", settings.get("reasoning_effort") or config.get("model_reasoning_effort"))
    if reasoning_effort:
        configs["model_reasoning_effort"] = reasoning_effort
    if private_env:
        configs["model_provider"] = "frontierlab"
    elif provider_name and provider:
        configs["model_provider"] = provider_name
        configs["model_providers." + provider_name] = {k: v for k, v in provider.items() if k in PROVIDER_KEYS}
    for key, value in configs.items():
        if isinstance(value, dict):
            encoded = "{" + ", ".join(json.dumps(k) + " = " + json.dumps(v) for k, v in value.items()) + "}"
        else:
            encoded = json.dumps(value)
        command += ["-c", key + "=" + encoded]
    if session_id:
        command += [session_id]
    command += ["-"]
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "CODEX_HOME": "/codex", "LANG": "C.UTF-8"}
    return command, env


def probe_cli(cli_path):
    result = {"status": "unavailable", "version": "", "isolation": "blocked", "auth": "unknown"}
    try:
        binary = _native(cli_path or shutil.which("codex"))
        version = subprocess.run([str(binary), "--version"], capture_output=True, text=True, timeout=10)
        if version.returncode:
            raise WorkspaceError("Codex CLI 无法启动")
        result["version"] = version.stdout.strip()[:100]
        import tempfile
        with tempfile.TemporaryDirectory(prefix="frontierlab-probe-") as temporary:
            directory = Path(temporary)
            (directory / "job").mkdir()
            (directory / "home").mkdir()
            command = sandbox_command(binary, directory / "job", directory / "home", None)
            check = subprocess.run(command + ["--version"], capture_output=True, text=True, timeout=10)
            if check.returncode:
                raise WorkspaceError("bwrap 隔离不可用；任务保持阻塞")
        home, config = _host_config()
        provider = config.get("model_providers", {}).get(config.get("model_provider"), {})
        result.update(status="ready", isolation="verified", auth="configured" if (home / "auth.json").is_file() or provider.get("experimental_bearer_token") or os.environ.get(provider.get("env_key", "")) else "not_configured",
                      model=config.get("model", ""), network_scope="模型服务联网；资料只来自选中快照")
    except (WorkspaceError, OSError, subprocess.SubprocessError) as error:
        result["error"] = str(error)[:240]
    return result
