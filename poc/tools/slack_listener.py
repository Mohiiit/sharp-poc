#!/usr/bin/env python3
import json
import os
import pathlib
import subprocess
import time
import urllib.parse
import urllib.request
import shutil
import shlex
import threading


API_BASE = "https://slack.com/api"
DEFAULT_POLL_INTERVAL = 2.0
DEFAULT_TIMEOUT = 3600
MAX_INLINE_CHARS = 3000
MAX_STATUS_LINES = 40
DONE_SENTINEL = "__SLACK_DONE__"


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y"}


def _format_bullets(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return text
    if lines[0].startswith("- "):
        return "\n".join(lines)
    return "\n".join(f"- {line}" for line in lines)


def _maybe_bullets(text: str, enabled: bool) -> str:
    if not enabled:
        return text
    if "```" in text:
        return text
    return _format_bullets(text)


BULLET_MESSAGES = _env_bool("SLACK_BULLET_MESSAGES", True)


def _slack_get(token: str, method: str, params: dict) -> dict:
    query = urllib.parse.urlencode(params)
    url = f"{API_BASE}/{method}?{query}"
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _slack_post(token: str, method: str, payload: dict) -> dict:
    if method == "chat.postMessage" and "text" in payload:
        payload = dict(payload)
        payload["text"] = _maybe_bullets(payload["text"], BULLET_MESSAGES)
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


def _load_state(path: pathlib.Path) -> dict:
    if not path.exists():
        return {"last_ts": "0"}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return {"last_ts": "0"}


def _save_state(path: pathlib.Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state))


def _log_instruction(path: pathlib.Path, user: str, text: str, ts: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"ts": ts, "user": user, "text": text})
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def _format_result(command: str, output: str, exit_code: int, duration: float) -> str:
    header = f"Exit code: {exit_code} | {duration:.2f}s"
    if not output.strip():
        return f"{header}\n(no output)"
    return f"{header}\n```{output}```"


def _run_command(command: str, workdir: pathlib.Path, timeout: int) -> tuple[str, int, float]:
    started = time.time()
    proc = subprocess.run(
        command,
        shell=True,
        cwd=str(workdir),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=timeout,
    )
    duration = time.time() - started
    return proc.stdout, proc.returncode, duration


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


def _tail_lines(text: str, limit: int) -> str:
    lines = text.splitlines()
    if len(lines) <= limit:
        return text
    return "\n".join(lines[-limit:])


