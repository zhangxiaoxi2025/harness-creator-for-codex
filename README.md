# Harness Creator for Codex

Turn a task you repeat in Codex into a reusable workflow. Describe the steps, decide where you want to review the work, and save the result as a skill in your project.

**[Download v1.0.0 ZIP](https://github.com/zhangxiaoxi2025/harness-creator-for-codex/releases/download/v1.0.0/Harness-Creator-for-Codex-v1.0.0.zip)** · [Release notes and checksum](https://github.com/zhangxiaoxi2025/harness-creator-for-codex/releases/tag/v1.0.0) · [Chinese guide](codex/README.md)

For example, you can build a release checklist that compares draft notes with a changelog, flags unsupported claims, and waits for your approval before preparing the final text.

| Skill | What it does |
| --- | --- |
| `$harness-creator` | Creates a project skill with inputs, steps, checks, and optional reviewer roles. |
| `$harness-audit` | Reads the workflow and its run records to show what ran and what still needs evidence. |
| `$harness-evolve` | Revises a workflow from a failure case, compares results, and supports rollback. |

## Try it without installing

You need Codex and **Python 3.11 or later**. The Python tools use only the standard library. The bundled skill instructions and command-line messages are in Chinese. You can ask Codex to respond in English.

1. Download and extract the ZIP. Keep the hidden `.agents` directory.
2. Open the extracted folder as a project in Codex and start a new chat.
3. Paste the prompt below. The example creates files inside the extracted folder.

> Use $harness-creator to build a reusable list checker. Read list.txt, skip blank lines, and report duplicate entries with their original line numbers. Use one assistant and test with synthetic data. Explain the results in English.

## Install in an existing project

Open a terminal in the extracted folder. Replace the example path with an existing project directory. Preview the three destinations first.

```sh
python3 codex/install.py "/path/to/your/project"
```

If the paths look right, install the skills.

```sh
python3 codex/install.py "/path/to/your/project" --apply
```

The installer copies the three skills into the project's `.agents/skills/` directory. It refuses to overwrite existing skills with the same names and leaves your global Codex settings alone. Start a new Codex chat in the target project and type `$harness-creator` to check that the skill appears.

## Verify the installation

On macOS with a Codex CLI that supports `app-server`, you can also check skill discovery from the extracted folder.

```sh
python3 codex/check_discovery.py "/path/to/your/project"
```

To run the offline tests, use `python3 -B tests/test_codex.py -v`. The tests use temporary projects and synthetic data. Codex handles agent delegation. Independent review requires a host that supports it and evidence that the reviewer actually ran.

Explore the [list checker](codex/examples/list-check.json), the [release checklist](.agents/skills/harness-creator/references/example.json), or the [verification notes in Chinese](codex/verification.md).

## Origin and license

Adapted by [zhangxiaoxi2025](https://github.com/zhangxiaoxi2025) from [revfactory/harness v2.2.0](https://github.com/revfactory/harness/tree/3d02ed34bc0b8bbabd7d75c07a82e4dbbd8f5ef0). This standalone edition implements the workflow skills, run tracking, installation tools, and tests for Codex. It excludes the original Claude Code plugin.

Licensed under the [Apache License 2.0](LICENSE).
