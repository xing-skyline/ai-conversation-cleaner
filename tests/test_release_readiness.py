import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cleaner import processes, server
from cleaner.providers import make_providers
from cleaner.store import CleanupError


class ReleaseReadinessTests(unittest.TestCase):
    def test_web_starts_without_a_codex_installation(self):
        with tempfile.TemporaryDirectory() as directory:
            providers=make_providers(Path(directory)/'.codex',Path(directory))
            selected=server.select_provider(providers,'codex',inventory=False)
            self.assertIn(selected,providers.values())
            with self.assertRaises(CleanupError):server.select_provider(providers,'codex',inventory=True)

    def test_node_cli_patterns_match_only_expected_apps(self):
        cases={
            'codex':r'node "C:\sample\node_modules\@openai\codex\bin\codex.js"',
            'claude':r'node "C:\sample\node_modules\@anthropic-ai\claude-code\cli.js"',
            'grok':r'node "C:\sample\node_modules\@xai\grok-build\cli.js"',
            'deepseek':r'node "C:\sample\.dsh\profiles\node_modules\@deepseek-ai\dsh\lib\bin.js"',
            'opencode':r'node "C:\sample\node_modules\opencode-ai\bin\opencode"',
            'pi':r'node "C:\sample\node_modules\@earendil-works\pi-coding-agent\dist\cli.js"',
            'omp':r'bun "C:\sample\node_modules\@oh-my-pi\pi-coding-agent\dist\cli.js"',
            'cursor':r'node c:\Cursor\resources\app\extensions\cursor-agent-host\dist\agent-host-daemon\dist\bin\daemon.cjs --listen pipe',
        }
        import re
        for app,command in cases.items():
            self.assertRegex(command,processes.NODE_PATTERNS[app])
            self.assertIsNone(re.search(processes.NODE_PATTERNS[app],r'node C:\sample\ordinary-server.js'))
        self.assertRegex(r'node "C:\sample\.pi\agent\bin\pi-launcher.js"',processes.NODE_PATTERNS['pi'])
        self.assertRegex('node /opt/node_modules/@mariozechner/pi-coding-agent/dist/cli.js',processes.NODE_PATTERNS['pi'])

    def test_open_app_browser_falls_back_when_default_browser_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            browser = Path(directory) / 'msedge.exe'
            browser.write_bytes(b'')
            with patch('cleaner.server.webbrowser.open', return_value=False), \
                 patch('cleaner.server.os.name', 'nt'), \
                 patch('cleaner.server.windows_browser_candidates', return_value=[browser]), \
                 patch('cleaner.server.subprocess.Popen') as popen:
                self.assertTrue(server.open_app_browser('http://127.0.0.1:12345/#token=abc'))
                popen.assert_called_once()
                self.assertEqual(popen.call_args.args[0], [str(browser), 'http://127.0.0.1:12345/#token=abc'])


if __name__=='__main__':unittest.main()
