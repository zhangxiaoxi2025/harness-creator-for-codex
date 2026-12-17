"""Build a standalone ZIP without the original plugin namespace or local runs."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

parser = argparse.ArgumentParser(description="构建独立版，目标文件必须不存在")
parser.add_argument("output", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
bundle = "Harness-Creator-for-Codex-v1.0.0"
paths = ["LICENSE", "tests/test_codex.py", "codex/README.md", "codex/examples/list-check.json",
         "codex/verification.md", "codex/install.py", "codex/check_discovery.py",
         ".agents/skills/harness-creator/scripts/hc.py", ".agents/skills/harness-creator/references/design.md",
         ".agents/skills/harness-creator/references/example.json"]
for name in ("harness-creator", "harness-audit", "harness-evolve"):
    paths.extend(f".agents/skills/{name}/{f}" for f in ("SKILL.md", "agents/openai.yaml"))
files = {name: (root / name).read_bytes() for name in paths}
files["README.md"] = (root / "README.md").read_bytes()
files["codex/package.py"] = Path(__file__).read_bytes()
files["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())).encode()
with ZipFile(args.output, "x", compression=ZIP_DEFLATED) as out:
    for name, data in files.items():
        out.writestr(f"{bundle}/{name}", data)
print(sha256(args.output.read_bytes()).hexdigest(), args.output)
