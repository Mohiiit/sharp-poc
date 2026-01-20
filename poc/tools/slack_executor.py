#!/usr/bin/env python3
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import time
import urllib.parse
import urllib.request


API_BASE = "https://slack.com/api"
DEFAULT_POLL_INTERVAL = 2.0
DEFAULT_TIMEOUT = 3600
MAX_INLINE_CHARS = 3000
DONE_SENTINEL = "__SLACK_DONE__"


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y"}


def _slack_post(token: str, method: str, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/{method}",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8",
        },
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _slack_upload(token: str, channels: str, filename: str, content: str) -> dict:
    boundary = f"----slack-boundary-{int(time.time() * 1000)}"
    fields = [
        ("channels", channels),
        ("filename", filename),
        ("title", filename),
    ]
    lines = []
    for name, value in fields:
        lines.append(f"--{boundary}")
        lines.append(f'Content-Disposition: form-data; name="{name}"')
        lines.append("")
        lines.append(value)
    lines.append(f"--{boundary}")
    lines.append(
        f'Content-Disposition: form-data; name="file"; filename="{filename}"'
    )
    lines.append("Content-Type: text/plain; charset=utf-8")
    lines.append("")
    lines.append(content)
    lines.append(f"--{boundary}--")
    body = "\r\n".join(lines).encode("utf-8")

    req = urllib.request.Request(
        f"{API_BASE}/files.upload",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _is_runnable_command(command: str) -> bool:
    tokens = command.split()
    if not tokens:
        return False
    head = tokens[0]
    if head.startswith("./"):
        return True
    if shutil.which(head):
        return True
    if head in {"cd", "pwd", "ls", "echo", "cat", "export", "env", "set"}:
        return True
    return False


def _format_result(command: str, output: str, exit_code: int, duration: float) -> str:
    header = f"Exit code: {exit_code} | {duration:.2f}s"
    if not output.strip():
        return f"{header}\n(no output)"
    return f"{header}\n```{output}```"


def _tmux_new_session(name: str, command: str, workdir: pathlib.Path) -> None:
    quoted_cmd = shlex.quote(f"{command}; echo {DONE_SENTINEL}:$?")
    subprocess.run(
        [
            "tmux",
            "new-session",
            "-d",
            "-s",
            name,
            "-c",
            str(workdir),
            "bash",
            "-lc",
            quoted_cmd,
        ],
        check=True,
    )


def _tmux_capture(name: str) -> str:
    proc = subprocess.run(
        ["tmux", "capture-pane", "-pt", name, "-p"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return proc.stdout


def _tmux_has_session(name: str) -> bool:
    proc = subprocess.run(
        ["tmux", "has-session", "-t", name],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return proc.returncode == 0


def _parse_done(output: str) -> tuple[bool, int | None]:
    if DONE_SENTINEL not in output:
        return False, None
    last = output.rsplit(DONE_SENTINEL + ":", 1)[-1].strip()
    try:
        return True, int(last.split()[0])
    except ValueError:
        return True, None


def _load_state(path: pathlib.Path) -> dict:
    if not path.exists():
        return {"offset": 0}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return {"offset": 0}


def _save_state(path: pathlib.Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state))


def _read_new_lines(log_path: pathlib.Path, offset: int) -> tuple[list[str], int]:
    if not log_path.exists():
        return [], offset
    size = log_path.stat().st_size
    if offset > size:
        offset = 0
    with log_path.open("r", encoding="utf-8") as handle:
        handle.seek(offset)
        lines = handle.readlines()
        new_offset = handle.tell()
    return lines, new_offset


def _execute_via_tmux(
    token: str,
    channel_id: str,
    command: str,
    workdir: pathlib.Path,
    timeout: int,
) -> None:
    session_name = f"task-{int(time.time())}"
    try:
        _tmux_new_session(session_name, command, workdir)
    except Exception as exc:  # noqa: BLE001
        _slack_post(
            token,
            "chat.postMessage",
            {"channel": channel_id, "text": f"Failed to start `{session_name}`: {exc}"},
        )
        return

    _slack_post(
        token,
        "chat.postMessage",
        {"channel": channel_id, "text": f"Started `{session_name}` for `{command}`."},
    )

    started = time.time()
    exit_code = None
    while True:
        if time.time() - started > timeout:
            _slack_post(
                token,
                "chat.postMessage",
                {
                    "channel": channel_id,
                    "text": f"`{session_name}` timed out after {timeout}s.",
                },
            )
            return
        output = _tmux_capture(session_name)
        done, exit_code = _parse_done(output)
        if done:
            break
        time.sleep(1.0)

    duration = time.time() - started
    output = _tmux_capture(session_name)
    result_text = _format_result(command, output, exit_code or 0, duration)
    if len(result_text) <= MAX_INLINE_CHARS:
        _slack_post(
            token,
            "chat.postMessage",
            {"channel": channel_id, "text": result_text},
        )
        return

    upload = _slack_upload(
        token,
        channel_id,
        f"{session_name}.log",
        f"$ {command}\n\n{output}",
    )
    if upload.get("ok"):
        file_link = upload["file"]["permalink"]
        summary = f"Exit code: {exit_code} | {duration:.2f}s | Output: {file_link}"
    else:
        summary = f"Exit code: {exit_code} | {duration:.2f}s | Output upload failed"
    _slack_post(
        token,
        "chat.postMessage",
        {"channel": channel_id, "text": summary},
    )


def _execute_direct(
    token: str,
    channel_id: str,
    command: str,
    workdir: pathlib.Path,
    timeout: int,
) -> None:
    started = time.time()
    try:
        proc = subprocess.run(
            command,
            shell=True,
            cwd=str(workdir),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
        )
        output = proc.stdout
        exit_code = proc.returncode
    except subprocess.TimeoutExpired:
        _slack_post(
            token,
            "chat.postMessage",
            {"channel": channel_id, "text": f"Command timed out after {timeout}s"},
        )
        return
    except Exception as exc:  # noqa: BLE001
        _slack_post(
            token,
            "chat.postMessage",
            {"channel": channel_id, "text": f"Command failed: {exc}"},
        )
        return

    duration = time.time() - started
    result_text = _format_result(command, output, exit_code, duration)
    if len(result_text) <= MAX_INLINE_CHARS:
        _slack_post(
            token,
            "chat.postMessage",
            {"channel": channel_id, "text": result_text},
        )
        return

    upload = _slack_upload(
        token,
        channel_id,
        "command_output.txt",
        f"$ {command}\n\n{output}",
    )
    if upload.get("ok"):
        file_link = upload["file"]["permalink"]
        summary = f"Exit code: {exit_code} | {duration:.2f}s | Output: {file_link}"
    else:
        summary = f"Exit code: {exit_code} | {duration:.2f}s | Output upload failed"
    _slack_post(
        token,
        "chat.postMessage",
        {"channel": channel_id, "text": summary},
    )


def main() -> int:
    token = os.getenv("SLACK_BOT_TOKEN")
    channel_id = os.getenv("SLACK_CHANNEL_ID")
    if not token or not channel_id:
        print("Missing SLACK_BOT_TOKEN or SLACK_CHANNEL_ID")
        return 1

    log_path = pathlib.Path(os.getenv("SLACK_LOG_FILE", "/tmp/slack_instructions.log"))
    state_path = pathlib.Path(
        os.getenv("SLACK_EXECUTOR_STATE_FILE", "/tmp/slack_executor_state.json")
    )
    poll_interval = float(os.getenv("SLACK_POLL_INTERVAL", DEFAULT_POLL_INTERVAL))
    timeout = int(os.getenv("SLACK_COMMAND_TIMEOUT", DEFAULT_TIMEOUT))
    use_tmux = _env_bool("SLACK_EXECUTOR_USE_TMUX", True)
    workdir = pathlib.Path(
        os.getenv("SLACK_COMMAND_WORKDIR", pathlib.Path(__file__).resolve().parents[2])
    )

    state = _load_state(state_path)
    offset = int(state.get("offset", 0))
    print(f"Watching {log_path} for instructions.")

    while True:
        lines, offset = _read_new_lines(log_path, offset)
        if lines:
            state["offset"] = offset
            _save_state(state_path, state)
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            text = (payload.get("text") or "").strip()
            if not text:
                continue
            if not _is_runnable_command(text):
                _slack_post(
                    token,
                    "chat.postMessage",
                    {
                        "channel": channel_id,
                        "text": "I can run shell commands. Send a command like `ls -la` or `pwd`.",
                    },
                )
                continue
            if use_tmux:
                _execute_via_tmux(token, channel_id, text, workdir, timeout)
            else:
                _execute_direct(token, channel_id, text, workdir, timeout)

        time.sleep(poll_interval)


if __name__ == "__main__":
    raise SystemExit(main())
