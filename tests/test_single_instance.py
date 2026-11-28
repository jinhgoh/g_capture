import subprocess
import sys
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import Mock, patch

from g_capture.single_instance import SingleInstance, watch_activation


class SingleInstanceTests(unittest.TestCase):
    def test_second_process_signals_first_and_exit_releases_instance(self):
        name = 'GCapture.Test.' + uuid.uuid4().hex
        first = SingleInstance(name)
        try:
            self.assertTrue(first.primary)
            code = ('from g_capture.single_instance import SingleInstance; '
                    f'i = SingleInstance({name!r}); '
                    'assert not i.primary; i.activate(); i.close()')
            subprocess.run([sys.executable, '-c', code], check=True, timeout=15)
            self.assertTrue(first.requested())
            self.assertFalse(first.requested())
        finally:
            first.close()
        replacement = SingleInstance(name)
        try:
            self.assertTrue(replacement.primary)
        finally:
            replacement.close()

    def test_activation_waits_for_capture_then_restores_editor(self):
        app = SimpleNamespace(busy=True, after=Mock(), deiconify=Mock(),
                              lift=Mock(), focus_force=Mock(),
                              update_idletasks=Mock(), winfo_id=Mock(return_value=1))
        instance = Mock()
        instance.requested.return_value = True
        watch_activation(app, instance)
        poll = app.after.call_args.args[1]
        poll()
        instance.requested.assert_not_called()
        app.deiconify.assert_not_called()
        app.busy = False
        with patch('g_capture.single_instance.user.SetForegroundWindow'), \
                patch('g_capture.windows.user32.GetAncestor', return_value=1):
            poll()
        app.deiconify.assert_called_once()
        app.lift.assert_called_once()

    def test_frozen_startup_shortcut_targets_executable(self):
        from g_capture import desktop
        with patch('g_capture.desktop.sys.frozen', True, create=True), \
                patch('g_capture.desktop.startup_path', return_value=desktop.Path('startup.lnk')), \
                patch('g_capture.desktop.subprocess.run') as run:
            desktop.set_startup(True)
        script = run.call_args.args[0][-1]
        self.assertIn("$link.Arguments = '--tray'", script)
        self.assertIn(str(desktop.Path(sys.executable)), script)
        self.assertNotIn('app.py', script)
