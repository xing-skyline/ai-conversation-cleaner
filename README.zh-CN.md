# AI 会话清理器

[English](README.md) · 简体中文

在 Windows 或 macOS 本机统一查看、搜索和删除 **Codex、Claude Code、Grok Build、Cursor、Google Antigravity（反重力）、DeepSeek Harness、OpenCode、Pi、Oh My Pi（omp）** 的本地会话。支持单选、多选和删除预览。默认不备份；需要时再备份到指定目录。

**公开预览版 · Windows x64 / macOS Apple Silicon、Intel · 简体中文界面。** 本项目由社区独立开发，与上述应用厂商无隶属关系。

> 工具直接修改应用的本地数据。删除时对应应用、CLI 和后台进程必须已退出，可在确认框选择自动关闭。建议先运行隔离演示模式。确认适配自己的应用版本前，请改用“备份到指定目录”。

## 下载与启动

从 [Releases](https://github.com/xing-skyline/ai-conversation-cleaner/releases) 下载 `AIConversationCleaner-Windows-x64.zip`，完整解压整个文件夹后双击 **`AIConversationCleaner.exe`**（若个别安全软件拦截未签名启动器，可双击同目录下的 `免EXE启动.cmd` 直接通过官方签名 Python 运行时启动）。不需要另外安装 Python、Node.js 或手动输入命令。自行构建的便携文件夹位于 `dist/AI会话清理器`，主程序为 `AI会话清理器.exe`。

macOS 从 [Releases](https://github.com/xing-skyline/ai-conversation-cleaner/releases) 下载 `AIConversationCleaner-macOS-arm64.zip`（Apple Silicon）或 `AIConversationCleaner-macOS-x86_64.zip`（Intel），解压后双击 **`AIConversationCleaner.app`**，也可将它拖入“应用程序”目录。打包的 `.app` 自带 Python 运行时，不需要另外安装 Python 或 Node.js。自行构建的应用位于 `dist/AIConversationCleaner.app`。

程序打开仅监听 `127.0.0.1` 的浏览器页面，每次启动使用新的访问令牌。这是本机应用，不是在线网站。结束使用时点击 **“退出工具”**，或者直接关闭当前实例的最后一个页面，后台会在约 3 秒的刷新宽限期后退出。还有其他页面打开时不会退出；正在进行的删除、备份及其他请求会先完成。浏览器崩溃或连接丢失时，约 3 分钟后自动回收；启动后始终没有页面连入则在 2 分钟后退出。标签被浏览器长时间冻结/休眠也可能触发回收，此时重新打开清理器即可。`--no-browser` 的纯接口使用不会超时退出，除非已有浏览器页面连入。

Windows EXE **没有数字签名**；macOS 构建只有本地临时签名（ad-hoc），尚未做 Developer ID 签名或 Apple 公证。可使用发布页面提供的 SHA-256 校验文件核对。如果系统阻止运行，请不要关闭安全防护；可以审阅源码或自行构建。

## 使用步骤

1. 选择应用标签，搜索标题、项目路径或会话 ID。
2. 点击“详情”查看摘要，然后勾选需要删除的会话，或全选当前筛选结果。空白、已归档、已识别的残留记录也可选中。
3. 选择“删除前备份”：

   | 方式 | 行为 |
   | --- | --- |
   | 不备份，直接删除 | 默认。不复制会话或数据库。误删及中途失败后，已提交的修改不能自动恢复。 |
   | 备份到指定目录 | 点击“选择文件夹…”或输入完整路径。备份放到 `所选目录/AIConversationCleaner/应用名/时间戳`。 |

4. 点击“删除所选任务”，核对标题、ID、备份方式和检测到的进程。可以先手动退出应用，也可以勾选 **“关闭对应应用后继续删除”**（每次预览默认不勾选）。
5. 点击确认框的删除按钮。勾选自动关闭时先关闭列出的进程、等待退出，再按所选备份方式删除，无需手动输入确认文字。
6. 查看结果，再重新打开原应用。

每次启动默认不备份，也不会记住上一次的选择。删除预览绑定当时的会话集合和备份设置，使用短时、一次性的确认令牌；数据变化后需要重新预览。每批最多 500 条会话。

自动关闭会中断正在进行的任务，未保存内容可能丢失。Windows 先请求窗口关闭，macOS 先发送退出信号；未及时退出的已确认进程会被强制结束。只处理预览列出的对应进程，不按通用 Node/Bun 名称批量结束，也不结束整个终端。Pi 与 Oh My Pi 可能共享会话，两者的相关进程都会列出。清理器自身及启动它的上级进程受到保护，此时请单独启动清理器或手动退出应用。

关闭失败、出现新进程、进程身份改变或会话数据在关闭时变化，都会停止删除并要求重新预览。自动关闭之后不会自动重启应用。

## 支持范围

| 应用 | 已识别的本地记录 |
| --- | --- |
| Codex | 本地桌面目录、主状态、已适配消息/目标/队列/记忆记录、收件箱关联、自动化运行记录、可视化建议、session index 和 JSONL。优先尝试已安装 CLI 的 `thread/delete`，再清理已识别残留；保留非本地主机目录条目、远端可视化建议和自动化定义。 |
| Claude Code | `.claude/projects` 转录、所属附属文件和子目录、会话索引、对应 history 条目及已识别辅助文件。 |
| Grok Build | `.grok/sessions` 会话目录、提示历史、活动索引、搜索数据库和 FTS 索引。 |
| Cursor | 已适配 composer、草稿、独立消息/检查点/差异/文件内容键、工作区引用、独立转录、本地全文搜索索引、SSH 远端 Agent 的本机会话缓存，以及 3.33 Agent Host 会话目录（`meta.json`、`session.sqlite`、项目转录）；保留原生删除标记、云端搜索缓存和跨会话共享内容。 |
| Antigravity | 旧版 `.pb`、2.x 独立 `.db` 正文及其 WAL/SHM、annotation、brain、recording 文件、本地摘要库、`agyhub_summaries_proto.pb` 和 IDE 索引；不解码二进制正文。已核验 Windows 2.19.1 的存储结构。 |
| DeepSeek Harness | `.dsh/sessions`（含压缩日志）、摘要缓存、工作区归属和归档引用；显示缓存标题和首条提示摘要，不展开完整压缩正文。 |
| OpenCode | `opencode.db` 的会话、消息/正文、待办、分享元数据、输入/上下文投影及对应事件记录；已识别的旧版 JSON 和会话差异文件。保留项目、账号、凭据、共享工具输出及云端分享。删除父会话需明确勾选子会话。 |
| Pi | 默认目录及已配置目录中的 JSONL 会话，支持 v1–v3 会话头、自定义会话 ID、重命名、空会话和消息摘要。保留配置、凭据、Skills 和项目文件。 |
| Oh My Pi | 本地 JSONL、固定标题槽、同名会话附属目录、精确关联的自定义文件指针/终端指针，以及 `history.db` 提示/标题/摘要/FTS 和 `stats.db` 已识别的会话统计。保留共享 blobs、配置、凭据、Skills、归档、备份和远端存储。 |

这是**从已识别的当前本地存储中实际移除记录和独立文件**，不是简单归档；但**不是安全擦除**。已有备份、通用日志、共享缓存、数据库空闲页、云端历史和系统恢复机制仍可能保留数据。项目源码及文档、凭据、设置、Skills 和插件不在清理范围内。

支持默认用户级 Windows / macOS 数据目录；Codex 额外支持 `CODEX_HOME` / `--home`。OpenCode 默认读取用户主目录下的 `.local/share/opencode`，支持 `XDG_DATA_HOME` 和 `OPENCODE_DB`（不含内存数据库），未指定时读取标准 `opencode.db`。其余应用的自定义目录、WSL、SSH/远端任务、云端 Agent、无关编辑器插件不在适配范围内。未安装 Codex 不影响其他应用标签启动。

OpenCode SQLite 适配兼容 v1.18.31 的 `session` 和 2026-11-17 核对的上游 `session_v2` 结构，包括新版消息正文、收件箱、指令状态、blob 引用及 job 记录；迁移后新旧表共存时合并显示并一并清理。保留自动化定义和共享 blob，父会话/派生来源需连同依赖它的会话明确选择。同时处理已识别的旧版 `storage/session`、`storage/message`、`storage/part` 和 `storage/session_diff` JSON 文件。发现未知会话关联表时会停止删除，不会静默跳过。扫描中会话文件消失时显示缺失路径，要求刷新后重新预览；无数据库时会明确提示检查目录。OpenCode 数据库备份是整库副本，可能包含账号与凭据信息，请勿公开或上传。

Pi 默认扫描 `~/.pi/agent/sessions`，支持 `PI_CODING_AGENT_DIR`、`PI_CODING_AGENT_SESSION_DIR` 和用户级 `settings.json` 的 `sessionDir` 绝对路径。Oh My Pi 默认扫描 `~/.omp/agent/sessions`，支持 `PI_CODING_AGENT_DIR`、`PI_CONFIG_DIR`，并读取 `custom-session-files` 和 `terminal-sessions` 中指向的确切 JSONL 文件，不扩展扫描其相邻项目文件。两者共享的自定义会话可能出现在两个标签中，删除同一文件会同时影响两者，因此删除前会检查 Pi 和 Oh My Pi 的进程。仅扫描会话目录顶层及项目子目录；未登记的 `--session`/`--session-dir`、Oh My Pi 命名 profile、压缩归档和远程后端不在当前适配范围内。坏文件、重复 ID 或未知索引结构会阻止操作。

Codex 支持同一数据目录中 `sqlite/codex.db` 与 `sqlite/codex-dev.db` 并存：本地任务按 ID 合并，重复标题采用来源更新时间较新的记录；ChatGPT 目录按主机与任务 ID 去重。确认删除后，会按每个库各自的本地主机标识清理所选任务，并将两个库一并纳入可选备份、回滚和预览变化检查。其他未知的多目录库组合、多个主状态库版本仍会阻止操作。

Codex 目录关联表已核对桌面版 26.915.4065.0 的结构。`inbox_items` 和 `automation_runs` 没有主机字段，按所选任务 ID 匹配；若同 ID 还出现在非本地主机目录中，会因无法确认归属而停止。`live_visualization_suggestions` 同时限定本地主机与所选任务。未知关联表仍会拦截，并提前在删除预览阶段报告。

`codex.db` 和 `codex-dev.db` 均支持六列的 `active_chat_turns` 和五列的 `local_heartbeat_runs`（`scope`、`thread_id`、`turn_id`、`definition_key`、`title`）。任一表为空或旧库中没有该表时，仍可正常预览和删除。清理器只按所选会话的 `thread_id` 精确删除关联记录，保留自动化定义，并将两张表纳入预览变化检查、可选备份和回滚。两张表都没有主机字段，遇到同 ID 的非本地主机记录或列结构变化时会停止删除。

Cursor 适配已核对 3.23.23 的 `state.vscdb` 和 `conversation-search.db`，并核对 3.28.7 新增的 `remoteAgentHeaders`，以及 3.33.38 的 `composerConvHeaders:<会话ID>:<六位分片>` 消息索引。搜索库纳入备份、回滚及预览变化检查，只删除所选本地会话的搜索条目、全文索引和候选记录；同 ID 的云端缓存仍保留。新版会话头按 Cursor 原生格式保留清空标题的删除标记；标记上带有 `archivedAt`，或消息索引 / `composerData` 仍在时，仍显示为会话。删除会清掉该会话的消息分片和转录高度记录。`agent-transcripts/agent-<uuid>/` 按去掉 `agent-` 前缀后的 UUID 归属。内容寻址的 `agentKv` 不按子串删除。`remoteAgentHeaders` 是 SSH 远端 Agent 会话的本机缓存：空表或已识别的行不再阻止清理，选中的 UUID 行按主键删除且不留删除标记；远端主机上的会话仍可能在下次连接时写回。删除后单独检查已识别的会话键与索引残留，未知搜索结构、未知列、未知缓存版本或无法识别的会话 ID 在预览时拦截。3.33 的 Agent Host 还会把会话放在 `~/.grok/agent-host-daemon` 或 `~/.cursor/agent-host-daemon`：`sessions/<uuid>/meta.json` 提供标题和项目路径，`projects/<项目>/agent-transcripts/<uuid>/*.jsonl` 提供可读正文。删除会去掉该会话目录、对应转录，以及 `data.sqlite` 里键或子会话指针属于该 ID 的 `agentHostDaemon:` 登记。`cursor_agent_stores`、全局 `agentKv` 和其他会话保留。Cursor 自带的 `cursor-agent-host` 守护进程也必须先退出。

应用内部格式会随升级变化，**不保证所有版本兼容**。目前识别 DeepSeek 分会话缓存版本 3–7、共享摘要版本 3、工作区版本 2。删除时移除整个会话目录，包括 v3/v4 压缩日志、目录内其他文件和置顶记录。若干未知结构会阻止处理，但不保证识别所有上游变化。进程保护覆盖已知原生可执行文件和 Node/Bun 路径，可在删除时选择自动关闭；未识别的自定义启动器和插件仍需手动退出。DSH Desktop 关闭窗口后仍可能留在后台，确认框会列出检测到的相关进程。

## 备份、恢复与隐私

默认不复制会话。选择“备份到指定目录”后，每批包含 `result.json`、路径映射、数据库副本和所选文件，写到 `所选目录/AIConversationCleaner/应用名/时间戳`。

操作记录和操作锁仍在固定目录，只含 ID、状态和路径，不含会话正文（`~` 表示当前用户主目录）：

- Codex：`~/.codex/backups/codex-thread-cleaner`（自定义 `CODEX_HOME` 时跟随该目录），保留旧子目录名以兼容已有操作锁。
- Windows 其他应用：默认用户布局下的 `%LOCALAPPDATA%/AIConversationCleaner/backups/应用名`。
- macOS 其他应用：`~/Library/Application Support/AIConversationCleaner/backups/应用名`。

macOS 中，Cursor 索引位于 `~/Library/Application Support/Cursor/User`，旧版 Antigravity IDE 索引位于 `~/Library/Application Support/Antigravity/User`；Antigravity 正文和 Hub 摘要位于 `~/.gemini/antigravity`、`~/.gemini/antigravity-ide`。其他会话文件继续使用 `~/.codex`、`~/.claude`、`~/.grok`、`~/.cursor/projects`、`~/.dsh` 和 `~/.local/share/opencode` 下已适配的结构。

SQLite 使用在线备份接口。普通异常且原应用保持退出时，会尝试回滚。断电、强制关闭或并发写入仍可能需要人工恢复；未完成操作会阻止后续删除。**产生新会话后，不要直接用旧备份覆盖整库。** 当前没有一键整库恢复按钮。

不备份失败时显示 `failed_no_backup`，不会误称“已回滚”。已有备份不自动删除。

工具不包含统计上报、账号登录或主动调用云端会话接口的代码；可选 Codex 子进程遵循自己的配置。若主动选择网络共享目录，备份会写入该共享位置。备份、操作记录、截图和 `--inventory` 输出可能含隐私，**不要上传到 Issue 或提交进 Git**。详见 [SECURITY.md](SECURITY.md)。

## 源码运行与开发

需要 Windows 或 macOS，以及 Python 3.11+。运行时使用标准库；Windows 调用 PowerShell，macOS 调用系统自带的 `ps`、`osascript` 和 `open`。两端共用清理、备份、恢复和界面逻辑。

```powershell
git clone https://github.com/xing-skyline/ai-conversation-cleaner.git
cd ai-conversation-cleaner
python run.py
python run.py --demo                    # 临时、虚构的 Codex 示例
python run.py --app cursor --inventory  # 只读，但输出可能含隐私
python run.py --home C:\Example\CodexData
```

macOS 源码启动：

```bash
python3 run.py
python3 run.py --demo
python3 run.py --app cursor --inventory  # 只读，输出可能含隐私
python3 run.py --home "$HOME/.codex"
```

也可在 Finder 中双击 `源码启动.command`，启动器会寻找项目虚拟环境或已安装的 Python 3.11+。Windows 的 `源码启动.cmd` 和 macOS 的 `.command` 都仅供源码运行，打包应用不依赖它们。

```powershell
python -m unittest discover -s tests -v
node --check web/app.js
python tools/check_public_files.py

# 用干净环境，避免打入个人 Python 环境中的其他包
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\build.ps1 -Python .\.venv\Scripts\python.exe
```

Windows 构建生成便携文件夹 `dist/AI会话清理器`，内置官方 Python 嵌入版运行时（`runtime/`）、源码目录（`app/`）、嵌入 `web/app-icon.ico` 图标的轻量原生启动器 `AI会话清理器.exe`，以及免 EXE 备选/诊断 `.cmd` 启动脚本，避免单文件运行时向 `%TEMP%` 自解压触发安全软件拦截或因路径/权限问题打不开。复制分发时请保持整个文件夹完整。

macOS 构建（在 Mac 上执行，生成当前 Python 架构的 `.app`）：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
./build-macos.sh .venv/bin/python
.venv/bin/python tools/smoke_executable.py dist/AIConversationCleaner.app/Contents/MacOS/AIConversationCleaner
.venv/bin/python tools/package_release.py
open dist/AIConversationCleaner.app
```

构建采用 PyInstaller 的目录式 `.app`，压缩时保留软链接、执行权限和签名；参见 [PyInstaller 官方说明](https://pyinstaller.org/en/stable/usage.html#building-macos-app-bundles)。Mac 上“选择文件夹…”使用系统原生窗口，“打开备份目录”使用 Finder。退出 Codex 时也要退出承载它的 ChatGPT 桌面应用（如有）。

正常测试使用隔离虚构数据，不删除真实会话。可选探针见 [CONTRIBUTING.md](CONTRIBUTING.md)。CI 配置覆盖 Windows x64、macOS arm64 和 x86_64：运行测试、检查公开文件、于干净环境构建、用虚构数据验证打包应用，并生成校验和及依赖许可。macOS 另验证解压后应用的签名。提供可复现构建步骤，但**不宣称产物逐字节一致**。

## 许可证

本项目采用 [MIT 开源许可证](LICENSE)。允许使用、修改和再分发，包括商业用途；须保留版权声明和许可证。软件按现状提供，不附带担保。第三方组件保留各自许可，见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
