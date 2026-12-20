# Changelog

## 1.5.3 — 2026-12-20

- Fix Codex deletion previews that stopped when the catalog contained `local_heartbeat_runs`, even when the table was empty. Support both desktop catalogs, including mixed versions.
- Remove heartbeat runs only for selected thread IDs. Preserve other tasks and automation definitions, check for ambiguous hosts and changed columns, and include the rows in preview validation, optional backups and rollback.
- Windows now ships as a portable folder with an embedded Python runtime. Extract the entire folder before launching the EXE. Two command files provide direct startup and diagnostics.

## 1.5.2 — 2026-12-10

- List and delete Cursor 3.33 agent-host sessions from `~/.grok/agent-host-daemon` and `~/.cursor/agent-host-daemon`. Titles, workspace paths and transcript text come from `meta.json` and `agent-transcripts/<uuid>/*.jsonl`.
- Delete the selected session directory, its project transcript, and `agentHostDaemon:` registry rows in `data.sqlite`. Leave `cursor_agent_stores`, global `agentKv` blobs and other sessions in place.
- Treat the Cursor agent-host daemon (`cursor-agent-host` / `daemon.cjs`) as a writer that must exit before deletion.

## 1.5.1 — 2026-12-10

- Recognize Cursor 3.33 message indexes stored in `composerConvHeaders:<id>:<chunk>`, plus transcript-height keys and `agent-transcripts/agent-<uuid>/` files. Nameless archived headers stay visible while that index or `composerData` still exists, and while `archivedAt` marks a user archive.
- Delete the selected conversation's header chunks and transcript-height records, and remove empty `agent-<uuid>` transcript directories. Content-addressed `agentKv` blobs stay untouched.

## 1.5.0 — 2026-11-17

- Add an unchecked-by-default “Close the application before deleting” option, with a reviewed list of process names/PIDs and a warning about interrupted tasks and unsaved work.
- On Windows and macOS, request shutdown before forcibly ending reviewed processes that remain running. Bind process creation times to the server-side preview, protect the cleaner and its ancestors, and reject new or replaced processes.
- Keep offline checks and stale-data validation after shutdown. Failed closure or data changes stop deletion; unselected generic runtimes, terminal groups and unknown child processes are not terminated.
- Verify the real close path using inert test-owned Node processes and isolated packaged Pi fixtures, alongside the existing backup/deletion regressions.

## 1.4.0 — 2026-11-17

- Add Pi and Oh My Pi tabs, JSONL previews and selected deletion, including Pi custom session directories, Oh My Pi exact custom-file/terminal pointers, artifact files and recognized history/FTS/statistics rows. Reuse optional backup/rollback and stale-preview checks; detect both applications' native and Node/Bun writers for shared files.
- Support OpenCode `session_v2` and coexisting legacy tables, modern message parts/inbox/instruction/blob-reference/job records, and fork dependencies. Preserve automation definitions and shared blobs. Report missing storage and disappearing files with actionable path diagnostics.

- Support the observed six-column Codex `active_chat_turns` catalog table. Remove only selected thread IDs in both supported catalogs, preserve unrelated rows, and include these records in stale-preview checks, optional backups and rollback. Cross-host ambiguity and changed schemas still block deletion.

- Recognize Cursor 3.28 `remoteAgentHeaders`, the local cache of SSH remote-agent sessions. An empty or recognized table no longer blocks composer cleanup. Selected UUID rows are deleted without a tombstone, and the cache version sentinel is updated only when a row is removed. Unknown columns, payload versions, or session ids still stop deletion.

- Support coexisting Codex `codex.db` and `codex-dev.db` catalogs: deduplicate inventory, clean selected local references in both catalogs, and include both in preview validation, optional backups and rollback. Preserve unknown-database ambiguity guards and verify the packaged executable with dual-catalog fixtures.

- Support Codex state tables `thread_read_receipts` and `guardian_review_feedback`, deleting only rows whose `thread_id` belongs to a selected task. Unknown related tables still block deletion.
- Add synthetic regressions for selected-row cleanup, preservation, empty/absent tables, schema rejection and backup rollback, plus packaged executable checks for both state tables.

## 1.3.2 — Cursor 3.23 and Antigravity 2.19 cleanup compatibility

- Verify Cursor 3.23.23 inventory and deletion on isolated copies of installed storage, and exercise modern Cursor storage in packaged Windows/macOS smoke tests, including search-only records, native deletion markers and cloud-cache preservation.

