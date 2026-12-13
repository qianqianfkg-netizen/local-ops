import unittest
from unittest import mock

import server


class ValidateOpenOnStartTests(unittest.TestCase):
    def test_default_false_on_create(self):
        fields, err = server.validate_app_fields(
            {"name": "Demo", "command": "echo hi"}, partial=False)
        self.assertIsNone(err)
        self.assertFalse(fields["openOnStart"])

    def test_task_cannot_open_browser(self):
        fields, err = server.validate_app_fields(
            {"name": "Task", "command": "echo hi", "kind": "task",
             "openOnStart": True}, partial=False)
        self.assertIsNone(err)
        self.assertFalse(fields["openOnStart"])
        self.assertIsNone(fields["port"])

    def test_non_boolean_rejected(self):
        fields, err = server.validate_app_fields(
            {"openOnStart": "yes"}, partial=True)
        self.assertIsNone(fields)
        self.assertIn("openOnStart", err)


class OpenAppBrowserTests(unittest.TestCase):
    def test_opens_configured_host_when_listener_is_ready(self):
        cfg = mock.Mock()
        cfg.snapshot.return_value = {"apps": [{
            "id": "deadbeef", "runToken": "token", "lastPgid": 4321,
        }]}
        proc = mock.Mock(pid=4321)
        proc.poll.return_value = None
        listeners = {(4321, 5173): {"::1"}}
        with mock.patch.object(server, "scan_listeners", return_value=listeners), \
                mock.patch.object(server, "pgid_members_map",
                                  return_value={4321: [4321]}), \
                mock.patch.object(server, "open_service_url") as browser:
            server.open_app_browser_later(
                cfg, "deadbeef", proc, "token", 5173, delay=0).join(1)
        browser.assert_called_once_with("http://localhost:5173/")

    def test_does_not_open_when_token_no_longer_matches(self):
        cfg = mock.Mock()
        cfg.snapshot.return_value = {"apps": [{
            "id": "deadbeef", "runToken": "new-token", "lastPgid": 4321,
        }]}
        proc = mock.Mock(pid=4321)
        proc.poll.return_value = None
        with mock.patch.object(server, "scan_listeners",
                               return_value={(4321, 5173): {"127.0.0.1"}}), \
                mock.patch.object(server, "open_service_url") as browser:
            server.open_app_browser_later(
                cfg, "deadbeef", proc, "token", 5173, delay=0).join(1)
        browser.assert_not_called()


if __name__ == "__main__":
    unittest.main()
