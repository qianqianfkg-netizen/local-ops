import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import server


class ProjectLaunchTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def detect(self):
        result, error = server.detect_project(str(self.root))
        self.assertIsNone(error)
        return result['candidates']

    def test_foreground_launchers_precede_detached_desktop_scripts(self):
        scripts = self.root / 'scripts'
        scripts.mkdir()
        (self.root / '启动 Example.command').write_text('nohup echo foo &')
        for name, api, web, expected in (
                ('start-local.sh', 'BACKEND_PORT="${APP_PORT:-8420}"',
                 'FRONTEND_PORT="${APP_WEB_PORT:-3000}"', 3000),
                ('dev.sh', 'API_PORT="${API_PORT:-8100}"',
                 'WEB_PORT="${WEB_PORT:-3100}"', 3100)):
            with self.subTest(name=name):
                script = scripts / name
                script.write_text(f'{api}\n{web}\ntouch executed\n')
                item = self.detect()[0]
                self.assertEqual(item['port'], expected)
                self.assertEqual(item['kind'], 'service')
                self.assertIn('bash ./scripts/' + name, item['command'])
                self.assertEqual(server._launch_ports(dict(item, cwd=str(self.root))),
                                 {8420, 3000} if expected == 3000 else {8100, 3100})
                self.assertFalse((self.root / 'executed').exists())
                script.unlink()

    def test_web_port_override_and_backend_must_both_be_owned_before_open(self):
        (self.root / 'scripts').mkdir()
        (self.root / 'scripts/dev.sh').write_text('API_PORT="${API_PORT:-8100}"\nWEB_PORT="${WEB_PORT:-3000}"')
        app = dict(self.detect()[0], id='demo', runToken='token', lastPgid=10,
                   port=3420, cwd=str(self.root), openOnStart=True)
        app['command'] = app['command'].replace('WEB_PORT=3000', 'WEB_PORT=3420')
        cfg = mock.Mock()
        cfg.snapshot.return_value = {'apps': [app]}
        proc = mock.Mock(pid=10)
        proc.poll.return_value = None
        with mock.patch.object(server, 'pgid_members_map', return_value={10: [10, 11, 12]}), \
                mock.patch.object(server, 'scan_listeners', side_effect=[
                    {(11, 3420): {'127.0.0.1'}, (99, 8100): {'127.0.0.1'}},
                    {(11, 3420): {'127.0.0.1'}, (12, 8100): {'127.0.0.1'}}]) as scan, \
                mock.patch.object(server, 'open_service_url') as browser:
            server.open_app_browser_later(cfg, 'demo', proc, 'token', 3420).join(2)
        self.assertEqual(scan.call_count, 2)
        browser.assert_called_once_with('http://127.0.0.1:3420/')

    def test_does_not_follow_external_script_dir(self):
        with tempfile.TemporaryDirectory() as outside:
            (Path(outside) / 'dev.sh').write_text('echo external')
            (self.root / 'scripts').symlink_to(outside)
            self.assertEqual(self.detect(), [])

    def test_restart_keeps_old_service_when_another_process_owns_api_port(self):
        (self.root / 'scripts').mkdir()
        (self.root / 'scripts/dev.sh').write_text('API_PORT=8100\nWEB_PORT=3100\n')
        app = dict(self.detect()[0], id='demo', cwd=str(self.root))
        handler = mock.Mock()
        handler._get_app_or_404.return_value = (None, app)
        with mock.patch.object(server, 'app_alive_sign', return_value=True), \
                mock.patch.object(server, 'resolve_app_stop_target', return_value=({'members': [11]}, None)), \
                mock.patch.object(server, 'scan_listeners', return_value={(11, 3100): {}, (99, 8100): {}}), \
                mock.patch.object(server, 'stop_app_and_clear', return_value=(True, None)) as stop:
            server.Handler.handle_app_restart(handler, 'demo')
        stop.assert_not_called()
        self.assertEqual(handler.send_err.call_args.args[0], 409)
        self.assertIn('8100', handler.send_err.call_args.args[1])

    def test_task_with_same_script_does_not_require_ports(self):
        (self.root / 'scripts').mkdir()
        (self.root / 'scripts/dev.sh').write_text('API_PORT=8100\nWEB_PORT=3100\n')
        app = dict(self.detect()[0], id='demo', cwd=str(self.root), kind='task', port=None)
        handler = mock.Mock()
        handler._get_app_or_404.return_value = (None, app)
        with mock.patch.object(server, 'app_alive_sign', return_value=False), \
                mock.patch.object(server, 'scan_listeners', return_value={(99, 8100): {}}), \
                mock.patch.object(server, 'start_app', return_value=(True, None, mock.Mock(pid=11), 11, 'token')), \
                mock.patch.object(server, 'persist_started_app', return_value=True):
            server.Handler.handle_app_start(handler, 'demo')
        handler.send_json.assert_called_once_with({'ok': True, 'pid': 11})

    def test_desktop_only_launcher_is_a_quoted_task_not_a_managed_service(self):
        (self.root / '启动 Books & Music.command').write_text('nohup echo test &')
        (self.root / '停止 Books.command').write_text('exit')
        candidates = self.detect()
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]['kind'], 'task')
        self.assertEqual(candidates[0]['command'], "bash './启动 Books & Music.command'")

    def test_installed_next_dev_uses_local_dependencies_and_fixed_port(self):
        (self.root / 'pnpm-lock.yaml').touch()
        binary = self.root / 'node_modules/.bin/next'
        binary.parent.mkdir(parents=True)
        binary.touch()
        for script, port in [('next dev', 3000), ('next dev -H 127.0.0.1 -p 3210', 3210)]:
            (self.root / 'package.json').write_text(json.dumps({
                'scripts': {'dev': script}, 'devDependencies': {'astro': 'latest'}}))
            item = self.detect()[0]
            self.assertEqual(item['port'], port)
            self.assertIn('PNPM_CONFIG_VERIFY_DEPS_BEFORE_RUN=false pnpm run dev', item['command'])
            self.assertEqual(item['command'].count(' -p '), int(port == 3000))

    def test_macos_open_failure_falls_back_and_reports_failure(self):
        url = 'http://127.0.0.1:3000/'
        with mock.patch.object(server.sys, 'platform', 'darwin'), \
                mock.patch.object(server.subprocess, 'run', return_value=mock.Mock(returncode=1)) as run, \
                mock.patch.object(server.webbrowser, 'open', return_value=False) as fallback, \
                self.assertLogs('console', level='WARNING'):
            server.open_service_url(url)
        self.assertEqual(run.call_args.args[0], ['/usr/bin/open', url])
        fallback.assert_called_once_with(url)