- Detect and delete Antigravity 2.x per-conversation SQLite databases, WAL/SHM sidecars and raw hub summary entries, alongside legacy `.pb` bodies and IDE indexes. Check cascade ownership before deleting a database and expose body-only, hub-only and orphan-sidecar remnants.
- Use consistent SQLite backups for selected conversation databases, including committed WAL content, and recreate deleted databases during rollback without replaying stale sidecars. Include body, WAL and hub changes in preview validation; check physical remnants before reporting success.
- Detect Antigravity's renamed `language_server.exe` / `language_server` by application path while leaving unrelated language servers alone. Add synthetic deletion, recovery, ownership, stale-preview and process regressions, and verify Windows 2.19.1 storage on isolated local copies.

- Include local conversation search rows, FTS entries and reconciliation candidates in Cursor cleanup, backups, rollback and stale-preview detection; preserve cloud-cache entries even when IDs match.
- Remove owned drafts, root-writer diagnostics, mailbox cursors, file content and partial inline-diff records, plus recognized pinned/selected references. Surface search-only and owned-key-only remnants for cleanup.
- Match native deletion tombstones for modern composer headers while retaining legacy support; exclude completed deletion markers from the inventory.
- Validate recognized storage schemas before deletion and check actual keys and index remnants afterward, including full-text rows that lost their metadata mapping.
- Add synthetic coverage for ownership boundaries, native markers, schema changes, interrupted cleanup and database rollback, plus an app-specific isolated-copy verification option.

## 1.3.1 — optional backup and DeepSeek Harness 2.x

- Default to no backup. The only other choice is a folder selected for that deletion; the built-in backup location is no longer offered.
- Remove a DeepSeek Harness 2.x session directory as a whole, including `session.v4.jsonl.zstd`, the leftover v3 file, nested artifacts and pinned workspace entries. Accept per-session projection cache versions 3–7.
- Explain that closing the DSH Desktop window can leave the process running, and that a running process can write the session back.

## 1.3.0 — macOS support

- Use native macOS storage and backup directories while keeping all seven adapters and backup policies.
- Detect macOS desktop/CLI processes, Electron helpers and known Node/Bun launch paths; refuse deletion when process inspection fails.
- Add native folder selection, Finder backup opening, POSIX path display, Codex CLI discovery for Finder launches, and nonblocking process locks.
- Add a double-click source launcher, a standalone `.app` build, and Apple Silicon/Intel CI packages with preserved bundle symlinks and signatures.
- Cover platform paths, process matching, folder integration and cross-process exclusion with isolated regressions.
- Ignore suffixed Codex database backup files when identifying live versioned databases; multiple actual live versions still block cleanup.
- Report Windows lock contention correctly without reading a byte already locked by another process.
- Publish checksummed Windows, Apple Silicon and Intel packages together only after all release builds pass.

## 1.2.2 — Codex catalog auxiliary records

- Adapt `inbox_items`, `automation_runs` and `live_visualization_suggestions`, checked against Codex desktop 26.915.4065.0.
- Remove only selected thread references; preserve automation definitions and host-scoped remote suggestions. Refuse ambiguous cross-host IDs in legacy tables that have no host field.
- Check schema compatibility at preview time and include auxiliary changes in stale-preview detection.
- Add synthetic regressions and packaged deletion checks for these tables, unrelated-data preservation and backup rollback.

## 1.2.1 — Exit when the browser closes

- Exit the backend after the last browser page closes, with a refresh grace period and a heartbeat fallback for lost browser connections.
- Keep other open tabs alive and finish active operations before shutting down; reject new work after an explicit exit request.
- Allow the exit endpoint to work independently of the currently selected application.
- Verify browser lifecycle transitions and packaged process exit; no changes to conversation deletion scope.

## 1.2.0 — OpenCode and Windows path compatibility

- Add OpenCode SQLite/legacy JSON session cleanup, including event records and dependent-session checks.
- Remove typed deletion confirmation; retain the preview, warning button, bound backup policy and single-use plan.
- Normalize Windows extended drive/UNC paths before containment comparisons while still resolving junctions and rejecting out-of-scope/device paths.
- Regression checks cover extended Codex rollouts, exact OpenCode ownership, account/project preservation, backup modes and rollback.

## 1.1.1 — MIT-licensed public preview

- Adopt the MIT License and update English/Chinese licensing documentation.
- Require the project license in downloadable release packages.
- No changes to conversation deletion or backup behavior.

## 1.1.0 — Public preview

- Six local application adapters; search, details, selection and deletion previews.
- Default/custom/no-backup policies bound to explicit confirmation.
- Known-process checks, path/ownership validation, stale-plan rejection and recovery journals.
- Windows executable and isolated synthetic demo.
- Sanitized examples, bilingual documentation and privacy-aware CI packaging.
- Startup without Codex installed; additional Node/Bun launch-path checks.

Experimental release: no guarantee of compatibility with every upstream version. The interface is Simplified Chinese.
