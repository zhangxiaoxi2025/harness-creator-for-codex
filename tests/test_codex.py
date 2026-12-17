"""Run all generated workflows in isolated directories, with synthetic evidence only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / ".agents/skills"
HC = SKILLS / "harness-creator/scripts/hc.py"
EXAMPLE = SKILLS / "harness-creator/references/example.json"
NAME = "release-check"


class HarnessTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.spec = json.loads(EXAMPLE.read_text())
        self.manifest = self.root / ".harness" / NAME / "manifest.json"
        self.skill = self.root / ".agents/skills" / NAME
        self.runner = self.skill / "scripts/run.py"
        self.inputs()

    def put(self, path, data):
        f = self.root / path
        f.parent.mkdir(exist_ok=True, parents=True)
        f.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False))
        return f

    def inputs(self):
        self.put("changes.txt", "离线阅读")
        self.put("notes.txt", "离线阅读和同步")

    def cli(self, *args, fail=False, tool=HC):
        result = subprocess.run([sys.executable, tool, *args], cwd=self.root, capture_output=True,
                                text=True, env={**os.environ, "HOME": str(self.root / "fake-home"),
                                                "CODEX_HOME": str(self.root / "fake-codex")})
        self.assertEqual(result.returncode, 2 if fail else 0, msg=(args, result.stderr, result.stdout))
        return result.stderr if fail else json.loads(result.stdout)

    def create(self, **kwargs):
        return self.cli("create", self.put("spec.json", self.spec), **kwargs)

    def invoke(self, cmd, *args, **kwargs):
        return self.cli(cmd, NAME, "test", *args, tool=self.runner, **kwargs)

    def status(self):
        return self.invoke("status")["steps"]

    def finish(self, step, ticket=None, result="pass", fail=False, **extra):
        if ticket is None:
            ticket = self.invoke("start", step)["ticket"]
        report = self.put("report.json", dict(result=result, summary="合成样例", evidence=["changes.txt:1"], **extra))
        return self.invoke("finish", step, "--ticket", ticket, "--report", report.name, fail=fail)

    def test_read_only_and_existing_guidance(self):
        rules = self.put("AGENTS.md", "用户规则\n")
        self.create()
        before = self.snapshot()
        self.assertFalse(self.cli("audit", NAME)["runtime_verified"])
        self.cli("diff", "spec.json")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(rules.read_text(), "用户规则\n")
        role = self.root / ".codex/agents/release-check-review.toml"
        self.assertEqual(tomllib.loads(role.read_text())["name"], "release_check_review")
        self.create(fail=True)
        self.assertEqual(self.snapshot(), before)

    def snapshot(self):
        return {f.relative_to(self.root): f.read_bytes() for f in self.root.rglob("*") if f.is_file()}

    def test_reject_unsafe_graph_and_paths(self):
        for bad in ("../escape", "/tmp/example", ".git/config", "a/../b"):
            self.spec["inputs"] = [bad]
            self.create(fail=True)
        self.spec["inputs"] = ["changes.txt"]
        self.spec["steps"][0]["needs"] = ["summary"]
        self.create(fail=True)
        self.spec["steps"][0]["needs"] = []
        self.spec["max_calls"] = 0
        self.create(fail=True)
        self.assertFalse(self.manifest.exists())

    def test_no_symlink_escape_or_overwrite(self):
        folder = self.root / "other"
        folder.mkdir()
        (self.root / ".agents").symlink_to(folder, target_is_directory=True)
        self.create(fail=True)
        self.assertFalse(list(folder.iterdir()))
        (self.root / ".agents").unlink()
        existing = self.put(".codex/agents/release-check-review.toml", "手动定义")
        self.create(fail=True)
        self.assertEqual(existing.read_text(), "手动定义")
        self.assertFalse(self.runner.exists())

    def test_resume_approval_receipt_and_stale(self):
        self.create()
        self.invoke("new")
        self.invoke("new", fail=True)
        self.invoke("start", "review", fail=True)
        self.finish("draft")
        token = self.invoke("start", "review")["ticket"]
        self.assertEqual(self.status()["review"]["ticket"], token)
        self.finish("review", token, fail=True)
        self.finish("review", token, agent_id="fixture", receipt="fixture-r1")
        self.finish("review", token, fail=True, agent_id="fixture", receipt="fixture-r1")
        self.assertEqual(self.status()["summary"]["status"], "approval")
        self.invoke("start", "summary", fail=True)
        self.invoke("approve", "summary", "--reply", "仅用于合成测试的模拟确认")
        self.finish("summary")
        self.assertTrue(self.invoke("status")["complete"])
        self.put("notes.txt", "改动")
        state = self.status()
        self.assertTrue(all(s["stale"] for s in state.values()))
        self.assertEqual(state["draft"]["status"], "ready")
        self.assertEqual(state["summary"]["status"], "blocked")

    def test_interrupted_and_missing(self):
        self.create()
        self.invoke("new")
        ticket = self.invoke("start", "draft")["ticket"]
        (self.root / "changes.txt").unlink()
        self.finish("draft", ticket, fail=True)
        self.assertEqual(self.status()["draft"]["status"], "missing")
        self.invoke("fail", "draft", "--ticket", ticket, "--reason", "输入不可用")
        self.inputs()
        self.finish("draft", result="partial")
        self.assertEqual(self.status()["review"]["status"], "blocked")

    def test_parallel_branches_invalidate_selectively(self):
        self.spec["pattern"] = "fan-out-in"
        a, b, c = self.spec["steps"]
        a["inputs"] = ["changes.txt"]
        b.update(inputs=["notes.txt"], needs=[], mode="local")
        c.update(needs=["draft", "review"], inputs=[])
        self.create()
        self.invoke("new")
        self.finish("review")
        self.finish("draft")
        self.put("notes.txt", "仅一侧变化")
        self.assertEqual(self.status()["draft"]["status"], "complete")
        self.assertEqual(self.status()["review"]["status"], "ready")
        self.assertEqual(self.status()["summary"]["status"], "blocked")

    def test_limit_and_receipt_reuse(self):
        self.spec["max_calls"] = 2
        self.create()
        self.invoke("new")
        self.finish("draft")
        self.finish("review", result="partial", agent_id="fixture", receipt="unit-1")
        ticket = self.invoke("start", "review")["ticket"]
        self.finish("review", ticket, fail=True, agent_id="fixture", receipt="unit-2")
        self.finish("review", ticket, fail=True, agent_id="second", receipt="unit-1")
        self.invoke("fail", "review", "--ticket", ticket, "--reason", "无响应")
        self.assertEqual(self.status()["review"]["status"], "exhausted")
        self.invoke("start", "review", fail=True)

    def test_dependency_lock(self):
        self.spec["skills"] = ["reader"]
        self.create(fail=True)
        file = self.put(".agents/skills/reader/SKILL.md", "---\nname: reader\ndescription: 阅读\n---\n")
        self.create()
        self.cli("audit", NAME)
        file.write_text(file.read_text() + "改动")
        self.cli("audit", NAME, fail=True)
        self.invoke("new", fail=True)
        self.assertTrue(self.cli("diff", "spec.json")["dependencies_changed"])

    def upgrade(self):
        self.spec["steps"][1]["mode"] = "local"
        self.put("next.json", self.spec)
        return self.cli("evolve", "next.json", "--reason", "测试角色结构变更")

    def test_revision_restore_and_stale_run(self):
        self.create()
        self.invoke("new")
        before = json.loads(self.manifest.read_text())
        self.assertEqual(self.upgrade()["revision"], 2)
        self.assertEqual(self.upgrade()["unchanged"], True)
        self.assertFalse((self.root / ".codex/agents/release-check-review.toml").exists())
        self.invoke("status", fail=True)
        self.assertEqual(self.cli("rollback", NAME, "1")["revision"], 3)
        self.assertEqual(json.loads(self.manifest.read_text())["files"], before["files"])
        self.cli("audit", NAME)
        self.invoke("status", fail=True)

    def test_modified_history_cannot_restore(self):
        self.create()
        self.upgrade()
        self.put(".harness/release-check/history/1/manifest.json", {})
        self.cli("rollback", NAME, "1", fail=True)
        self.assertEqual(self.cli("audit", NAME)["revision"], 2)

    def test_drift_cannot_overwrite(self):
        self.create()
        self.runner.write_text("手动改动")
        self.cli("audit", NAME, fail=True)
        self.cli("evolve", "spec.json", "--reason", "测试", fail=True)
        self.assertEqual(self.runner.read_text(), "手动改动")

    def test_artifact_drift_and_damaged_state(self):
        self.create()
        self.invoke("new")
        ticket = self.invoke("start", "draft")["ticket"]
        self.finish("draft", ticket, artifacts=["out.md"], fail=True)
        self.put("out.md", "first")
        self.finish("draft", ticket, artifacts=["out.md"])
        self.assertEqual(self.status()["review"]["status"], "ready")
        self.put("out.md", "second")
        self.assertTrue(self.status()["draft"]["stale"])
        self.assertEqual(self.status()["review"]["status"], "blocked")
        state = self.root / ".harness/release-check/runs/test/state.json"
        payload = json.loads(state.read_text())
        payload["calls"] = -100
        self.put(state, payload)
        self.invoke("status", fail=True)

    def test_same_summary_after_source_change_invalidates_approval(self):
        self.spec["steps"][1].update(mode="local", inputs=[])
        self.spec["steps"][2].update(inputs=[])
        self.create()
        self.invoke("new")
        self.finish("draft")
        self.finish("review")
        self.invoke("approve", "summary", "--reply", "测试")
        self.put("changes.txt", "新输入")
        self.finish("draft")
        self.finish("review")
        self.assertEqual(self.status()["summary"]["status"], "approval")

    def test_comparison_requires_matched_conditions(self):
        def row(key, value, env="config-A"):
            return dict(id=key, result=value, conditions=env, evidence="case-log")
        left = [row("a", "fail"), row("b", "pass"), row("c", "pass"), row("e", "pass")]
        right = [row("a", "pass"), row("b", "fail"), row("c", "pass", "config-B"), row("d", "pass")]
        result = self.cli("compare", self.put("left.json", left), self.put("right.json", right))
        self.assertEqual(result["unmeasured"], ["c", "d", "e"])
        self.assertEqual(result["improved"], ["a"])
        self.assertEqual(result["regressed"], ["b"])


if __name__ == "__main__":
    unittest.main()
