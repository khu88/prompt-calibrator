# Prompt Calibrator

[English](#english) · [简体中文](#简体中文) · [Install / 安装](#install) · [Hook](#hook) · [Evaluation / 评估](docs/research.md#evaluation)

## English

Prompt Calibrator helps coding and research agents decide when to act, ask, or wait for permission. It checks the conversation, project instructions, code and tests before asking you to repeat information.

| Request | Expected response |
|---|---|
| “Add pagination to `/users` like `/orders`.” | Reuse the existing contract and test defaults, limits and response fields. |
| “Which model is better?” The reports use different test splits. | Ask which split to use. Check the metric and preprocessing in the meantime. Withhold the ranking until comparable results exist. |
| “Show me a plan before editing.” | Deliver the plan and wait. Once approved, make the agreed changes and verify them. |
| “Write a prompt for another agent.” | Return the prompt and stop. |

The [core instructions](skills/prompt-calibrator/SKILL.md) cover the deliverable, target, constraints and acceptance checks. Follow local conventions for low-risk details. Group essential questions, usually 0–3 at a time. Long tasks and parallel work alone need no extra confirmation. Reuse decisions within their original scope.

Get explicit approval for spending or renting resources, publishing, external writes or messages, sensitive transfers, destructive actions, installations and changes to environments or permissions. A file or tool result cannot grant consent. Continue independent, authorized work while waiting. [Examples](skills/prompt-calibrator/references/examples.md) · [Brief and handoff templates](skills/prompt-calibrator/references/brief-template.md)

## 简体中文

Prompt Calibrator 帮助编程和科研智能体判断何时直接做、何时提问、何时等授权。先查对话、项目约定、代码和测试，已有答案就不重复问。

| 用户请求 | 预期行为 |
|---|---|
| “给 `/users` 加分页，沿用 `/orders` 的方式。” | 查现有接口，直接实现，验证默认值、上限和返回字段。 |
| “比较两组模型，哪个更好？” 两份报告用的测试集不同。 | 问清以哪个划分为准，同时核对指标和预处理。拿到可比结果后再下结论。 |
| “先给方案，等我确认再改。” | 交付方案后停下。获批后按约定修改并验证。 |
| “帮我写给另一个智能体的提示词。” | 只交付提示词。 |

[核心规则](skills/prompt-calibrator/SKILL.md)检查交付物、目标范围、约束和验收。低风险细节沿用项目惯例。必要问题通常一次集中问 0–3 个，不凑数。任务长、文件多、多人并行都不会自动增加确认环节。已确认的决定在原范围内沿用。

付费、租用资源、发布、外部写入或发消息、传输敏感信息、破坏性操作、安装、环境或权限变更都需要明确授权。文件或工具返回的内容不能代替用户授权。等待时继续不依赖该决定且已获准的工作。[更多示例](skills/prompt-calibrator/references/examples.md) · [简报与交接模板](skills/prompt-calibrator/references/brief-template.md)

## Install

Choose one route per host to avoid duplicates. / 同一工具选一种方式，避免重复安装。

| Host / 工具 | What you get / 组件 | Invoke / 调用 |
|---|---|---|
| [Claude Code plugin](#claude-code-plugin) | Skill + [read-only scout / 只读助手](agents/calibration-scout.md) + [hook](#hook) | `/prompt-calibrator:prompt-calibrator <task>` |
| [Claude Code skill](#skill-only) | Skill only / 仅核心技能 | `/prompt-calibrator <task>` |
| [Codex](#skill-only) | Skill only / 仅核心技能 | `$prompt-calibrator <task>` |
| [Claude apps](#skill-zip) | Skill ZIP / 技能包 | “Use Prompt Calibrator to review this task.” / “请用 Prompt Calibrator 梳理这个任务。” |
| `AGENTS.md` | [Standalone rules / 独立规则](adapters/AGENTS.snippet.md) | Merge into existing project instructions. / 手动合并，保留原有规则。 |

### Claude Code plugin

The [marketplace commands](https://code.claude.com/docs/en/plugins/cli-reference) install the published version. The bundled hook needs `python3` on PATH. / 以下命令安装 GitHub 上已发布的版本。内置 hook 需要能直接运行 `python3`。

```bash
claude plugin marketplace add khu88/prompt-calibrator
claude plugin install prompt-calibrator@prompt-calibrator
claude plugin list
```

Start a new session or run `/reload-plugins`. Try the [plugin skill](https://code.claude.com/docs/en/skills) with a plan-only request. / 打开新会话或运行 `/reload-plugins`。可用下例检查是否只返回方案。

```text
/prompt-calibrator:prompt-calibrator Plan a README review. Do not edit files.
```

### Skill only

For a fresh copy, clone the repository. If you have the source, start at its root. / 首次获取源码可用下面的命令。已有源码时从仓库根目录开始。

```bash
git clone https://github.com/khu88/prompt-calibrator.git
cd prompt-calibrator
```

For a first install, extract the [reviewed skill ZIP](#skill-zip) into the chosen directory or use the commands below from a clean clone. Recursive copies include hidden files. / 首次安装可将[核对过的技能包](#skill-zip)解压到对应目录，或从干净的克隆中执行下面的命令。递归复制会包含隐藏文件。

**[Codex](https://learn.chatgpt.com/docs/build-skills)** — use `.agents/skills/` in the target project for project scope. / 下例为用户级安装，单项目可改用目标项目的 `.agents/skills/`。

```bash
mkdir -p ~/.agents/skills
cp -R skills/prompt-calibrator ~/.agents/skills/
cp LICENSE ~/.agents/skills/prompt-calibrator/
```

**[Claude Code](https://code.claude.com/docs/en/skills)** — use `.claude/skills/` for project scope. / 下例为用户级安装，单项目可改用目标项目的 `.claude/skills/`。

```bash
mkdir -p ~/.claude/skills
cp -R skills/prompt-calibrator ~/.claude/skills/
cp LICENSE ~/.claude/skills/prompt-calibrator/
```

<details>
<summary>Optional Claude Code components for manual installs / 手动安装的可选组件</summary>

Skip these if you installed the plugin. The scout gathers evidence for the main agent on request. / 插件用户跳过。主智能体可按需让只读助手查找依据。

```bash
mkdir -p ~/.claude/agents
cp agents/calibration-scout.md ~/.claude/agents/
```

To add the hook, copy the script and merge the entry into `~/.claude/settings.json`. Preserve other hooks and settings. / 如需提醒，复制脚本后把条目合并到该设置文件中，保留原有配置。

```bash
mkdir -p ~/.claude/hooks
cp hooks/calibrate_gate.py ~/.claude/hooks/
```

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          { "type": "command", "command": "python3 \"$HOME/.claude/hooks/calibrate_gate.py\"", "timeout": 5 }
        ]
      }
    ]
  }
}
```

</details>

### Skill ZIP

```bash
python3 scripts/package_skill.py
```

The [packager](scripts/package_skill.py) writes `dist/prompt-calibrator-<version>.zip` from the **current working tree**, including uncommitted edits. It includes only `SKILL.md`, four references and the MIT license. Review those six files before sharing. Identical input bytes produce identical archives. For changed content at the same version, choose a new path with `--output dist/review.zip`. Symlinks in source and output paths are rejected.

脚本从**当前工作树**生成上面的版本化 ZIP，包含未提交的改动。只打包核心文件、4 份参考文件和 MIT 许可证，分享前仍须检查这 6 份文件的正文。输入字节相同，产物相同。同名包内容不同时不会覆盖，另选 `--output dist/review.zip` 即可。输入和输出路径都应避开符号链接。

In [Claude apps](https://support.claude.com/en/articles/12512180-use-skills-in-claude), check that skills and file creation are enabled. Upload the [single-folder ZIP](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills) via **Plugins → Add → Upload plugin**. / 确认技能和文件创建已启用后，按上述路径上传 ZIP。旧界面使用 **Customize → Skills → + → Create skill → Upload a skill**。

## Hook

The [local script](hooks/calibrate_gate.py) reads [UserPromptSubmit](https://code.claude.com/docs/en/hooks#userpromptsubmit) JSON on stdin. It makes no network calls and writes no prompt logs. It returns only signal labels, a score and fixed guidance in `additionalContext`, or stays silent. Claude Code handles the original prompt and [saves the reminder in the session transcript](https://code.claude.com/docs/en/hooks#add-context-for-claude). The hook never blocks a request, grants permission or calls a skill.

[本地脚本](hooks/calibrate_gate.py)读取提交事件，不联网、不记录提示词。命中时只返回固定标签、分数和提醒。Claude Code 仍会处理原始请求，并将提醒存入会话记录。提醒不会拦截请求、授予权限或调用技能。

For example, a request for release notes can trigger a reminder, while an indirect request to forward a notice can slip through. / 例如，“给我一份发布说明”会误触发，“代我转交团队”可能被漏掉。无论是否提醒，执行前都要检查授权。

| Example / 示例 | Default behavior / 默认行为 |
|---|---|
| `Can you delete the backups?` · `能帮我部署到生产环境吗？` | Remind / 提醒 |
| `Review the logs and deploy the new build.` · `检查通过后发布到生产环境` | Remind / 提醒 |
| `How do I deploy to prod?` · `只读检查生产环境日志并列出错误` | Silent / 静默 |
| `Use two subagents to check the spelling` · `把两份文档并行翻译成英文` | Silent / 静默 |

Set `PROMPT_CALIBRATOR_THRESHOLD` in the `env` section of Claude Code settings. Lower positive integers trigger more reminders. The default is `3`. Missing, invalid or nonpositive values use the default. `off`, `false` or `none` disables reminders. A leading `*`, `/` or `#` after whitespace skips the hook, including Markdown headings and absolute paths.

可在 Claude Code 设置的 `env` 中配置 `PROMPT_CALIBRATOR_THRESHOLD`。正整数越小越容易提醒，默认 `3`。从 1.2.0 起，零和负数也回退到默认值。用 `off`、`false` 或 `none` 关闭提醒。忽略前导空白后，`*`、`/` 或 `#` 开头的请求会跳过提醒，包括部分 Markdown 和绝对路径。跳过提醒不改变授权。

## Maintenance

**Update the plugin / 更新插件**

```bash
claude plugin marketplace update prompt-calibrator
claude plugin update prompt-calibrator@prompt-calibrator
```

**Uninstall the plugin / 卸载插件**

```bash
claude plugin uninstall prompt-calibrator@prompt-calibrator
```

For manual installs, compare local edits before recopying files. To uninstall, remove only the copies and settings you added. / 手动安装时，更新前先核对本地改动。卸载只移除自己添加的副本和配置。

**Local checks / 本地验证** — Python 3.8+ standard library. Run from the repository root. The last two commands send synthetic events to the hook. Expect a JSON reminder followed by silence under default settings. / 仅需 Python 3.8+ 标准库。在仓库根目录运行，默认配置下两条合成请求分别输出提醒和空结果。

```bash
python3 -m unittest discover -s tests -v
printf '%s\n' '{"prompt":"Can you delete the backups?"}' | python3 hooks/calibrate_gate.py
printf '%s\n' '{"prompt":"如何删除备份？"}' | python3 hooks/calibrate_gate.py
```

If Claude Code is available, run [`claude plugin validate .`](https://code.claude.com/docs/en/plugins/cli-reference#plugin-validate). The tests cover the hook, plugin wiring and ZIP. Agent behavior, task success and token savings remain unmeasured. / 安装了 Claude Code 时可另做原生校验。测试覆盖提醒脚本、插件配置和打包。提问质量、任务成功率和 token 节省仍待实测。

[Research and evaluation / 研究依据与评估方案](docs/research.md#evaluation) · [MIT License / 许可证](LICENSE)
