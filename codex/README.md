# Harness Creator for Codex · 中文增强版 V1.0

用中文描述要反复做的事，Codex 会生成项目专用的技能、可选角色和用于检查进度的脚本。适用于本地 Codex 项目。需要 Python 3.11 或更高版本，核心脚本只用标准库。不会自动安装其他软件、启动计费接口或发布内容。

## 从这里开始

用 Codex 打开独立版解压后的整个文件夹，或用下方命令把三个技能一起复制到一个已有项目。打开目标项目的新会话，输入以下任意一句。直接打开独立版时，创建的文件会保存在该目录中。

> 用 $harness-creator 创建一个中文资料核对流程。读取 list.txt，忽略空行，先列出重复项和原始行号，再汇总。全部由主助手完成，请用合成材料测试。

> 用 $harness-audit 只读检查当前工作流。告诉我哪些步骤确实跑过，哪些只有配置，哪些缺少独立复核证据。

> 用 $harness-evolve 复盘上次遗漏空行的原因，先只提出改法。列出需要对照测试的输入。

### 只装到指定项目

在发行包或源码仓库根目录中执行，路径换为已有项目根目录。第一条只检查，第二条才创建文件。安装器拒绝覆盖同名目录，不会改写个人配置或 AGENTS.md。

```sh
python3 codex/install.py "/目标项目路径"
python3 codex/install.py "/目标项目路径" --apply
python3 codex/check_discovery.py "/目标项目路径"
```

最后一项是可选的本地发现测试，使用临时 Codex 配置和 CLI 的 skills/list。测试环境为 macOS，本地 CLI 需要支持 app-server。它不发送业务请求，也无法证明当前已打开的桌面会话刷新了技能。

## 工作原理

| 组件 | 职责 |
|---|---|
| harness-creator | 根据需求选择六类协作结构之一，检查可复用技能，生成约束和步骤 |
| harness-audit | 检查配置、运行记录和宿主证据，默认只读 |
| harness-evolve | 按失败案例修订，比较同条件结果，保存旧版并支持恢复 |
| 生成的项目技能 | 说明每一步做什么、需要哪些输入、如何验收和恢复 |
| 生成的 TOML 角色 | 描述需要另行委派的专业任务，继承宿主可用能力 |
| Python 脚本 | 检查依赖、文件哈希、确认、任务票据、调用次数和结果格式 |

主助手负责真实任务、派发、等待和汇总。脚本本身不调用大模型。没有子智能体工具时，独立审查保持未完成。团队结构、访谈和失败处理见 [设计指南](../.agents/skills/harness-creator/references/design.md)，完整配置可参考 [发布说明样例](../.agents/skills/harness-creator/references/example.json) 和 [单助手查重样例](examples/list-check.json)。

## 可复现的本地试用

在仓库或发行包根目录执行。下列命令只在全新临时目录中生成示例。第一步只准备流程和检查待办状态，不会自动执行文本核对。

```sh
HC="$PWD/.agents/skills/harness-creator/scripts/hc.py"
SPEC="$PWD/.agents/skills/harness-creator/references/example.json"
DEMO=$(mktemp -d)
cd "$DEMO"
printf '支持导出 CSV\n修复跨时区日期偏移\n新增离线预览\n' > changes.txt
printf '支持导出 CSV 和 PDF\n修复跨时区日期偏移\n' > notes.txt
python3 "$HC" create "$SPEC"
python3 "$HC" audit release-check
python3 "$HC" new release-check trial
python3 "$HC" status release-check trial
printf '%s\n' "$DEMO"
```

在 Codex 打开最后打印的目录，要求“使用 $release-check 续办 trial，独立核对，并在汇总前等我确认”。预期会发现离线预览遗漏，PDF 支持缺少依据。只有用户同意后才进入汇总。无需保留的练习请使用合成材料。

## 文件和恢复

- 工作流定义在 `.agents/skills/<名称>/workflow.json`。角色在 `.codex/agents/`。仅当项目没有 AGENTS.md 时才生成入口提示。后续更新只管理清单内文件。
- 运行记录在 `.harness/<名称>/runs/<运行名>/state.json`。每个运行包含步骤、报告、确认、事件和调用次数。记录保存在本地，注意个人信息和保密要求。它们默认由该目录的 Git 忽略规则排除。
- 所有步骤先 start 后 finish 或 fail。数据改变时直接查询 status，按新状态从 ready 继续。失联任务先查询原回执，再带原票据登记 fail。不能把缺失回执记成通过。输入、依赖结果和报告中 artifacts 列出的文件会被检查。未登记的外部资料变化无法自动识别。
- 受管文件出现手工修改时升级会停止，先保留副本并核对本地变化。编辑候选配置的副本，按顺序执行 diff、隔离对照测试、evolve。升级前脚本自动备份受管文件并校验。备份在 `.harness/<名称>/history/<版本>/`。rollback 恢复指定文件并形成新版本，旧运行和旧确认不转入新版本。外部依赖、用户文件和全局设置不在备份内。
- 完整性检查使用 SHA-256，可发现意外改动。能修改整个项目的人也能重写记录。登记的身份、确认、回执和评估条件需要与实际来源交叉核实。脚本不提供身份认证、权限隔离、硬性计费限制或业务正确性保证。
- 只对可信项目执行生成的脚本。检查未知仓库时从可信发行目录调用审计工具，避免运行仓库自带代码。

### 维护命令

在已有工作流项目根目录运行，HC 指向可信版本的 hc.py。下列写入命令各自按实际需求使用。不要把升级和恢复连续执行。

```sh
python3 "$HC" inventory
python3 "$HC" diff candidate.json
python3 "$HC" compare baseline.json candidate-results.json
python3 "$HC" evolve candidate.json --reason "修正重复项判定"
python3 "$HC" rollback list-check 1
```

对照结果采用 JSON 数组。每个案例提供 id、conditions、result 和 evidence。两版条件必须一致，缺测单列。示例见 [演进技能](../.agents/skills/harness-evolve/SKILL.md)。

## 测试与来源

在独立版或源码根目录运行 `python3 -B tests/test_codex.py -v`。本次验证范围见 [验证记录](verification.md)。

基于 [revfactory/harness 的 Claude Code V2.2.0](https://github.com/revfactory/harness/tree/3d02ed34bc0b8bbabd7d75c07a82e4dbbd8f5ef0)，原作者为 revfactory / robin。中文 Codex 版沿用六种团队结构、复用检查和演进思路，重新实现了技能、调度记录、角色生成、审计和测试。原项目与本版均按 [Apache License 2.0](../LICENSE) 提供。