def main() -> int:
    token = os.getenv("SLACK_BOT_TOKEN")
    channel_id = os.getenv("SLACK_CHANNEL_ID")
    if not token or not channel_id:
        print("Missing SLACK_BOT_TOKEN or SLACK_CHANNEL_ID")
        return 1

    execute_commands = _env_bool("SLACK_EXECUTE_COMMANDS", False)
    ack_instructions = False
    react_instructions = _env_bool("SLACK_REACT_INSTRUCTIONS", True)
    instruction_emoji = os.getenv("SLACK_INSTRUCTION_EMOJI", "eyes")
    use_tmux = _env_bool("SLACK_USE_TMUX", True)
    reply_in_thread = _env_bool("SLACK_REPLY_IN_THREAD", True)
    poll_interval = float(os.getenv("SLACK_POLL_INTERVAL", DEFAULT_POLL_INTERVAL))
    timeout = int(os.getenv("SLACK_COMMAND_TIMEOUT", DEFAULT_TIMEOUT))
    state_path = pathlib.Path(
        os.getenv("SLACK_STATE_FILE", "/tmp/slack_listener_state.json")
    )
    instruction_log = pathlib.Path(
        os.getenv("SLACK_LOG_FILE", "/tmp/slack_instructions.log")
    )
    workdir = pathlib.Path(
        os.getenv("SLACK_COMMAND_WORKDIR", pathlib.Path(__file__).resolve().parents[2])
    )

    auth = _slack_post(token, "auth.test", {})
    if not auth.get("ok"):
        print(f"Slack auth failed: {auth}")
        return 1
    bot_user_id = auth.get("user_id")

    state = _load_state(state_path)
    last_ts = state.get("last_ts", "0")
    tasks: dict[str, dict] = {}
    tasks_lock = threading.Lock()
    task_counter = 0

    print(f"Listening on channel {channel_id} as {bot_user_id}")
    while True:
        history = _slack_get(
            token,
            "conversations.history",
            {"channel": channel_id, "limit": 200, "oldest": last_ts},
        )
        if not history.get("ok"):
            print(f"History fetch failed: {history}")
            time.sleep(poll_interval)
            continue

        messages = history.get("messages", [])
        new_messages = [
            msg
            for msg in messages
            if msg.get("ts") and msg["ts"] > last_ts and msg.get("type") == "message"
        ]
        new_messages.sort(key=lambda msg: msg["ts"])

        for msg in new_messages:
            last_ts = msg["ts"]
            state["last_ts"] = last_ts
            _save_state(state_path, state)

            if msg.get("subtype"):
                continue
            if msg.get("bot_id") or msg.get("user") == bot_user_id:
                continue

            text = (msg.get("text") or "").strip()
            if not text:
                continue
            mention_token = f"<@{bot_user_id}>"
            if mention_token in text:
                text = text.replace(mention_token, "").strip()
                if not text:
                    payload = {
                        "channel": channel_id,
                        "text": "Send a shell command (example: `ls -la`).",
                    }
                    if reply_in_thread:
                        payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                    _slack_post(token, "chat.postMessage", payload)
                    continue

            if text.lower() in {"help", "commands"}:
                response = (
                    "Send a shell command to run it in a tmux session.\n"
                    "Use `status` to list sessions or `status <name>` to fetch output."
                )
                payload = {"channel": channel_id, "text": response}
                if reply_in_thread:
                    payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                _slack_post(token, "chat.postMessage", payload)
                continue
            if not execute_commands:
                _log_instruction(instruction_log, msg.get("user") or "", text, msg["ts"])
                if react_instructions:
                    _slack_post(
                        token,
                        "reactions.add",
                        {
                            "channel": channel_id,
                            "name": instruction_emoji,
                            "timestamp": msg["ts"],
                        },
                    )
                if ack_instructions:
                    response = "Instruction received."
                    payload = {"channel": channel_id, "text": response}
                    if reply_in_thread:
                        payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                    _slack_post(token, "chat.postMessage", payload)
                continue
            if text.lower().startswith("status"):
                parts = text.split(maxsplit=1)
                if len(parts) == 1:
                    with tasks_lock:
                        if not tasks:
                            summary = "No tracked tmux sessions yet."
                        else:
                            lines = []
                            for name, info in tasks.items():
                                lines.append(f"{name}: {info['status']} | {info['command']}")
                            summary = "Tracked sessions:\n" + "\n".join(lines)
                    payload = {"channel": channel_id, "text": summary}
                    if reply_in_thread:
                        payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                    _slack_post(token, "chat.postMessage", payload)
                    continue

                session = parts[1].strip()
                if not _tmux_has_session(session):
                    payload = {"channel": channel_id, "text": f"No tmux session named `{session}`."}
                    if reply_in_thread:
                        payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                    _slack_post(token, "chat.postMessage", payload)
                    continue

                output = _tmux_capture(session)
                done, exit_code = _parse_done(output)
                tail = _tail_lines(output, MAX_STATUS_LINES)
                status_line = "done" if done else "running"
                if exit_code is not None:
                    status_line += f" | exit {exit_code}"
                message = f"{session}: {status_line}\n```{tail}```"
                if len(message) > MAX_INLINE_CHARS:
                    upload = _slack_upload(
                        token,
                        channel_id,
                        f"{session}.log",
                        output,
                    )
                    if upload.get("ok"):
                        message = f"{session}: {status_line} | Output: {upload['file']['permalink']}"
                    else:
                        message = f"{session}: {status_line} | Output upload failed"
                payload = {"channel": channel_id, "text": message}
                if reply_in_thread:
                    payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                _slack_post(token, "chat.postMessage", payload)
                continue
            if not _is_runnable_command(text):
                response = "I can run shell commands. Send a command like `ls -la` or `pwd`."
                payload = {"channel": channel_id, "text": response}
                if reply_in_thread:
                    payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                _slack_post(token, "chat.postMessage", payload)
                continue
            if use_tmux:
                with tasks_lock:
                    task_counter += 1
                    session_name = f"task-{int(time.time())}-{task_counter}"
                    tasks[session_name] = {
                        "command": text,
                        "status": "running",
                        "started_at": time.time(),
                    }

                try:
                    _tmux_new_session(session_name, text, workdir)
                except Exception as exc:  # noqa: BLE001
                    with tasks_lock:
                        tasks[session_name]["status"] = f"failed: {exc}"
                    payload = {"channel": channel_id, "text": f"Failed to start `{session_name}`: {exc}"}
                    if reply_in_thread:
                        payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                    _slack_post(token, "chat.postMessage", payload)
                    continue

                payload = {
                    "channel": channel_id,
                    "text": f"Started `{session_name}` for `{text}`.",
                }
                if reply_in_thread:
                    payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                _slack_post(token, "chat.postMessage", payload)

                def monitor(session: str, command: str) -> None:
                    start = time.time()
                    exit_code = None
                    while True:
                        if not _tmux_has_session(session):
                            break
                        output = _tmux_capture(session)
                        done, exit_code = _parse_done(output)
                        if done:
                            break
                        time.sleep(1.0)
                    duration = time.time() - start
                    if not _tmux_has_session(session):
                        status = "ended"
                        output = ""
                    else:
                        status = "done"
                        output = _tmux_capture(session)
                    with tasks_lock:
                        if session in tasks:
                            tasks[session]["status"] = status
                            tasks[session]["exit_code"] = exit_code
                            tasks[session]["duration"] = duration

                    result_text = _format_result(command, output, exit_code or 0, duration)
                    if len(result_text) <= MAX_INLINE_CHARS:
                        payload = {"channel": channel_id, "text": result_text}
                        if reply_in_thread:
                            payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                        _slack_post(token, "chat.postMessage", payload)
                        return

                    upload = _slack_upload(
                        token,
                        channel_id,
                        f"{session}.log",
                        f"$ {command}\n\n{output}",
                    )
                    if upload.get("ok"):
                        file_link = upload["file"]["permalink"]
                        summary = f"Exit code: {exit_code} | {duration:.2f}s | Output: {file_link}"
                    else:
                        summary = f"Exit code: {exit_code} | {duration:.2f}s | Output upload failed"
                    payload = {"channel": channel_id, "text": summary}
                    if reply_in_thread:
                        payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                    _slack_post(token, "chat.postMessage", payload)

                thread = threading.Thread(
                    target=monitor,
                    args=(session_name, text),
                    daemon=True,
                )
                thread.start()
                continue

            try:
                output, exit_code, duration = _run_command(text, workdir, timeout)
            except subprocess.TimeoutExpired:
                response = f"Command timed out after {timeout}s"
                payload = {"channel": channel_id, "text": response}
                if reply_in_thread:
                    payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                _slack_post(token, "chat.postMessage", payload)
                continue
            except Exception as exc:  # noqa: BLE001
                response = f"Command failed: {exc}"
                payload = {"channel": channel_id, "text": response}
                if reply_in_thread:
                    payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                _slack_post(token, "chat.postMessage", payload)
                continue

            result_text = _format_result(text, output, exit_code, duration)
            if len(result_text) <= MAX_INLINE_CHARS:
                payload = {"channel": channel_id, "text": result_text}
                if reply_in_thread:
                    payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
                _slack_post(token, "chat.postMessage", payload)
                continue

            upload = _slack_upload(
                token,
                channel_id,
                "command_output.txt",
                f"$ {text}\n\n{output}",
            )
            if upload.get("ok"):
                file_link = upload["file"]["permalink"]
                summary = f"Exit code: {exit_code} | {duration:.2f}s | Output: {file_link}"
            else:
                summary = f"Exit code: {exit_code} | {duration:.2f}s | Output upload failed"
            payload = {"channel": channel_id, "text": summary}
            if reply_in_thread:
                payload["thread_ts"] = msg.get("thread_ts") or msg["ts"]
            _slack_post(token, "chat.postMessage", payload)

        time.sleep(poll_interval)


if __name__ == "__main__":
    raise SystemExit(main())
