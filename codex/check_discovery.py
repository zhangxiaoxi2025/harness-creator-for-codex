"""Read skills/list using a temporary Codex home. No conversation or model call."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]).resolve()
expected = {p.parent.name for p in (project / ".agents/skills").glob("*/SKILL.md")}
if not expected:
    sys.exit("未找到项目技能")
requests = [
    {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "hc_check", "version": "1.0.0"}}},
    {"method": "initialized", "params": {}},
    {"id": 2, "method": "skills/list", "params": {"cwds": [str(project)], "forceReload": True}},
]
with tempfile.TemporaryDirectory() as home:
    process = subprocess.Popen(["codex", "app-server", "--stdio"], cwd=project,
                               env={**os.environ, "CODEX_HOME": home, "HOME": home},
                               text=True, stdout=subprocess.PIPE, stdin=subprocess.PIPE,
                               stderr=subprocess.DEVNULL)
    try:
        import signal
        def timeout(*_):
            raise TimeoutError("等待 Codex 超时")
        signal.signal(signal.SIGALRM, timeout)
        signal.alarm(20)
        for message in requests:
            print(json.dumps(message), file=process.stdin, flush=True)
            if "id" not in message:
                continue
            for line in process.stdout:
                reply = json.loads(line)
                if reply.get("id") == message["id"]:
                    if "error" in reply:
                        sys.exit(str(reply["error"]))
                    break
            else:
                sys.exit("Codex 未返回所请求的响应")
        signal.alarm(0)
        entry = reply["result"]["data"][0]
        found = {s["name"] for s in entry["skills"] if s.get("enabled", True)
                 and Path(s["path"]).resolve().is_relative_to(project / ".agents/skills")}
        print("Codex 已识别", sorted(found))
        found = {name.split(":")[-1] for name in found}
        if expected - found:
            sys.exit(f"未识别 {sorted(expected - found)} {entry.get('errors', [])}")
    finally:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
