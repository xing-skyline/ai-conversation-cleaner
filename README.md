# AI Conversation Cleaner

English · [简体中文](README.zh-CN.md)

A Windows and macOS utility for reviewing and deleting **local conversations** from Codex, Claude Code, Grok Build, Cursor, Google Antigravity, DeepSeek Harness, OpenCode, Pi, and Oh My Pi (omp). Search, inspect, select, preview, then delete. Deletion does not back up unless you choose a folder.

**Public preview · Windows x64 / macOS Apple Silicon and Intel · Simplified Chinese interface.** An independent community project, not affiliated with the supported applications' vendors.

> Deletion changes application data directly. Keep the target application and its CLI/background processes closed. Try the isolated demo first. Choose “备份到指定目录” until you have verified compatibility with your installed versions.

## Download and run

Download `AIConversationCleaner-Windows-x64.zip` from [Releases](https://github.com/xing-skyline/ai-conversation-cleaner/releases), extract the entire folder, and double-click **`AIConversationCleaner.exe`** (or `免EXE启动.cmd` to launch directly via the signed Python runtime if an unsigned launcher is blocked). No separate Python, Node.js, or manual CLI setup is required. Source builds produce the portable folder `dist/AI会话清理器` with `AI会话清理器.exe`.

On macOS, download `AIConversationCleaner-macOS-arm64.zip` (Apple Silicon) or `AIConversationCleaner-macOS-x86_64.zip` (Intel) from [Releases](https://github.com/xing-skyline/ai-conversation-cleaner/releases), extract it, and double-click **`AIConversationCleaner.app`** or drag it into Applications. The bundle includes Python; no separate Python or Node.js installation is required. Source builds produce `dist/AIConversationCleaner.app`.

The application opens a browser page served only on `127.0.0.1` with a per-launch access token. It is a local application, not a hosted service. Click **退出工具** (“Exit tool”) to stop the current instance, or close its last browser tab: the backend then exits after a 3-second refresh grace period. Other tabs for that instance keep it alive. Deletion, backup and other active requests finish before shutdown. A lost/crashed browser connection expires after approximately 3 minutes; a browser that never connects times out after 2 minutes. A tab frozen/discarded by the browser for that long may require relaunching the application. Headless `--no-browser` use is not timed out unless a browser page has connected.

The Windows executable is **unsigned**. macOS bundles use ad-hoc signing, without Developer ID signing or Apple notarization. Verify release SHA-256 checksums. If the OS blocks it, do not disable system security protections; review the source or build it yourself instead.

## Usage

1. Select an application tab; search titles, project paths or IDs.
2. Use **详情** (“Details”) to inspect available previews, then select individual conversations or all filtered results. Empty, archived and recognized leftover records can also be selected.
3. Choose **删除前备份** (“Backup before deletion”):

   | Option | Behavior |
   | --- | --- |
   | 不备份，直接删除 | Default. No conversation or database copy. Committed changes cannot be automatically restored after an error. |
   | 备份到指定目录 | Open the native folder picker or enter an absolute path. Backups go under `selected-folder/AIConversationCleaner/app/timestamp`. |

4. Click **删除所选任务** and review titles, IDs, backup policy and detected processes. Exit the application manually, or check **关闭对应应用后继续删除** (“Close the application before deleting”), which defaults to unchecked for every preview.
5. Confirm deletion. If selected, the cleaner closes the listed processes and waits for exit before backup/deletion. No typed confirmation is required.
6. Check the result, then reopen the original application.

Each fresh launch defaults to no backup and does not remember the previous choice. A preview binds the IDs and backup policy to a short-lived, single-use token. Changed data requires a fresh preview. Each batch supports up to 500 conversations.

Automatic close interrupts active tasks and may lose unsaved work. Windows requests window closure; macOS sends SIGTERM. Reviewed processes that remain running are forcibly ended. Only the listed application processes are eligible; the cleaner never terminates all generic Node/Bun processes or entire terminal groups. Pi and Oh My Pi can share transcripts, so both applications' writers are listed. The cleaner and its ancestors are protected: launch the cleaner independently or close the application manually in that case.

Failure to close, new/replaced processes, or data changes during shutdown stop deletion and require a fresh preview. Applications are not restarted automatically.

## Supported storage

| Application | Recognized local deletion scope |
| --- | --- |
| Codex | Local desktop catalog, thread state, recognized message/goal/queue/memory records, inbox references, automation runs, visualization suggestions, session index and owned JSONL rollouts. Attempts the installed CLI's `thread/delete`, then removes known remnants. Remote catalog entries/suggestions and automation definitions are preserved. |
| Claude Code | `.claude/projects` transcripts and owned sidecars/subdirectories, session indexes, matching history entries and recognized session auxiliaries. |
| Grok Build | `.grok/sessions` directories, prompt history, active-session entries and search/FTS indexes. |
| Cursor | Recognized composer data/drafts, owned message/checkpoint/diff/file-content keys, workspace references, independent transcripts, local full-text search records, the local cache of SSH remote-agent sessions, and 3.33 agent-host session directories (`meta.json`, `session.sqlite`, project transcripts). Native deletion markers, cloud search caches and shared content-addressed blobs are preserved. |
| Antigravity | Legacy `.pb` and 2.x per-conversation `.db` bodies (including WAL/SHM), annotation, brain and recording files; local summary database, `agyhub_summaries_proto.pb` and IDE summary index. Binary bodies are not decoded. Checked against Windows 2.19.1 storage. |
| DeepSeek Harness | `.dsh/sessions` including compressed logs, projection caches and workspace/archive membership. Displays cached titles and first-prompt summaries, not the full compressed transcript. |
| OpenCode | `opencode.db` sessions, messages/parts, todos, share metadata, input/context projections and exact-session event records; recognized legacy JSON and session diffs. Preserves projects, accounts, credentials, shared tool outputs and remote shares. Parent sessions require explicitly selecting their child sessions. |
| Pi | JSONL sessions in default/configured directories, v1–v3 headers, custom IDs, renamed and empty sessions, and message previews. Settings, credentials, skills and project files are preserved. |
| Oh My Pi | Local JSONL, fixed title slots, sibling artifact directories, exact custom-file/terminal pointers, recognized prompts/titles/recaps/FTS in `history.db` and session records in `stats.db`. Shared blobs, configuration, credentials, skills, archives, backups and remote storage are preserved. |

Codex supports coexisting `sqlite/codex.db` and `sqlite/codex-dev.db` in the same data directory. Local tasks are merged by ID, with the newest source timestamp deciding duplicate titles; ChatGPT catalog entries are deduplicated by host and thread ID. Confirmed cleanup removes selected local references from both databases using each catalog's own local-host identity. Both participate in optional backups, rollback and stale-preview checks. Other ambiguous catalog combinations and multiple state database versions still block cleanup.

This is **actual removal from recognized active local storage**, not an archive toggle. It is **not secure erasure**: old backups, generic logs, shared caches, database free pages, cloud history and OS recovery mechanisms may retain data. Project source/documents, credentials, settings, skills and plugins are not cleanup targets.

Default per-user Windows and macOS locations are supported. Codex also supports `CODEX_HOME` / `--home`; OpenCode defaults to `~/.local/share/opencode`, honors `XDG_DATA_HOME` and `OPENCODE_DB` (except in-memory databases), and uses the standard `opencode.db` unless explicitly overridden. Other applications' custom homes, WSL, SSH/remote hosts, cloud agents and unrelated editor extensions are outside scope. Codex does not have to be installed to open the other tabs.

OpenCode supports both the v1.18.31 `session` schema and upstream `session_v2` checked on 2026-11-17, including modern message parts, inbox, instruction state, blob references and jobs. Coexisting generations are merged for display and cleaned together; automation definitions and shared blobs remain. Child/fork dependencies require explicit selection. Older recognized `storage/session`, `storage/message`, `storage/part` and `storage/session_diff` JSON files are also handled. Unknown session-related database tables stop deletion instead of being silently skipped. Missing files during a scan show their path and require a new preview; missing databases produce a directory diagnostic. OpenCode database backups can include account/credential tables because the backup is a complete database copy; keep them private.

Pi scans `~/.pi/agent/sessions`, honors `PI_CODING_AGENT_DIR`, `PI_CODING_AGENT_SESSION_DIR` and the absolute `sessionDir` in user `settings.json`. Oh My Pi scans `~/.omp/agent/sessions`, honors `PI_CODING_AGENT_DIR` and `PI_CONFIG_DIR`, and follows exact JSONL references in `custom-session-files` and `terminal-sessions` without scanning neighboring project files. Shared custom transcripts can appear in both tabs; deleting one affects both applications, so both writers are checked before deletion. Discovery covers the session directory and its immediate project subdirectories. Unregistered `--session`/`--session-dir` paths, Oh My Pi named profiles, compressed archives and remote backends are outside this adapter's scope. Malformed journals, duplicate IDs and unknown related index tables stop cleanup.

Codex catalog auxiliaries were checked against desktop 26.915.4065.0. `inbox_items` and `automation_runs` have no host field and match selected thread IDs; a matching ID also present in a non-local catalog host stops deletion because ownership is ambiguous. `live_visualization_suggestions` is restricted to the local host and selected threads. Unknown related tables still block deletion and are now reported during preview.

Both `codex.db` and `codex-dev.db` support the observed six-column `active_chat_turns` table and five-column `local_heartbeat_runs` table (`scope`, `thread_id`, `turn_id`, `definition_key`, `title`). Either table can be absent or empty. The cleaner removes rows only by exact selected `thread_id`, preserves automation definitions and includes both tables in preview checks, optional backups and rollback. Neither table has a host ID, so a matching non-local catalog thread or a changed column set blocks deletion.

Cursor storage was checked against 3.23.23, the `remoteAgentHeaders` table added in 3.28.7, and the Cursor 3.33.38 `composerConvHeaders:<id>:<six-digit chunk>` message index. Both `state.vscdb` and `conversation-search.db` participate in backup, rollback and stale-preview checks. Only selected local search rows, full-text entries and reconciliation candidates are removed; cloud-cache rows with the same ID are preserved. Modern composer headers retain native deletion markers with titles cleared. A marker is hidden only when `archivedAt` is absent and neither `composerData` nor a message-index chunk remains. Deletion also removes that conversation's header chunks and transcript-height keys. `agent-transcripts/agent-<uuid>/` belongs to the UUID after the `agent-` prefix. Content-addressed `agentKv` blobs are not selected by substring. `remoteAgentHeaders` is the local cache of SSH remote-agent sessions: an empty or recognized table does not block cleanup, and selected UUID rows are deleted by primary key with no tombstone. The session on the remote host can be written back the next time that host connects. Separate post-deletion checks detect recognized key/index remnants. Unknown search schemas, columns, cache versions, or session ids block preview. Cursor 3.33's agent host also stores chats in `~/.grok/agent-host-daemon` or `~/.cursor/agent-host-daemon`: `sessions/<uuid>/meta.json` supplies the title and workspace path, and `projects/<project>/agent-transcripts/<uuid>/*.jsonl` supplies readable text. Deletion removes that session directory, its transcript, and `agentHostDaemon:` rows in `data.sqlite` whose key or child-session pointer belongs to the selected id. `cursor_agent_stores`, global `agentKv` blobs and other sessions stay. The bundled `cursor-agent-host` daemon must exit before deletion.

These internal upstream formats can change; **compatibility with every version is not guaranteed**. DeepSeek per-session projection cache versions 3–7, shared projection version 3 and workspace version 2 are recognized. Deletion removes the whole session directory, including v3/v4 compressed logs, nested files and pinned entries. Several unexpected structures stop processing, but not every upstream change can be detected. Known executable and Node/Bun paths are checked and can be closed using the opt-in confirmation option; unrecognized custom launchers/plugins still require manual exit. DSH Desktop can keep running after its window closes; detected background processes appear in the confirmation dialog.

## Backups, recovery and privacy

Nothing is copied unless you choose “备份到指定目录”. A backed-up batch then includes `result.json`, path mappings, database copies and selected files under `selected-folder/AIConversationCleaner/app/timestamp`.

Operation journals and the operation lock stay in a fixed directory. They record IDs, state and paths, not message bodies (`~` is the current user's home directory):

- Codex: `~/.codex/backups/codex-thread-cleaner` (relative to `CODEX_HOME` when overridden). The legacy directory name is retained for the existing lock.
- Other apps on Windows: `%LOCALAPPDATA%/AIConversationCleaner/backups/<app>` under the default profile layout.
- Other apps on macOS: `~/Library/Application Support/AIConversationCleaner/backups/<app>`.

On macOS, Cursor indexes use `~/Library/Application Support/Cursor/User`, and legacy Antigravity IDE indexes use `~/Library/Application Support/Antigravity/User`. Antigravity conversation bodies and hub summaries use `~/.gemini/antigravity` and `~/.gemini/antigravity-ide`. Other recognized session files use the same home-relative `.codex`, `.claude`, `.grok`, `.cursor/projects`, `.dsh` and `.local/share/opencode` layouts. `~` means the current user's home directory.

SQLite copies use its online backup API. Recoverable failures attempt rollback while the target app stays closed. Crashes or concurrent writes may require manual recovery; incomplete operations block further deletion. **Never overwrite a database with an old backup after new conversations have been created.** There is no one-click full-database restore.

No-backup failures are reported as `failed_no_backup`, never as a successful rollback. Existing backups are not removed automatically.

The cleaner includes no analytics, account login or intentional cloud-conversation API calls. The optional Codex subprocess follows its own configuration. A user-selected network backup destination receives that copy. Backups, journals, screenshots and `--inventory` output may contain private information: **do not upload them to issues or commits**. See [SECURITY.md](SECURITY.md).

## Source and development

Requires Windows or macOS, and Python 3.11+. Runtime code uses the standard library, Windows PowerShell, or macOS system utilities (`ps`, `osascript`, `open`). Both platforms share the cleanup, backup, recovery and interface code. The interface is currently Simplified Chinese.

```powershell
git clone https://github.com/xing-skyline/ai-conversation-cleaner.git
cd ai-conversation-cleaner
python run.py
python run.py --demo                    # Synthetic temporary Codex data
python run.py --app cursor --inventory  # Read-only; output can be private
python run.py --home C:\Example\CodexData
```

On macOS:

```bash
python3 run.py
python3 run.py --demo
python3 run.py --app cursor --inventory  # Read-only; output can be private
python3 run.py --home "$HOME/.codex"
```

Alternatively, double-click `源码启动.command` in Finder; it locates the project virtual environment or an installed Python 3.11+. The `.cmd` and `.command` launchers are only for source use, not packaged applications.

```powershell
python -m unittest discover -s tests -v
node --check web/app.js
python tools/check_public_files.py

# Avoid bundling packages from a personal Python environment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\build.ps1 -Python .\.venv\Scripts\python.exe
```

Windows builds produce a self-contained portable folder (`dist/AI会话清理器`) containing the official Python embeddable runtime (`runtime/`), application files (`app/`), a lightweight native launcher (`AI会话清理器.exe`) with the icon from `web/app-icon.ico`, and fallback `.cmd` launchers. Keep the entire folder intact when copying or distributing.

Build on macOS (targets the running Python architecture):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
./build-macos.sh .venv/bin/python
.venv/bin/python tools/smoke_executable.py dist/AIConversationCleaner.app/Contents/MacOS/AIConversationCleaner
.venv/bin/python tools/package_release.py
open dist/AIConversationCleaner.app
```

The build uses a directory-based PyInstaller `.app`; ZIP packaging preserves symlinks, permissions and signatures. See [PyInstaller's bundle documentation](https://pyinstaller.org/en/stable/usage.html#building-macos-app-bundles). Folder selection uses the native macOS dialog; opening backups uses Finder. When exiting Codex, also exit the ChatGPT desktop app if it hosts Codex.

Normal tests use isolated synthetic fixtures and do not delete real conversations. Optional developer probes are documented in [CONTRIBUTING.md](CONTRIBUTING.md). CI is configured for Windows x64 and macOS arm64/x86_64: public-file checks, clean builds, synthetic packaged smoke tests, checksums and dependency notices. macOS also verifies the extracted bundle signature. Rebuild steps are provided; **byte-for-byte reproducibility is not claimed**.

## License

This project is open source under the [MIT License](LICENSE). You may use, modify and redistribute it, including commercially, provided the copyright and license notices are retained. The software is provided without warranty. Third-party components retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
