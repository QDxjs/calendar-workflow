"""Automatic update checks stay quiet, defer while busy and require consent."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication

import desktop
import preferences
from calendar_workflow.update_service import create_update_manifest, parse_update_manifest


class UpdateNotificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(desktop.APP_STYLE)

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.root = Path(self.scratch.name)
        settings = patch("preferences.preferences_path", return_value=self.root / "settings.json")
        settings.start()
        self.addCleanup(settings.stop)
        with patch("desktop.load_output_directory", return_value=self.root / "output"):
            self.window = desktop.CalendarWindow()
        self.window.start.setText("20270115")
        self.release = parse_update_manifest(create_update_manifest("9.0.0", "a" * 64, "测试更新"), desktop.APP_VERSION)

    def tearDown(self):
        self.window.running = False
        self.window.update_busy = False
        self.window._pending_auto_release = None
        for timer in (self.window.poll_timer, self.window.update_poll_timer, self.window.auto_update_timer):
            timer.stop()
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.scratch.cleanup()

    def test_source_runs_and_disabled_auto_checks_do_not_access_network(self):
        with patch("desktop.check_for_update") as check, \
                patch.object(desktop.sys, "frozen", False, create=True):
            self.window._check_automatic_updates()
        check.assert_not_called()
        self.window.auto_update_checkbox.setChecked(False)
        with patch.object(self.window, "_check_updates") as start, \
                patch.object(desktop.sys, "frozen", True, create=True):
            self.window._check_automatic_updates()
        start.assert_not_called()
        self.assertEqual(preferences.load_update_preferences()[0], False)

    def test_background_worker_keeps_generation_controls_editable(self):
        with patch.object(desktop.sys, "frozen", True, create=True), \
                patch("desktop.threading.Thread") as worker, \
                patch("desktop.check_for_update", return_value=None) as check:
            self.window._check_automatic_updates()
            self.assertTrue(self.window.update_busy)
            self.assertTrue(self.window.update_background)
            self.assertTrue(self.window.generate_button.isEnabled())
            self.assertTrue(self.window.start.isEnabled())
            self.assertFalse(self.window.update_button.isEnabled())
            worker.call_args.kwargs["target"]()
            check.assert_called_once_with(desktop.APP_VERSION, automatic=True)
        with patch("desktop.QMessageBox.information") as information:
            self.window._poll_updates()
        information.assert_not_called()
        self.assertFalse(self.window.update_busy)

    def test_packaged_startup_schedules_delayed_check_but_smoke_acceptance_does_not(self):
        for smoke in (None, self.root / "smoke"):
            with self.subTest(smoke=smoke), \
                    patch.object(desktop.sys, "frozen", True, create=True), \
                    patch("desktop.load_output_directory", return_value=self.root / "output"), \
                    patch("desktop.QTimer.singleShot") as scheduled:
                window = desktop.CalendarWindow(smoke_output=smoke)
                try:
                    delays = [call.args[0] for call in scheduled.call_args_list]
                    self.assertEqual(10000 in delays, smoke is None)
                    self.assertEqual(window.auto_update_timer.isActive(), smoke is None)
                finally:
                    for timer in (window.poll_timer, window.update_poll_timer, window.auto_update_timer):
                        timer.stop()
                    window.close()
                    window.deleteLater()

    def test_background_discovery_during_generation_does_not_block_the_job(self):
        self.window.running = True
        with patch.object(desktop.sys, "frozen", True, create=True), \
                patch("desktop.threading.Thread") as worker:
            self.window._check_automatic_updates()
        worker.assert_called_once()
        self.assertTrue(self.window.running)
        self.assertTrue(self.window.update_background)

    def test_background_errors_never_open_warning_or_report_latest(self):
        self.window.update_busy = True
        self.window.update_background = True
        self.window.update_events.put(desktop._UpdateCheckResult(error="offline", automatic=True))
        with patch("desktop.QMessageBox.warning") as warning, \
                patch("desktop.QMessageBox.information") as information:
            self.window._poll_updates()
        warning.assert_not_called()
        information.assert_not_called()
        self.assertIn("未完成", self.window.statusBar().currentMessage())
        self.assertFalse(self.window.update_busy)

    def test_new_version_prompt_waits_for_generation_and_other_dialogs(self):
        self.window.show()
        self.app.processEvents()
        self.window.running = True
        self.window.update_events.put(desktop._UpdateCheckResult(release=self.release, automatic=True))
        with patch.object(self.window, "_show_update_prompt") as prompt:
            self.window._poll_updates()
            prompt.assert_not_called()
            self.assertIs(self.window._pending_auto_release, self.release)
            self.window.running = False
            with patch("desktop.QApplication.activeModalWidget", return_value=object()):
                self.window._poll_updates()
            prompt.assert_not_called()
            with patch.object(self.window, "isActiveWindow", return_value=False):
                self.window._poll_updates()
            prompt.assert_not_called()
            self.window._poll_updates()
            prompt.assert_called_once_with(self.release)

    def test_skipped_version_is_quiet_automatically_but_manual_check_still_offers_it(self):
        preferences.save_skipped_update_version(self.release.version)
        self.window.show()
        self.app.processEvents()
        with patch.object(self.window, "_show_update_prompt") as prompt:
            self.window.update_events.put(desktop._UpdateCheckResult(release=self.release, automatic=True))
            self.window._poll_updates()
            prompt.assert_not_called()
            self.window.update_events.put(desktop._UpdateCheckResult(release=self.release))
            self.window._poll_updates()
            prompt.assert_called_once_with(self.release)

    def test_later_snoozes_notification_and_does_not_start_download(self):
        with patch.object(desktop.QMessageBox, "exec", return_value=desktop.QMessageBox.StandardButton.No), \
                patch.object(self.window, "_start_update_download") as download:
            self.window._show_update_prompt(self.release)
        download.assert_not_called()
        self.assertFalse(preferences.update_notification_due(self.release.version))
        self.assertFalse(self.window.update_busy)

    def test_skip_button_persists_the_version(self):
        def skip_prompt(prompt):
            next(button for button in prompt.buttons() if button.text() == "跳过此版本").click()
            return 0

        with patch.object(desktop.QMessageBox, "exec", skip_prompt), \
                patch.object(self.window, "_start_update_download") as download:
            self.window._show_update_prompt(self.release)
        download.assert_not_called()
        self.assertEqual(preferences.load_update_preferences()[1], self.release.version)

    def test_download_requires_explicit_yes(self):
        with patch.object(desktop.QMessageBox, "exec", return_value=desktop.QMessageBox.StandardButton.Yes), \
                patch.object(self.window, "_start_update_download") as download:
            self.window._show_update_prompt(self.release)
        download.assert_called_once_with(self.release)

    def test_closing_during_background_check_is_allowed_but_install_checks_still_block(self):
        self.window.update_busy = True
        self.window.update_background = True
        event = QCloseEvent()
        self.window.closeEvent(event)
        self.assertTrue(event.isAccepted())
        self.window.closing = False
        self.window.update_background = False
        event = QCloseEvent()
        self.window.closeEvent(event)
        self.assertFalse(event.isAccepted())


if __name__ == "__main__":
    unittest.main()
