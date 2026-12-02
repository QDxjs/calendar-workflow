"""User-visible regressions for cramped forms, dialogs and preview navigation."""

from datetime import date
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QIODevice, QPoint, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from calendar_workflow.calendar_models import CalendarPage, GenerationCancelled
from desktop import APP_STYLE, CalendarWindow
from generate import LAYOUT_LABELS
from calendar_workflow.history_dialog import HistoryDialog
from calendar_workflow.preview_dialogs import BatchPreviewDialog, FirstPageDialog, LayoutChooserDialog
from calendar_workflow.quote_picker_dialog import QuotePickerDialog


def png_bytes():
    image = QImage(1122, 1402, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


class UserLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(APP_STYLE)

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        settings = patch("preferences.preferences_path", return_value=Path(self.scratch.name) / "settings.json")
        settings.start()
        self.addCleanup(settings.stop)
        with patch("desktop.load_output_directory", return_value=Path(self.scratch.name) / "output"):
            self.window = CalendarWindow()
        self.window.show()
        self.addCleanup(self.close_window)

    def close_window(self):
        self.window.running = False
        self.window.poll_timer.stop()
        self.window.update_poll_timer.stop()
        self.window.auto_update_timer.stop()
        self.window.close()
        self.window.deleteLater()
        self.settle()

    def settle(self):
        for _ in range(5):
            self.app.processEvents()

    def assert_inside(self, widget, container):
        self.assertTrue(widget.isVisible())
        rectangle = widget.rect().translated(widget.mapTo(container, QPoint()))
        self.assertTrue(container.rect().contains(rectangle), (widget.objectName(), rectangle, container.rect()))

    def test_wide_window_exposes_content_and_save_settings_without_scrolling(self):
        self.window.resize(1180, 900)
        self.settle()
        for widget in (self.window.content_panel.selector, self.window.content_panel.pick_button,
                       self.window.output_path, self.window.auto_update_checkbox):
            self.assert_inside(widget, self.window.scroll_area.viewport())
        self.assertEqual(self.window.scroll_area.verticalScrollBar().maximum(), 0)

    def test_compact_footer_has_no_idle_progress_track_or_overlapping_actions(self):
        self.window.resize(720, 600)
        self.settle()
        self.assertFalse(self.window.progress.isVisible())
        self.assertLessEqual(self.window.actions_card.height(), 110)
        buttons = self.window.actions_card.findChildren(QPushButton)
        rectangles = []
        for button in buttons:
            self.assert_inside(button, self.window.actions_card)
            rectangles.append(button.rect().translated(button.mapTo(self.window.actions_card, QPoint())))
        for index, rectangle in enumerate(rectangles):
            for other in rectangles[index + 1:]:
                self.assertFalse(rectangle.intersects(other))
        with patch("desktop.threading.Thread"):
            self.window._start_sample()
        self.assertTrue(self.window.progress.isVisible())
        self.window.events.put(GenerationCancelled())
        self.window._poll()
        self.assertFalse(self.window.progress.isVisible())

    def test_date_range_fields_leave_room_for_complete_dates(self):
        self.window.resize(1040, 700)
        self.window.period.setCurrentText("日期范围")
        self.settle()
        for field in (self.window.start, self.window.end):
            self.assertGreaterEqual(field.width() - 24, field.fontMetrics().horizontalAdvance(field.text()))
            self.assertLessEqual(field.width(), self.window.settings_card.width())

    def test_tab_navigation_follows_settings_then_content_then_actions(self):
        self.window.resize(1180, 900)
        self.window.creator_checkbox.setChecked(True)
        self.settle()
        self.window.creator_input.setFocus()
        QTest.keyClick(self.window.creator_input, Qt.Key.Key_Tab)
        self.assertIs(self.app.focusWidget(), self.window.output_path)
        self.window.auto_update_checkbox.setFocus()
        QTest.keyClick(self.window.auto_update_checkbox, Qt.Key.Key_Tab)
        self.assertIs(self.app.focusWidget(), self.window.content_panel.selector)

    def test_long_corpus_filename_cannot_force_horizontal_form_overflow(self):
        self.window.resize(1040, 700)
        self.window.corpus_label.setText("long-corpus-name-" * 16 + ".json · 2399 条")
        self.settle()
        self.assertEqual(self.window.scroll_area.horizontalScrollBar().maximum(), 0)
        self.assertLessEqual(self.window.summary_card.geometry().right(), self.window.scroll_area.widget().width())

    def test_layout_selection_waits_for_images_and_reflows_thumbnails(self):
        dialog = LayoutChooserDialog("A", self.window)
        try:
            dialog.show()
            dialog.resize(540, 600)
            dialog.all_button.click()
            self.settle()
            self.assertFalse(dialog.apply_button.isEnabled())
            dialog.set_images(tuple((letter, png_bytes()) for letter in LAYOUT_LABELS))
            self.settle()
            self.assertTrue(dialog.apply_button.isEnabled())
            self.assertEqual(dialog.scroll.horizontalScrollBar().maximum(), 0)
            for button in dialog.buttons.values():
                self.assertGreaterEqual(button.width() - 24, button.fontMetrics().horizontalAdvance(button.text()))
        finally:
            dialog.reject()
            dialog.deleteLater()

    def test_new_preview_page_starts_at_top_in_original_size_mode(self):
        pages = tuple(CalendarPage(date(2027, 1, 1), letter, letter, "测试语录", "出处") for letter in "AB")
        dialog = BatchPreviewDialog(pages, tuple((letter, png_bytes()) for letter in "AB"), self.window)
        try:
            dialog.show()
            dialog.zoom.setCurrentIndex(1)
            self.settle()
            dialog.scroll.verticalScrollBar().setValue(300)
            self.assertGreater(dialog.scroll.verticalScrollBar().value(), 0)
            dialog.next_button.click()
            self.assertEqual(dialog.index, 1)
            self.assertEqual(dialog.scroll.verticalScrollBar().value(), 0)
        finally:
            dialog.reject()
            dialog.deleteLater()

    def test_preview_dialogs_can_maximize_and_scroll_full_size_images(self):
        page = CalendarPage(date(2027, 1, 1), "A", "A", "测试语录", "出处")
        image = QImage(2244, 2804, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.white)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buffer, "PNG")
        payload = bytes(buffer.data())
        dialogs = (
            FirstPageDialog(page, payload, 1, self.window),
            BatchPreviewDialog((page,), (("A", payload),), self.window),
        )
        try:
            for dialog in dialogs:
                with self.subTest(dialog=dialog.windowTitle()):
                    self.assertTrue(dialog.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint)
                    dialog.show()
                    dialog.showMaximized()
                    self.settle()
                    self.assertTrue(dialog.isMaximized())
                    dialog.zoom.setCurrentIndex(1)
                    self.settle()
                    self.assertEqual(dialog.image.size(), image.size())
                    self.assertGreater(dialog.scroll.verticalScrollBar().maximum(), 0)
        finally:
            for dialog in dialogs:
                dialog.reject()
                dialog.deleteLater()
            self.settle()

    def test_narrow_quote_picker_preserves_controls_and_both_panes(self):
        dialog = QuotePickerDialog(self.window.quotes, date(2027, 1, 1), (), "", self.window)
        try:
            dialog.show()
            dialog.resize(600, 540)
            dialog.preview_timer.stop()
            self.settle()
            for widget in (dialog.refresh_button, dialog.candidate_count, dialog.preview_layout,
                           dialog.use_button, dialog.cancel_button):
                self.assert_inside(widget, dialog)
            for index in range(2):
                self.assertGreater(dialog.splitter.widget(index).height(), 60)
            dialog.splitter.setSizes([0, 500])
            self.settle()
            self.assertGreater(dialog.splitter.widget(0).height(), 0)
        finally:
            dialog.reject()
            dialog.deleteLater()

    def test_history_keeps_status_column_visible_at_minimum_width(self):
        with patch("calendar_workflow.history_dialog.threading.Thread"):
            dialog = HistoryDialog(Path(self.scratch.name), self.window)
        try:
            dialog.show()
            dialog.resize(620, 460)
            self.settle()
            header = dialog.table.horizontalHeader()
            self.assertLessEqual(header.sectionViewportPosition(4) + header.sectionSize(4),
                                 dialog.table.viewport().width())
            self.assertFalse(dialog.details.isVisible())
            self.assertEqual(dialog.table.horizontalScrollBar().maximum(), 0)
        finally:
            dialog.reject()
            dialog.deleteLater()


if __name__ == "__main__":
    unittest.main()
