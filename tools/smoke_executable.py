"""Smoke-test a test-owned executable using isolated synthetic stores only."""
import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit,parse_qs

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tests.test_codex_catalog import add_catalog_auxiliaries
from tests.test_codex_multi_catalog import copy_database
from tests.test_codex_state import STATE_AUXILIARIES, add_state_auxiliaries
from tests.test_cleaner import sql
from tests.test_cursor import CursorTests
from tests.test_opencode import OpenCodeTests, SELECTED as OPENCODE_SELECTED, KEPT as OPENCODE_KEPT
from tests.test_pi import create_pi, SELECTED as PI_SELECTED, KEPT as PI_KEPT
from cleaner.demo import IDS
from cleaner import cursor
from cleaner.providers import prune_json
from cleaner.store import connect


def main():
    parser=argparse.ArgumentParser();parser.add_argument('executable',type=Path);args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='ai-cleaner-exe-smoke-') as folder:
        root=Path(folder);url_file=root/'url.txt'
        process=subprocess.Popen([str(args.executable.resolve()),'--demo','--no-browser','--url-file',str(url_file)],
                                 creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        call=None
        try:
            deadline=time.monotonic()+40
            while not url_file.exists():
                if process.poll() is not None:raise RuntimeError('Executable stopped before opening its demo server.')
                if time.monotonic()>deadline:raise TimeoutError('Executable startup timeout.')
                time.sleep(.1)
            url=urlsplit(url_file.read_text(encoding='utf-8'));token=parse_qs(url.fragment)['token'][0]
            origin=f'{url.scheme}://{url.netloc}'
            def api(path,body=None):
                request=urllib.request.Request(origin+'/api/'+path,
                    data=json.dumps(body).encode() if body is not None else None,
                    headers={'X-Cleaner-Token':token,'Content-Type':'application/json','Origin':origin})
                with urllib.request.urlopen(request,timeout=30) as response:return json.load(response)
            call=api
            inventory=api('inventory');assert inventory['demo'] and len(inventory['rows'])==4
            # The executable created this isolated --demo home; never a real profile.
            catalog=Path(inventory['home'])/'sqlite/codex-dev.db'
            add_catalog_auxiliaries(catalog)
            stable_catalog=catalog.with_name('codex.db')
            copy_database(catalog,stable_catalog)
            dual_inventory=api('inventory')
            assert len(dual_inventory['rows'])==4 and dual_inventory['chatgpt']==1
            assert {str(catalog),str(stable_catalog)} <= set(dual_inventory['databases'].values())
            state=Path(inventory['home'])/'state_5.sqlite'
            add_state_auxiliaries(state)
            state_kept={table:sql(state,'SELECT * FROM '+table+' WHERE thread_id<>?',(IDS[0],))
                        for table in STATE_AUXILIARIES}
            remote=sql(catalog,"SELECT * FROM live_visualization_suggestions WHERE host_id<>'local' ORDER BY host_id,thread_id")
            for index,mode in enumerate(['none','custom','none']):
                selected=inventory['rows'][index]['id']
                kept={(path,table):sql(path,'SELECT * FROM '+table+' WHERE thread_id<>?',(selected,))
                      for path in (catalog,stable_catalog) for table in ('active_chat_turns','local_heartbeat_runs')}
                plan=api('preview',{'ids':[inventory['rows'][index]['id']],
                                   'backup':{'mode':mode,'directory':str(root/'chosen-backups')}})
                result=api('delete',{'plan_token':plan['plan_token']})
                assert result['remaining']==3-index and result['backup_mode']==mode
                for (path,table),rows in kept.items():
                    assert sql(path,'SELECT * FROM '+table)==rows, (path.name,table)
                if index==0:
                    assert result['rows_removed']['state.thread_read_receipts']==1
                    assert result['rows_removed']['state.guardian_review_feedback']==2
                    for table,rows in state_kept.items():
                        assert sql(state,'SELECT * FROM '+table)==rows
                if mode=='none':assert result['backup_dir'] is None and result['backups']==[]
                else:assert Path(result['backup_dir'],'result.json').is_file()
            assert len(api('inventory')['rows'])==1
            assert sql(catalog,'SELECT count(*) FROM automation_runs')==[(0,)]
            assert sql(catalog,'SELECT count(*) FROM inbox_items WHERE thread_id IS NOT NULL')==[(0,)]
            assert sql(catalog,"SELECT count(*) FROM live_visualization_suggestions WHERE host_id='local'")==[(0,)]
            assert sql(catalog,"SELECT * FROM live_visualization_suggestions WHERE host_id<>'local' ORDER BY host_id,thread_id")==remote
            assert sql(catalog,'SELECT count(*) FROM automations')==[(1,)]
            assert sql(catalog,'SELECT count(*) FROM active_chat_turns')==[(0,)]
            assert sql(catalog,'SELECT count(*) FROM local_heartbeat_runs')==[(0,)]
            for table in ('local_thread_catalog','thread_timeline_ledger','local_thread_catalog_scan_entries',
                          'inbox_items','automation_runs','live_visualization_suggestions','automations','active_chat_turns'):
                assert sql(stable_catalog,'SELECT * FROM '+table)==sql(catalog,'SELECT * FROM '+table), table
            print('Packaged coexisting codex.db/codex-dev.db cleanup and deduplication passed.')
            print('Packaged active_chat_turns and local_heartbeat_runs cleanup passed in both catalogs.')
            for table in STATE_AUXILIARIES:
                assert sql(state,'SELECT count(*) FROM '+table)==[(0,)]
            assert sql(state,'PRAGMA foreign_key_check')==[]
            print('Packaged demo smoke test passed: none/custom backup modes.')
            print('Packaged Codex catalog auxiliaries passed; remote suggestions and automation definition preserved.')
            print('Packaged Codex state auxiliaries passed; exact thread ownership and kept records verified.')
        finally:
            if call:
                try:call('quit',{})
                except (OSError,ValueError):pass
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.terminate();process.wait(timeout=10)
                raise AssertionError('Exit endpoint left the executable running.')
            assert process.returncode == 0, 'Executable did not exit cleanly.'
    check_browser_close(args.executable)
    check_cursor(args.executable)
    check_cli_adapters(args.executable)


def check_cli_adapters(executable):
    """Exercise OpenCode v2 and both new JSONL adapters in the packaged app."""
    fixture=OpenCodeTests()
    fixture.setUp()
    process=None;call=None;close_fixture=None
    try:
        fixture.add_v2()
        root=fixture.profile.resolve()
        for app in ('pi','omp'):create_pi(root,app)
        url_file=root/'url.txt'
        env=os.environ.copy()
        for key in ('OPENCODE_DB','XDG_DATA_HOME','PI_CODING_AGENT_DIR','PI_CODING_AGENT_SESSION_DIR','PI_CONFIG_DIR','PI_PROFILE','OMP_PROFILE'):
            env.pop(key,None)
        env.update(USERPROFILE=str(root),HOME=str(root),CODEX_HOME=str(root/'.codex'))
        process=subprocess.Popen([str(executable.resolve()),'--app','opencode','--no-browser','--url-file',str(url_file)],
                                 env=env,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        deadline=time.monotonic()+40
        while not url_file.exists():
            if process.poll() is not None:raise RuntimeError('Executable exited during CLI adapter startup.')
            if time.monotonic()>deadline:raise TimeoutError('CLI adapter executable startup timeout.')
            time.sleep(.1)
        url=urlsplit(url_file.read_text(encoding='utf-8'));token=parse_qs(url.fragment)['token'][0]
        origin=f'{url.scheme}://{url.netloc}'
        def api(path,body=None,app=None):
            if app:
                if body is None:path+=('?app='+app)
                else:body={**body,'app':app}
            request=urllib.request.Request(origin+'/api/'+path,
                data=json.dumps(body).encode() if body is not None else None,
                headers={'X-Cleaner-Token':token,'Content-Type':'application/json','Origin':origin})
            with urllib.request.urlopen(request,timeout=40) as response:return json.load(response)
        call=api
        assert {'opencode','pi','omp'}<={row['id'] for row in api('apps')}
        for app in ('opencode','pi','omp'):
            inventory=api('inventory',app=app)
            assert all(Path(p).is_relative_to(root) for p in inventory['home'].split('；'))
            ids=(OPENCODE_SELECTED,OPENCODE_KEPT) if app=='opencode' else (PI_SELECTED,PI_KEPT)
            assert {r['id'] for r in inventory['rows']}==set(ids)
            for index,mode in enumerate(('none','custom')):
                auto_close=app=='pi' and index==0
                if auto_close:
                    node=shutil.which('node')
                    assert node, 'Node is required for the inert packaged close probe.'
                    marker=str(root/'node_modules/@earendil-works/pi-coding-agent/dist/cli.js')
                    close_fixture=subprocess.Popen([node,'-e','setInterval(()=>{},1000)',marker],
                        creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                plan=api('preview',{'ids':[ids[index]],'backup':{'mode':mode,'directory':str(root/'backups')}},app)
                if auto_close:
                    # Abort before calling delete if any actual user app appears.
                    assert {p['pid'] for p in plan['processes']}=={close_fixture.pid}, 'Unexpected process: refusing automatic close.'
                    assert not plan['close_error'], plan['close_error']
                    try:api('delete',{'plan_token':plan['plan_token']},app)
                    except urllib.error.HTTPError as error:
                        assert '退出' in json.load(error)['error']
                    else:raise AssertionError('Unchecked delete did not block a running writer.')
                    plan=api('preview',{'ids':[ids[index]],'backup':{'mode':mode}},app)
                    assert {p['pid'] for p in plan['processes']}=={close_fixture.pid}
                    assert not plan['close_error'], plan['close_error']
                result=api('delete',{'plan_token':plan['plan_token'],'close_running':auto_close},app)
                if auto_close:
                    close_fixture.wait(timeout=10)
                    print('Packaged opt-in close passed: only the inert test-owned CLI process was ended.')
                assert result['status']=='complete' and result['remaining']==1-index
                assert result['backup_mode']==mode
            assert api('inventory',app=app)['rows']==[]
            print('Packaged '+app+' inventory and none/custom deletion passed.')
        assert sql(fixture.db,'SELECT count(*) FROM automation')==[(2,)]
        assert sql(fixture.db,'SELECT count(*) FROM account')==[(1,)]
        assert sql(root/'.omp/agent/history.db','SELECT count(*) FROM history WHERE session_id IS NOT NULL')==[(0,)]
        assert sql(root/'.omp/agent/stats.db','SELECT count(*) FROM messages')==[(0,)]
    finally:
        try:
            if process is not None:
                if call:
                    try:call('quit',{})
                    except (OSError,ValueError):pass
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.terminate();process.wait(timeout=10)
                    raise AssertionError('CLI adapter smoke test left the executable running.')
                assert process.returncode==0
        finally:
            if close_fixture is not None and close_fixture.poll() is None:
                close_fixture.terminate();close_fixture.wait(timeout=10)
            fixture.tearDown()


def check_cursor(executable):
    """Exercise the bundled adapter, including search-only rows absent in old EXEs."""
    fixture=CursorTests()
    fixture.setUp()
    process=None;call=None
    try:
        root=fixture.profile.resolve();url_file=root/'url.txt'
        # Path.home() uses USERPROFILE on Windows and HOME on macOS. Redirect
        # both, plus CODEX_HOME, so the executable cannot select real stores.
        env=os.environ.copy()
        env.update(USERPROFILE=str(root),HOME=str(root),CODEX_HOME=str(root/'.codex'))
        process=subprocess.Popen([str(executable.resolve()),'--app','cursor','--no-browser','--url-file',str(url_file)],
                                 env=env,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        deadline=time.monotonic()+40
        while not url_file.exists():
            if process.poll() is not None:raise RuntimeError('Executable exited during Cursor startup.')
            if time.monotonic()>deadline:raise TimeoutError('Cursor executable startup timeout.')
            time.sleep(.1)
        url=urlsplit(url_file.read_text(encoding='utf-8'));token=parse_qs(url.fragment)['token'][0]
        origin=f'{url.scheme}://{url.netloc}'
        def api(path,body=None):
            if body is not None:body={**body,'app':'cursor'}
            else:path+='?app=cursor'
            request=urllib.request.Request(origin+'/api/'+path,
                data=json.dumps(body).encode() if body is not None else None,
                headers={'X-Cleaner-Token':token,'Content-Type':'application/json','Origin':origin})
            with urllib.request.urlopen(request,timeout=30) as response:return json.load(response)
        call=api
        inventory=api('inventory')
        assert inventory['home']=='；'.join(str(p) for p in fixture.store.roots), 'Executable selected a different profile.'
        assert {r['id'] for r in inventory['rows']}==set(IDS[:3]), 'Packaged Cursor inventory missed modern storage.'
        other=sql(fixture.db,'SELECT * FROM composerHeaders WHERE composerId=?',(IDS[1],))
        cloud=sql(fixture.search,"SELECT * FROM conversations WHERE source='cloud-cache'")
        cloud_fts=sql(fixture.search,'SELECT rowid,* FROM conversation_fts WHERE rowid=3')
        shared=sql(fixture.db,"SELECT * FROM cursorDiskKV WHERE key IN ('agentKv:blob:shared','composer.content.shared') ORDER BY key")
        for index,mode in enumerate(['none','custom']):
            ids=[IDS[0]] if index==0 else list(IDS[1:3])
            plan=api('preview',{'ids':ids,'backup':{'mode':mode,'directory':str(root/'chosen-backups')}})
            assert Path(plan['home']).resolve()==fixture.store.home.resolve()
            result=api('delete',{'plan_token':plan['plan_token']})
            assert result['status']=='complete' and result['remaining']==(2 if index==0 else 0)
            assert result['backup_mode']==mode
            if mode=='none':assert result['backup_dir'] is None and result['backups']==[]
            else:assert Path(result['backup_dir'],'result.json').is_file()
            with contextlib.closing(connect(fixture.db)) as con:cursor.verify_deleted(con,ids,prune_json)
            with contextlib.closing(connect(fixture.search)) as con:
                cursor.verify_deleted(con,ids,prune_json,search=True,fts_rowids=[1] if index==0 else [2,4])
            assert sql(fixture.search,"SELECT * FROM conversations WHERE source='cloud-cache'")==cloud
            assert sql(fixture.search,'SELECT rowid,* FROM conversation_fts WHERE rowid=3')==cloud_fts
            assert sql(fixture.db,"SELECT * FROM cursorDiskKV WHERE key IN ('agentKv:blob:shared','composer.content.shared') ORDER BY key")==shared
            if index==0:assert sql(fixture.db,'SELECT * FROM composerHeaders WHERE composerId=?',(IDS[1],))==other
        assert api('inventory')['rows']==[]
        assert sql(fixture.db,'SELECT count(*) FROM composerHeaders WHERE isArchived=1')==[(2,)]
        print('Packaged Cursor smoke test passed: modern inventory, none/custom deletion, native markers, cloud and shared data preserved.')
    finally:
        try:
            if process is not None:
                if call:
                    try:call('quit',{})
                    except (OSError,ValueError):pass
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.terminate();process.wait(timeout=10)
                    raise AssertionError('Cursor smoke test left the executable running.')
                assert process.returncode==0, 'Cursor executable did not exit cleanly.'
        finally:
            fixture.tearDown()


def check_browser_close(executable):
    """Require the real packaged process to exit without calling /api/quit."""
    with tempfile.TemporaryDirectory(prefix='ai-cleaner-exit-smoke-') as folder:
        url_file=Path(folder)/'url.txt'
        process=subprocess.Popen([str(executable.resolve()),'--demo','--no-browser','--url-file',str(url_file)],
                                 creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        try:
            deadline=time.monotonic()+40
            while not url_file.exists():
                if process.poll() is not None:raise RuntimeError('Executable exited during startup.')
                if time.monotonic()>deadline:raise TimeoutError('Executable startup timeout.')
                time.sleep(.1)
            url=urlsplit(url_file.read_text(encoding='utf-8'))
            token=parse_qs(url.fragment)['token'][0]
            for sequence,event in enumerate(['heartbeat','close'],1):
                request=urllib.request.Request(f'{url.scheme}://{url.netloc}/api/browser',
                    data=json.dumps({'client_id':'packaged-exit-test','event':event,'sequence':sequence}).encode(),
                    headers={'X-Cleaner-Token':token,'Content-Type':'application/json'})
                with urllib.request.urlopen(request,timeout=10) as response:assert response.status==200
            process.wait(timeout=10)
            assert process.returncode==0, 'Executable did not exit cleanly after browser close.'
            print('Packaged last-browser-close exit passed (no forced termination).')
        finally:
            if process.poll() is None:
                process.terminate();process.wait(timeout=10)


if __name__=='__main__':main()
