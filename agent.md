# dit-skills 项目说明

本项目是 XD Digital IT 团队的 skill 管理仓库，用于集中维护、迭代和发布可供 XD Maker、Codex、Claude Code 等 Agent 使用的通用能力。

本文件描述的是仓库维护约定，不是某个 skill 的运行时指令。

## 目录结构

每个 skill 独立存放在：

```text
skills/<skill-name>/
```

其中：

- `SKILL.md` 是 skill 的入口和核心说明。
- `references/` 存放按场景拆分的详细工作流或参考资料。
- `agents/` 存放特定 Agent 平台需要的配置。
- 脚本、模板和其他资源放在对应 skill 自己的目录内。

## 当前 Skill 概览

- `codex-token-summary`：统计本机 Codex 在指定时间范围内的 Token 消耗，按任务目的、模型和 Token 类型生成中文报告。
- `git-commiter`：分析 Git 变更，生成符合 Conventional Commits 规范的提交信息，并按需完成提交、推送和 GitHub PR 创建。
- `project-sess-summary`：把项目对话沉淀为结构化记忆文件，并通过 jcemb 向量检索帮助后续会话召回历史约束和决策。
- `xdoa-skill`：封装 XDOA CLI 的安装升级及 OA 工作流，包括认证、内部文档、审批、会议室、资产、工位、OKR、考勤和请假。

## 仓库维护约定

1. 新增 skill 时，目录名应与 `SKILL.md` 中的 skill 名称一致。
2. 修改 skill 前，先阅读目标目录的 `SKILL.md` 及本次变更直接涉及的 `references/`、脚本或配置。
3. 详细场景较多时，保持主 `SKILL.md` 简洁，通过 `references/` 拆分并明确路由。
4. 新增、删除或显著扩展 skill 能力时，同步更新根目录 `README.md` 中的列表、适用场景、能力说明和安装方式。
5. 不随意修改其他 skill；保持每次变更范围聚焦，保留用户已有的未提交修改。
6. 文档中的命令和参数应尽量以实际 CLI 帮助或可验证行为为准，不凭空推测。
7. 涉及提交、审批、请假、撤销等会改变外部状态的能力，应在对应 skill 中明确授权和确认边界。

## `xdoa-skill` 特殊维护约定

当用户提出“更新 `xdoa-skill`”“同步 XDOA 新功能”“让 skill 跟上 xdoa-cli”等要求时，不得只修改文案或只比较现有 skill 文件，必须主动核对最新版 `xdoa-cli` 是否有新增或变化的能力。

### 更新流程

1. 读取仓库中的 `skills/xdoa-skill/SKILL.md`，以及本次涉及的 `references/` 文件。
2. 检查本机 `xdoa version` 和顶级帮助信息，确认已安装版本及是否存在更新。
3. 以最新版 `xdoa-cli` 的实际行为为准检查功能：
   - 优先查看最新版 CLI 源码、发布版本或官方分发的最新版二进制。
   - 逐级查看相关命令的 `--help`，不能只看顶级命令列表。
   - 对比新增、删除或变更的命令、子命令、参数、默认值、认证方式、输出格式和外部状态副作用。
   - 不得根据命令名称猜测用法；文档中写入的参数和示例必须可由 CLI 帮助、源码或实际行为验证。
4. 根据对比结果更新 `SKILL.md` 和对应的 `references/`：
   - 主 `SKILL.md` 只保留能力总览与路由。
   - 复杂或专项功能应拆入合适的 reference；没有合适文件时新增 reference，并补齐主 skill 的路由规则。
   - 查询类操作可以直接执行；会提交、撤销或改变 OA 状态的操作必须明确授权与确认边界。
5. 只要 `xdoa-skill` 的受管内容发生变化，就必须同步更新 `SKILL.md` frontmatter：
   - 按语义化版本递增 `version`。修正文案或小范围命令变化递增 patch；新增一组向后兼容能力递增 minor；存在不兼容调整时递增 major。
   - 将 `updateTime` 更新为本次修改日期。
6. 如果能力范围、结构或安装说明发生变化，同步更新根目录 `README.md`。
7. 完成后检查：
   - `SKILL.md` 中声明的 reference 均真实存在。
   - 示例命令与最新版 CLI 帮助一致。
   - 仓库内没有误提交的临时下载文件或 `.DS_Store`。
   - 文档差异通过 `git diff --check`。

### 同步到全局 Skill

仓库版本验证完成后，必须把整个 `skills/xdoa-skill/` 同步到用户的全局 skill 目录，不能只复制入口 `SKILL.md`，以免遗漏 `references/`、`agents/` 或其他资源。

#### 各操作系统的通用目录

通用 Agent Skills 的规范副本按操作系统放在：

| 系统 | 全局目录 |
| --- | --- |
| macOS | `$HOME/.agents/skills/xdoa-skill/` |
| Linux | `$HOME/.agents/skills/xdoa-skill/` |
| Windows PowerShell | `$HOME\.agents\skills\xdoa-skill\` |
| Windows CMD | `%USERPROFILE%\.agents\skills\xdoa-skill\` |
| WSL | `/home/<user>/.agents/skills/xdoa-skill/` |

Windows 原生环境与 WSL 的 home 目录彼此独立。在哪个环境运行 Agent，就同步到哪个环境的全局目录；不要默认把 Windows 和 WSL 视为同一份安装。

表格中的 home 在 macOS/Linux 表示 `$HOME`，在 Windows 表示用户主目录（通常为 `%USERPROFILE%`）。

本项目只负责同步 `.agents/skills/xdoa-skill/` 这一份全局副本。不要额外同步或链接到 `.codex/skills`、`.claude/skills`、`.cursor/skills` 等特定 Agent 目录。

同步时遵守以下规则：

- 仓库中的 `skills/xdoa-skill/` 是受管内容的唯一来源。
- 同步前确认目标路径精确指向用户主目录下的 `.agents/skills/xdoa-skill/`，不得对 `.agents/skills/` 整体做覆盖或删除。
- 默认复制仓库中的全部受管文件，但不复制 `.DS_Store`、临时二进制或其他无关文件。
- 如果全局目标中存在仓库没有的文件，先判断是否为用户自定义内容；不要未经确认直接删除。
- 同步后使用递归 diff（忽略 `.DS_Store`）确认仓库与 `.agents/skills/xdoa-skill/` 一致，并核对全局 `SKILL.md` 的 `version`。
- 最终回复应说明核对的 CLI 版本、skill 新版本、主要更新点及 `.agents` 全局目录的同步结果；未能在当前机器验证的操作系统必须明确标注“仅记录路径，未实际同步”。

## 安装方式

推荐按需安装单个 skill：

```bash
npx skills add xindong/dit-skills --skill <skill-name>
```

需要安装全部 skill 时：

```bash
npx skills add xindong/dit-skills
```
