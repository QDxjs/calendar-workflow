"""Preview rendering keeps physical pixels on scaled desktop displays."""

from datetime import date
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QEvent, QIODevice, QSize, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from calendar_workflow.calendar_models import CalendarPage, PreviewCompleted
from generate import PNG_HEIGHT, PNG_WIDTH, RENDERERS, metadata, svg_to_png, validate_png
from calendar_workflow.preview_dialogs import FirstPageDialog, _set_preview_pixmap
from calendar_workflow.quote_picker_dialog import QuotePickerDialog


class HighResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.source = QPixmap(2244, 2804)
        self.source.fill(Qt.GlobalColor.white)

    def image_bytes(self):
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        self.source.save(buffer, "PNG")
        return bytes(buffer.data())

    def test_default_export_is_2x_and_explicit_1x_still_works(self):
        self.assertEqual((PNG_WIDTH, PNG_HEIGHT), (2244, 2804))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            svg = root / "page.svg"
            svg.write_text(RENDERERS["C"](metadata(
                date(2027, 1, 1), "C", "测试高清日历。", "测试出处",
            )), encoding="utf-8")
            for scale, expected in ((None, (2244, 2804)), (1, (1122, 1402))):
                with self.subTest(scale=scale):
                    png = root / f"page-{scale}.png"
                    kwargs = {} if scale is None else {"scale": scale}
                    svg_to_png(svg, png, **kwargs)
                    validate_png(png, **kwargs)
                    self.assertEqual(struct.unpack_from(">II", png.read_bytes(), 16), expected)

    def test_fit_mode_uses_physical_pixels_without_changing_display_size(self):
        label = QLabel()
        try:
            for ratio in (1.0, 1.25, 1.5, 2.0, 3.0):
                with self.subTest(ratio=ratio), patch.object(label, "devicePixelRatioF", return_value=ratio):
                    _set_preview_pixmap(label, self.source, QSize(600, 500))
                    displayed = label.pixmap()
                    self.assertEqual(displayed.devicePixelRatio(), ratio)
                    self.assertEqual(displayed.height(), round(500 * ratio))
                    self.assertLessEqual(abs(label.height() - 500), 1)
                    self.assertLessEqual(abs(label.width() - 400), 1)
                    self.assertEqual(self.source.size(), QSize(2244, 2804))
                    self.assertEqual(self.source.devicePixelRatio(), 1.0)
        finally:
            label.deleteLater()

    def test_original_size_maps_image_pixels_to_display_pixels(self):
        label = QLabel()
        try:
            with patch.object(label, "devicePixelRatioF", return_value=2.0):
                _set_preview_pixmap(label, self.source, QSize(600, 500), original_size=True)
            self.assertEqual(label.pixmap().size(), QSize(2244, 2804))
            self.assertEqual(label.size(), QSize(1122, 1402))
        finally:
            label.deleteLater()

    def test_first_page_updates_after_screen_pixel_ratio_changes(self):
        parent = QWidget()
        page = CalendarPage(date(2027, 1, 1), "C", "C", "测试语录", "出处")
        dialog = FirstPageDialog(page, self.image_bytes(), 1, parent)
        try:
            with patch.object(dialog.image, "devicePixelRatioF", return_value=2.0):
                self.app.sendEvent(dialog, QEvent(QEvent.Type.DevicePixelRatioChange))
            self.assertEqual(dialog.image.pixmap().devicePixelRatio(), 2.0)
            self.assertEqual(dialog.pixmap.size(), QSize(2244, 2804))
        finally:
            dialog.reject()
            dialog.deleteLater()
            parent.deleteLater()

    def test_quote_picker_reports_and_displays_the_actual_hd_image(self):
        parent = QWidget()
        quotes = [{"quote": "测试高清日历。", "source": "测试出处", "quote_id": "hd-test"}]
        dialog = QuotePickerDialog(quotes, date(2027, 1, 1), ("C",), "", parent)
        dialog.preview_timer.stop()
        try:
            dialog._events.put((dialog._serial, PreviewCompleted((("C", self.image_bytes()),))))
            with patch.object(dialog.image, "devicePixelRatioF", return_value=2.0):
                dialog._poll()
            self.assertIn("2244 × 2804", dialog.preview_status.text())
            self.assertEqual(dialog.image.pixmap().devicePixelRatio(), 2.0)
            self.assertEqual(dialog.pixmap.size(), QSize(2244, 2804))
        finally:
            dialog.reject()
            dialog.deleteLater()
            parent.deleteLater()
