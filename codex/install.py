"""Install the three bundled skills into one existing project, without overwriting."""
import argparse
from pathlib import Path
import shutil
import tempfile

parser = argparse.ArgumentParser(description="仅向指定项目添加工作流创建、审计和演进技能")
parser.add_argument("project", type=Path)
parser.add_argument("--apply", action="store_true", help="实际复制，默认只预览")
args = parser.parse_args()
project = args.project.resolve(strict=True)
source = Path(__file__).resolve().parents[1] / ".agents/skills"
target = project / ".agents/skills"
names = ["harness-creator", "harness-audit", "harness-evolve"]
if not project.is_dir() or project in (Path.home(), Path(project.anchor)):
    parser.error("需要一个已有的项目目录")
for path in [target.parent, target, *(target / n for n in names)]:
    if path.is_symlink() or (path.exists() and (not path.is_dir() or path.parent == target)):
        parser.error(f"路径冲突，未安装 {path}")
for name in names:
    folder = source / name
    if not (folder / "SKILL.md").is_file() or any(p.is_symlink() for p in folder.rglob("*")):
        parser.error(f"安装源不完整或含链接 {folder}")
    print("将添加", target / name)
if not args.apply:
    print("预览完成，未写入。使用 --apply 执行。")
else:
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        for name in names:
            shutil.copytree(source / name, Path(tmp) / name, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        for name in names:
            dest = target / name
            if dest.exists() or dest.is_symlink():
                parser.error(f"安装过程中发现冲突，已停止 {dest}")
            (Path(tmp) / name).rename(dest)
    print("已添加三个技能，请在目标项目新会话核对。")
