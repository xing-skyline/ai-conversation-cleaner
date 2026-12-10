"""Synthetic Cursor 3.23 storage; never opens an installed Cursor profile."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cleaner.demo import IDS
from cleaner.providers import LocalProvider
from cleaner.store import CleanupError
from tests.test_cleaner import sql


EXACT = ('composerData', 'composerDraft', 'composerRootWriterDiagnostic',
         'composerVirtualRowHeights', 'localAgentMailboxCursor')
SCOPED = ('bubbleId', 'checkpointId', 'inlineDiff', 'ofsContent',
          'codeBlockPartialInlineDiffFates')


def remote_value(target, **extra):
    payload = {
        'version': 1, 'sessionId': target, 'hostKey': 'host-a', 'hostLabel': 'Host A',
        'remoteAuthority': 'ssh-remote+host-a', 'title': 'Remote ' + target[:8],
        'createdAtMs': 1000, 'updatedAtMs': 3000,
        'workspace': {'paths': ['/work/app'], 'displayPath': '/work/app'},
        'lastKnownStatus': 'idle',
    }
    payload.update(extra)
    return json.dumps(payload)


class CursorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ai-cleaner-cursor-tests-')
        self.profile = Path(self.temp.name)
        self.store = LocalProvider('cursor', self.profile, process_provider=lambda: [])
        self.db = self.store.home / 'globalStorage/state.vscdb'
        self.search = self.db.with_name('conversation-search.db')
        self.db.parent.mkdir(parents=True)
        sql(self.db, '''CREATE TABLE composerHeaders (
            composerId TEXT PRIMARY KEY, workspaceId TEXT, createdAt INTEGER,
            lastUpdatedAt INTEGER, isArchived INTEGER, isSubagent INTEGER,
            recency INTEGER, checkpointAt INTEGER, subagentTypeName TEXT, value TEXT)''')
        sql(self.db, 'CREATE TABLE cursorDiskKV(key TEXT UNIQUE, value BLOB)')
        sql(self.db, 'CREATE TABLE ItemTable(key TEXT UNIQUE, value BLOB)')
        for target in IDS[:2]:
            header = {'type': 'head', 'composerId': target, 'name': 'Synthetic chat',
                      'subtitle': 'Private subtitle', 'createdAt': 1000, 'lastUpdatedAt': 2000,
                      'isArchived': False, 'isDraft': False, 'workspaceIdentifier': {'id': 'sample'}}
            sql(self.db, 'INSERT INTO composerHeaders VALUES(?,?,?,?,?,?,?,?,?,?)',
                (target, 'sample', 1000, 2000, 0, 0, 2000, None, '', json.dumps(header)))
            for prefix in EXACT:
                sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)',
                    (prefix + ':' + target, json.dumps(header)))
            for prefix in SCOPED:
                sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)',
                    (prefix + ':' + target + ':item', 'owned data'))
        for key in ('agentKv:blob:shared', 'composer.content.shared'):
            sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)', (key, 'shared ' + IDS[0]))
        for key in ('composer.composerData', 'workbench.backgroundComposer.workspacePersistentData'):
            sql(self.db, 'INSERT INTO ItemTable VALUES(?,?)', (key, json.dumps({
                'allComposers': [{'composerId': target} for target in IDS[:2]],
                'selectedComposerIds': list(IDS[:2]), 'keep': 'setting'})))
        sql(self.db, 'INSERT INTO ItemTable VALUES(?,?)',
            ('cursor/pinnedComposers', json.dumps(list(IDS[:2]))))
        sql(self.db, 'INSERT INTO ItemTable VALUES(?,?)', ('cursor/glass.selectedAgent', IDS[0]))
        sql(self.db, 'INSERT INTO ItemTable VALUES(?,?)', ('cursor/glass.lastRealAgent', IDS[1]))
        sql(self.search, '''CREATE TABLE conversations (
            fts_rowid INTEGER PRIMARY KEY, source TEXT NOT NULL, scope TEXT NOT NULL,
            id TEXT NOT NULL, title TEXT NOT NULL, branches TEXT NOT NULL,
            updated_at INTEGER NOT NULL, is_archived INTEGER NOT NULL,
            root_fingerprint TEXT, cache_fingerprint TEXT, UNIQUE(source,scope,id))''')
        sql(self.search, 'CREATE VIRTUAL TABLE conversation_fts USING fts5(title,body,branches)')
        sql(self.search, 'CREATE TABLE conversation_search_candidates(id TEXT PRIMARY KEY,updated_at INTEGER NOT NULL)')
        sql(self.search, 'CREATE TABLE conversation_search_reconciliation(id INTEGER PRIMARY KEY,cursor TEXT NOT NULL,in_progress INTEGER NOT NULL)')
        sql(self.search, 'INSERT INTO conversation_search_reconciliation VALUES(1,?,0)', ('',))
        sql(self.search, 'CREATE TABLE conversation_search_settings(id INTEGER PRIMARY KEY,effective_conversation_cap INTEGER NOT NULL)')
        for number, (target, source, scope) in enumerate([
            (IDS[0], 'local', ''), (IDS[1], 'local', ''), (IDS[0], 'cloud-cache', 'account'),
            (IDS[2], 'local', '')], 1):
            sql(self.search, 'INSERT INTO conversations VALUES(?,?,?,?,?,?,?,?,?,?)',
                (number, source, scope, target, 'Synthetic', '', 2000, 0,
                 'root' if source == 'local' else None, None))
            sql(self.search, 'INSERT INTO conversation_fts(rowid,title,body,branches) VALUES(?,?,?,?)',
                (number, 'Synthetic', 'body ' + str(number), ''))
            if source == 'local':
                sql(self.search, 'INSERT INTO conversation_search_candidates VALUES(?,?)', (target, 2000))

    def tearDown(self):
        self.temp.cleanup()

    def test_delete_covers_new_keys_and_search_preserving_other_and_cloud_rows(self):
        other_header = sql(self.db, 'SELECT * FROM composerHeaders WHERE composerId=?', (IDS[1],))
        other_kv = sql(self.db, 'SELECT * FROM cursorDiskKV WHERE key LIKE ? ORDER BY key', ('%' + IDS[1] + '%',))
        result = self.store.apply(self.store.preview([IDS[0]]))
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(sql(self.db, 'SELECT key FROM cursorDiskKV WHERE key LIKE ?', ('%' + IDS[0] + '%',)), [])
        self.assertEqual(sql(self.db, 'SELECT * FROM composerHeaders WHERE composerId=?', (IDS[1],)), other_header)
        self.assertEqual(sql(self.db, 'SELECT * FROM cursorDiskKV WHERE key LIKE ? ORDER BY key', ('%' + IDS[1] + '%',)), other_kv)
        header = sql(self.db, 'SELECT isArchived,lastUpdatedAt,recency,value FROM composerHeaders WHERE composerId=?', (IDS[0],))[0]
        value = json.loads(header[3])
        self.assertEqual(header[0], 1)
        self.assertGreater(header[1], 2000)
        self.assertEqual(header[1], header[2])
        self.assertTrue(value['isArchived'])
        self.assertFalse(value['isDraft'])
        self.assertNotIn('name', value)
        self.assertNotIn('subtitle', value)
        self.assertNotIn(IDS[0], {r['id'] for r in self.store.inventory()['rows']})
        self.assertEqual(sql(self.search, 'SELECT source,scope FROM conversations WHERE id=?', (IDS[0],)), [('cloud-cache', 'account')])
        self.assertEqual(sql(self.search, 'SELECT rowid,body FROM conversation_fts ORDER BY rowid'), [(2, 'body 2'), (3, 'body 3'), (4, 'body 4')])
        self.assertEqual(sql(self.search, 'SELECT id FROM conversation_search_candidates WHERE id=?', (IDS[0],)), [])
        self.assertEqual(sql(self.db, "SELECT value FROM cursorDiskKV WHERE key='agentKv:blob:shared'"), [('shared ' + IDS[0],)])
        self.assertEqual(json.loads(sql(self.db, "SELECT value FROM ItemTable WHERE key='cursor/pinnedComposers'")[0][0]), [IDS[1]])
        self.assertEqual(sql(self.db, "SELECT value FROM ItemTable WHERE key='cursor/glass.selectedAgent'"), [])
        self.assertEqual(sql(self.db, "SELECT value FROM ItemTable WHERE key='cursor/glass.lastRealAgent'"), [(IDS[1],)])

    def test_search_only_and_owned_key_only_remnants_are_selectable(self):
        sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)', ('ofsContent:' + IDS[3] + ':file', 'remnant'))
        self.assertEqual({r['id'] for r in self.store.inventory()['rows']}, set(IDS[:4]))
        self.store.apply(self.store.preview([IDS[2], IDS[3]]))
        self.assertEqual({r['id'] for r in self.store.inventory()['rows']}, set(IDS[:2]))
        self.assertEqual(sql(self.search, 'SELECT rowid FROM conversation_fts WHERE rowid=4'), [])

    def test_archived_unnamed_conversation_with_body_is_not_hidden(self):
        raw = json.loads(sql(self.db, 'SELECT value FROM composerHeaders WHERE composerId=?', (IDS[0],))[0][0])
        raw.pop('name'); raw.pop('subtitle'); raw['isArchived'] = True
        sql(self.db, 'UPDATE composerHeaders SET isArchived=1,value=? WHERE composerId=?', (json.dumps(raw), IDS[0]))
        self.assertIn(IDS[0], {r['id'] for r in self.store.inventory()['rows']})

    def test_search_changes_invalidate_preview(self):
        plan = self.store.preview([IDS[0]])
        sql(self.search, "UPDATE conversations SET title='changed' WHERE id=?", (IDS[1],))
        with self.assertRaisesRegex(CleanupError, '变化'):
            self.store.apply(plan)
        self.assertEqual(len(sql(self.db, 'SELECT composerId FROM composerHeaders')), 2)

    def test_unknown_search_schema_blocks_before_any_deletion(self):
        sql(self.search, 'CREATE TABLE future_conversation_parts(conversation_id TEXT,body TEXT)')
        with self.assertRaisesRegex(CleanupError, 'Cursor.*(未适配|结构)'):
            self.store.preview([IDS[0]])
        self.assertEqual(len(sql(self.db, 'SELECT composerId FROM composerHeaders')), 2)

    def test_search_cloud_scope_is_validated(self):
        sql(self.search, "UPDATE conversations SET scope='unexpected' WHERE source='local' AND id=?", (IDS[0],))
        with self.assertRaisesRegex(CleanupError, 'Cursor.*(归属|结构)'):
            self.store.preview([IDS[0]])

    def test_backups_restore_state_and_search_on_failure(self):
        state_before = sql(self.db, 'SELECT * FROM composerHeaders ORDER BY composerId')
        search_before = sql(self.search, 'SELECT * FROM conversations ORDER BY fts_rowid')
        fts_before = sql(self.search, 'SELECT rowid,* FROM conversation_fts ORDER BY rowid')
        original = self.store.mutate_db
        def fail_after_state(path, ids):
            result = original(path, ids)
            if path == self.db:
                raise OSError('injected failure after state write')
            return result
        plan = self.store.preview([IDS[0]], backup={'mode': 'custom', 'directory': str(self.profile/'backup')})
        with patch.object(self.store, 'mutate_db', side_effect=fail_after_state):
            with self.assertRaisesRegex(CleanupError, 'rolled_back'):
                self.store.apply(plan)
        self.assertEqual(sql(self.db, 'SELECT * FROM composerHeaders ORDER BY composerId'), state_before)
        self.assertEqual(sql(self.search, 'SELECT * FROM conversations ORDER BY fts_rowid'), search_before)
        self.assertEqual(sql(self.search, 'SELECT rowid,* FROM conversation_fts ORDER BY rowid'), fts_before)

    def test_fts_residue_cannot_report_success(self):
        original = self.store.mutate_db
        def reinsert_fts(path, ids):
            result = original(path, ids)
            if path == self.search:
                sql(path, 'INSERT OR REPLACE INTO conversation_fts(rowid,title,body,branches) VALUES(1,?,?,?)',
                    ('left behind', 'body', ''))
            return result
        plan = self.store.preview([IDS[0]])
        with patch.object(self.store, 'mutate_db', side_effect=reinsert_fts):
            with self.assertRaisesRegex(CleanupError, 'failed_no_backup'):
                self.store.apply(plan)

    def test_unknown_state_header_schema_blocks_preview(self):
        sql(self.db, 'ALTER TABLE composerHeaders ADD COLUMN remoteHostId TEXT')
        with self.assertRaisesRegex(CleanupError, 'Cursor.*(未适配|结构)'):
            self.store.preview([IDS[0]])

    def test_malformed_new_index_blocks_preview(self):
        sql(self.db, "UPDATE ItemTable SET value='not json' WHERE key='cursor/pinnedComposers'")
        with self.assertRaisesRegex(CleanupError, 'Cursor.*JSON'):
            self.store.preview([IDS[0]])

    def test_uuid_boundaries_and_shared_values_are_preserved(self):
        keys = ['composerDraft:' + IDS[0] + ':unrecognized',
                'ofsContent:' + IDS[0] + '-other:file',
                'unknown:' + IDS[0], 'composerData:empty-state-draft']
        for key in keys:
            sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)', (key, '{}'))
        self.store.apply(self.store.preview([IDS[0]]))
        for key in keys:
            self.assertEqual(sql(self.db, 'SELECT value FROM cursorDiskKV WHERE key=?', (key,)), [('{}',)])

    def test_native_tombstone_survives_rescan_and_remnants_can_be_cleaned_again(self):
        self.store.apply(self.store.preview([IDS[0]]))
        reopened = LocalProvider('cursor', self.profile, process_provider=lambda: [])
        self.assertNotIn(IDS[0], {r['id'] for r in reopened.inventory()['rows']})
        sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)', ('composerDraft:' + IDS[0], '{}'))
        self.assertIn(IDS[0], {r['id'] for r in reopened.inventory()['rows']})
        reopened.apply(reopened.preview([IDS[0]]))
        self.assertNotIn(IDS[0], {r['id'] for r in reopened.inventory()['rows']})

    def test_empty_remote_agent_headers_do_not_block_or_rewrite_sentinel(self):
        sql(self.db, '''CREATE TABLE remoteAgentHeaders (
            sessionId TEXT PRIMARY KEY, hostKey TEXT, updatedAtMs INTEGER, value TEXT)''')
        self.store.apply(self.store.preview([IDS[0]]))
        self.assertEqual(sql(self.db, 'SELECT count(*) FROM remoteAgentHeaders'), [(0,)])
        self.assertEqual(sql(self.db, "SELECT key FROM ItemTable WHERE key='remoteAgentHeaders.version'"), [])
        self.assertNotIn(IDS[0], {r['id'] for r in self.store.inventory()['rows']})

    def test_remote_agent_headers_are_listed_and_only_selected_rows_are_deleted(self):
        sql(self.db, '''CREATE TABLE remoteAgentHeaders (
            sessionId TEXT PRIMARY KEY, hostKey TEXT, updatedAtMs INTEGER, value TEXT)''')
        sql(self.db, 'INSERT INTO remoteAgentHeaders VALUES(?,?,?,?)',
            (IDS[0], 'host-a', 3000, remote_value(IDS[0], futureFlag=True)))
        sql(self.db, 'INSERT INTO remoteAgentHeaders VALUES(?,?,?,?)',
            (IDS[1], 'host-b', 3000, remote_value(IDS[1], title='Keep remote')))
        sql(self.db, 'INSERT INTO remoteAgentHeaders VALUES(?,?,?,?)',
            (IDS[4], 'host-a', 3000, remote_value(IDS[4], title='Remote only')))
        rows = {r['id']: r for r in self.store.inventory()['rows']}
        self.assertEqual(rows[IDS[0]]['title'], 'Synthetic chat')
        self.assertEqual(rows[IDS[4]]['title'], 'Remote only')
        self.assertEqual(rows[IDS[4]]['cwd'], 'Host A · /work/app')
        kept = sql(self.db, 'SELECT * FROM remoteAgentHeaders WHERE sessionId=?', (IDS[1],))
        self.store.apply(self.store.preview([IDS[0], IDS[4]]))
        self.assertEqual(sql(self.db, 'SELECT sessionId FROM remoteAgentHeaders'), [(IDS[1],)])
        self.assertEqual(sql(self.db, 'SELECT * FROM remoteAgentHeaders WHERE sessionId=?', (IDS[1],)), kept)
        self.assertTrue(sql(self.db, "SELECT value FROM ItemTable WHERE key='remoteAgentHeaders.version'")[0][0])
        self.assertEqual({r['id'] for r in self.store.inventory()['rows']}, {IDS[1], IDS[2]})

    def test_remote_agent_header_schema_and_payload_block_before_deletion(self):
        sql(self.db, '''CREATE TABLE remoteAgentHeaders (
            sessionId TEXT PRIMARY KEY, hostKey TEXT, updatedAtMs INTEGER, value TEXT)''')
        cases = (
            ('version', IDS[4], remote_value(IDS[4], version=2), '版本未适配'),
            ('identity', 'not-a-uuid', remote_value('not-a-uuid'), 'ID 未适配'),
            ('mismatch', IDS[4], remote_value(IDS[5]), '主键不一致'),
            ('json', IDS[4], 'not json', 'JSON'),
            ('shape', IDS[4], remote_value(IDS[4], workspace={'paths': [1]}), '结构未适配'),
        )
        for name, session_id, value, pattern in cases:
            with self.subTest(name):
                sql(self.db, 'DELETE FROM remoteAgentHeaders')
                sql(self.db, 'INSERT INTO remoteAgentHeaders VALUES(?,?,?,?)',
                    (session_id, 'host-a', 3000, value))
                with self.assertRaisesRegex(CleanupError, pattern):
                    self.store.preview([IDS[0]])
                self.assertEqual(len(sql(self.db, 'SELECT composerId FROM composerHeaders')), 2)
        sql(self.db, 'DELETE FROM remoteAgentHeaders')
        sql(self.db, 'ALTER TABLE remoteAgentHeaders ADD COLUMN futureHost TEXT')
        with self.assertRaisesRegex(CleanupError, 'remoteAgentHeaders 结构未适配'):
            self.store.preview([IDS[0]])
        self.assertEqual(len(sql(self.db, 'SELECT composerId FROM composerHeaders')), 2)

    def test_recognized_remote_headers_do_not_skip_other_session_tables(self):
        sql(self.db, '''CREATE TABLE remoteAgentHeaders (
            sessionId TEXT PRIMARY KEY, hostKey TEXT, updatedAtMs INTEGER, value TEXT)''')
        sql(self.db, 'INSERT INTO remoteAgentHeaders VALUES(?,?,?,?)',
            (IDS[4], 'host-a', 3000, remote_value(IDS[4])))
        sql(self.db, 'CREATE TABLE futureSessions(sessionId TEXT)')
        with self.assertRaisesRegex(CleanupError, '未适配的会话关联表：futureSessions'):
            self.store.preview([IDS[0]])
        self.assertEqual(len(sql(self.db, 'SELECT composerId FROM composerHeaders')), 2)
        self.assertEqual(sql(self.db, 'SELECT sessionId FROM remoteAgentHeaders'), [(IDS[4],)])

    def test_search_fts_structure_is_checked_before_mutation(self):
        sql(self.search, 'DROP TABLE conversation_fts')
        sql(self.search, 'CREATE TABLE conversation_fts(title TEXT,body TEXT,branches TEXT)')
        with self.assertRaisesRegex(CleanupError, 'Cursor.*结构'):
            self.store.preview([IDS[0]])

    def _detach_conversation(self, target):
        """Leave only the composer header, with no body, index, or search row."""
        sql(self.db, 'DELETE FROM cursorDiskKV WHERE key=? OR key GLOB ? OR key GLOB ?',
            (target, '*:' + target, '*:' + target + ':*'))
        for key in ('composer.composerData', 'workbench.backgroundComposer.workspacePersistentData'):
            raw = sql(self.db, 'SELECT value FROM ItemTable WHERE key=?', (key,))[0][0]
            info = json.loads(raw)
            info['allComposers'] = [item for item in info['allComposers'] if item.get('composerId') != target]
            info['selectedComposerIds'] = [item for item in info['selectedComposerIds'] if item != target]
            sql(self.db, 'UPDATE ItemTable SET value=? WHERE key=?', (json.dumps(info), key))
        pinned = json.loads(sql(self.db, "SELECT value FROM ItemTable WHERE key='cursor/pinnedComposers'")[0][0])
        sql(self.db, "UPDATE ItemTable SET value=? WHERE key='cursor/pinnedComposers'",
            (json.dumps([item for item in pinned if item != target]),))
        rowid = sql(self.search, "SELECT fts_rowid FROM conversations WHERE source='local' AND id=?", (target,))
        if rowid:
            sql(self.search, 'DELETE FROM conversation_fts WHERE rowid=?', (rowid[0][0],))
            sql(self.search, "DELETE FROM conversations WHERE source='local' AND id=?", (target,))
            sql(self.search, 'DELETE FROM conversation_search_candidates WHERE id=?', (target,))

    def _tombstone_header(self, target, **extra):
        raw = json.loads(sql(self.db, 'SELECT value FROM composerHeaders WHERE composerId=?', (target,))[0][0])
        raw.pop('name', None)
        raw.pop('subtitle', None)
        raw.pop('draftTarget', None)
        raw.pop('archivedAt', None)
        raw['isArchived'] = True
        raw['isDraft'] = False
        raw.update(extra)
        sql(self.db, 'UPDATE composerHeaders SET isArchived=1,value=? WHERE composerId=?', (json.dumps(raw), target))

    def test_message_index_chunks_keep_a_nameless_archive_visible_until_deleted(self):
        self._detach_conversation(IDS[0])
        self._tombstone_header(IDS[0])
        self.assertNotIn(IDS[0], {r['id'] for r in self.store.inventory()['rows']})
        bubbles = [{'bubbleId': 'bubble-user', 'type': 1}, {'bubbleId': 'bubble-assistant', 'type': 2}]
        sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)',
            ('composerConvHeaders:' + IDS[0] + ':000000', json.dumps(bubbles)))
        sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)',
            ('composerConvHeaders:' + IDS[0] + ':note', 'not a chunk'))
        sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)',
            ('composerConvHeaders:' + IDS[1] + ':000000', json.dumps(bubbles)))
        sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)',
            ('composerTranscriptHeightTail:' + IDS[0], '{}'))
        sql(self.db, 'INSERT INTO cursorDiskKV VALUES(?,?)',
            ('composerTranscriptHeightTailIde:' + IDS[0], '{}'))
        rows = {r['id']: r for r in self.store.inventory()['rows']}
        self.assertIn(IDS[0], rows)
        self.assertIn('消息索引 2 条（用户 1，助手 1）', rows[IDS[0]]['preview'])
        self.assertTrue(rows[IDS[0]]['archived'])
        kept = sql(self.db, 'SELECT value FROM cursorDiskKV WHERE key=?',
                   ('composerConvHeaders:' + IDS[1] + ':000000',))
        self.store.apply(self.store.preview([IDS[0]]))
        self.assertEqual(sql(self.db, 'SELECT key FROM cursorDiskKV WHERE key GLOB ?',
                             ('composerConvHeaders:' + IDS[0] + ':*',)), [])
        self.assertEqual(sql(self.db, 'SELECT key FROM cursorDiskKV WHERE key=?',
                             ('composerTranscriptHeightTail:' + IDS[0],)), [])
        self.assertEqual(sql(self.db, 'SELECT key FROM cursorDiskKV WHERE key=?',
                             ('composerTranscriptHeightTailIde:' + IDS[0],)), [])
        self.assertEqual(sql(self.db, 'SELECT value FROM cursorDiskKV WHERE key=?',
                             ('composerConvHeaders:' + IDS[1] + ':000000',)), kept)
        self.assertNotIn(IDS[0], {r['id'] for r in self.store.inventory()['rows']})
        self.assertEqual(sql(self.db, 'SELECT isArchived FROM composerHeaders WHERE composerId=?', (IDS[0],)), [(1,)])

    def test_archived_at_is_a_user_archive_not_a_deletion_marker(self):
        self._detach_conversation(IDS[0])
        self._tombstone_header(IDS[0], archivedAt=2000)
        rows = {r['id']: r for r in self.store.inventory()['rows']}
        self.assertIn(IDS[0], rows)
        self.assertTrue(rows[IDS[0]]['archived'])

    def test_workspace_path_is_preferred_over_the_opaque_workspace_id(self):
        raw = json.loads(sql(self.db, 'SELECT value FROM composerHeaders WHERE composerId=?', (IDS[0],))[0][0])
        raw['workspaceIdentifier'] = {'id': 'sample', 'uri': {'fsPath': r'D:\work\demo', 'path': '/work/demo'}}
        sql(self.db, 'UPDATE composerHeaders SET value=? WHERE composerId=?', (json.dumps(raw), IDS[0]))
        rows = {r['id']: r for r in self.store.inventory()['rows']}
        self.assertEqual(rows[IDS[0]]['cwd'], r'D:\work\demo')

    def test_agent_host_sessions_are_listed_and_only_owned_records_are_deleted(self):
        target, kept = IDS[5], '00000000-0000-4000-8000-000000000099'
        host = self.profile / '.grok' / 'agent-host-daemon'
        other = self.profile / '.cursor' / 'agent-host-daemon'
        folder = host / 'sessions' / target
        folder.mkdir(parents=True)
        meta = {'schemaVersion': 1, 'sessionId': target, 'origin': 'grok-build', 'createdAtMs': 1000,
                'updatedAtMs': 4000, 'title': 'Agent 会话', 'isArchived': False,
                'workspacePaths': [r'D:\work\demo'], 'latestRootBlobIdHex': 'ab'}
        (folder / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
        sql(folder / 'session.sqlite', 'CREATE TABLE ItemTable(key TEXT, value TEXT)')
        transcript = host / 'projects' / 'demo' / 'agent-transcripts' / target
        transcript.mkdir(parents=True)
        (transcript / (target + '.jsonl')).write_text(
            '\n'.join([
                json.dumps({'role': 'user', 'message': {'content': [{'type': 'text', 'text': '请删除这段测试会话'}]}}),
                json.dumps({'role': 'assistant', 'message': {'content': [{'type': 'text', 'text': '收到'}]}}),
                json.dumps({'role': 'assistant', 'message': {'content': [{'type': 'tool', 'name': 'shell', 'input': 'secret'}]}}),
            ]) + '\n', encoding='utf-8')
        (transcript / 'INDEX.md').write_text('index', encoding='utf-8')
        kept_dir = other / 'sessions' / kept
        kept_dir.mkdir(parents=True)
        (kept_dir / 'meta.json').write_text(json.dumps({**meta, 'sessionId': kept, 'title': '保留会话'}), encoding='utf-8')
        registry = host / 'data.sqlite'
        sql(registry, 'CREATE TABLE ItemTable(key TEXT, value TEXT)')
        sql(registry, 'CREATE TABLE cursorDiskKV(key TEXT, value TEXT)')
        sql(registry, 'INSERT INTO ItemTable VALUES(?,?)', ('agentHost:readerFloor', '{"layoutRevision":1}'))
        sql(registry, 'INSERT INTO ItemTable VALUES(?,?)', ('agentHostDaemon:execConfig:' + target, '{}'))
        sql(registry, 'INSERT INTO ItemTable VALUES(?,?)', ('agentHostDaemon:execConfig:' + kept, '{}'))
        sql(registry, 'INSERT INTO ItemTable VALUES(?,?)',
            ('agentHostDaemon:subagentChild:' + kept + ':call-1', target))
        sql(registry, 'INSERT INTO cursorDiskKV VALUES(?,?)', ('agentHostDaemon:requestedModel:' + target, 'model'))
        sql(registry, 'INSERT INTO cursorDiskKV VALUES(?,?)', ('agentKv:blob:shared', 'shared ' + target))
        (host / 'daemon.log').write_text('log ' + target, encoding='utf-8')
        store = host / 'cursor_agent_stores' / 'note.txt'
        store.parent.mkdir()
        store.write_text(target, encoding='utf-8')
        rows = {r['id']: r for r in self.store.inventory()['rows']}
        self.assertEqual(rows[target]['title'], 'Agent 会话')
        self.assertEqual(rows[target]['cwd'], r'D:\work\demo')
        self.assertEqual(rows[target]['preview'], '请删除这段测试会话')
        self.assertFalse(rows[target]['archived'])
        self.assertGreaterEqual(rows[target]['files'], 3)
        self.assertEqual(rows[kept]['title'], '保留会话')
        detail = self.store.detail(target)
        self.assertEqual([m['text'] for m in detail['messages']], ['请删除这段测试会话', '收到'])
        self.store.apply(self.store.preview([target]))
        self.assertFalse(folder.exists())
        self.assertFalse(transcript.exists())
        self.assertTrue(kept_dir.is_dir())
        self.assertEqual(sql(registry, 'SELECT key FROM ItemTable ORDER BY key'),
                         [('agentHost:readerFloor',), ('agentHostDaemon:execConfig:' + kept,)])
        self.assertEqual(sql(registry, 'SELECT key FROM cursorDiskKV ORDER BY key'), [('agentKv:blob:shared',)])
        self.assertEqual((host / 'daemon.log').read_text(encoding='utf-8'), 'log ' + target)
        self.assertEqual(store.read_text(encoding='utf-8'), target)
        self.assertEqual(sql(self.db, "SELECT value FROM cursorDiskKV WHERE key='agentKv:blob:shared'"),
                         [('shared ' + IDS[0],)])
        self.assertNotIn(target, {r['id'] for r in self.store.inventory()['rows']})
        self.assertIn(kept, {r['id'] for r in self.store.inventory()['rows']})

    def test_agent_host_meta_must_match_its_directory(self):
        folder = self.profile / '.cursor' / 'agent-host-daemon' / 'sessions' / IDS[5]
        folder.mkdir(parents=True)
        (folder / 'meta.json').write_text(json.dumps({
            'sessionId': IDS[4], 'title': '错位', 'updatedAtMs': 1, 'isArchived': False, 'workspacePaths': []}),
            encoding='utf-8')
        (folder / 'session.sqlite').write_bytes(b'')
        with self.assertRaisesRegex(CleanupError, '目录不一致'):
            self.store.inventory()

    def test_agent_prefixed_transcript_names_belong_to_the_conversation(self):
        folder = self.profile / '.cursor/projects/demo/agent-transcripts' / ('agent-' + IDS[4])
        folder.mkdir(parents=True)
        (folder / ('agent-' + IDS[4] + '.jsonl')).write_text('{}\n', encoding='utf-8')
        rows = {r['id']: r for r in self.store.inventory()['rows']}
        self.assertEqual(rows[IDS[4]]['files'], 1)
        self.store.apply(self.store.preview([IDS[4]]))
        self.assertFalse(folder.exists())
        self.assertNotIn(IDS[4], {r['id'] for r in self.store.inventory()['rows']})


if __name__ == '__main__':
    unittest.main()
