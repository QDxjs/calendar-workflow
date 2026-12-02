"""Capture and check desktop layouts at the requested Qt display scale."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import queue
import sys
import tempfile
import threading
import time
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.dont_write_bytecode = True

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from calendar_workflow.desktop import APP_STYLE, CalendarWindow
from calendar_workflow.calendar_models import PreviewCompleted
from calendar_workflow.calendar_preview import run_preview_job
from calendar_workflow.generate import APP_VERSION, write_batch
from calendar_workflow.history_dialog import HistoryDialog
from calendar_workflow.preview_dialogs import BatchPreviewDialog
from calendar_workflow.quote_import_dialog import QuotePreviewDialog
from calendar_workflow.quote_library import inspect_quotes
from calendar_workflow.quote_picker_dialog import QuotePickerDialog
from calendar_workflow.update_service import create_update_manifest, parse_update_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    for filename in ("segoeui.ttf", "segoeuib.ttf", "msyh.ttc", "msyhbd.ttc", "msyhl.ttc"):
        font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / filename
        if QFontDatabase.addApplicationFont(str(font)) < 0:
            raise RuntimeError(f"Could not load the installed font: {filename}")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    app.setFont(QFont("Segoe UI", 10))
    captures = []
    with tempfile.TemporaryDirectory(prefix="calendar-ui-") as scratch:
        with patch("calendar_workflow.preferences.preferences_path", return_value=Path(scratch) / "settings.json"), patch(
            "desktop.load_output_directory", return_value=Path("calendar_runs").resolve(),
        ):
            window = CalendarWindow()
            try:
                window.start.setText("20270101")
                window.layout_choice.set_selection("A+C+F")
                window.show()
                for name, width, height in (("wide", 1180, 900), ("standard", 1040, 700), ("narrow", 720, 600), ("minimum", 680, 540)):
                    for mode in ("random", "same_quote", "manual"):
                        manual = mode == "manual"
                        window.resize(width, height)
                        window.content_panel.selector.setCurrentIndex(int(manual))
                        window.generation_mode.setCurrentIndex(0 if mode == "random" else 1)
                        window.scroll_area.verticalScrollBar().setValue(0)
                        for _iteration in range(4):
                            app.processEvents()
                        for button in (window.sample_button, window.generate_button,
                                       window.preview_button, window.cancel_button,
                                       window.replay_button, window.reroll_button):
                            position = button.mapTo(window.centralWidget(), QPoint())
                            if (position.x() < 0 or position.y() < 0
                                    or position.x() + button.width() > window.centralWidget().width()
                                    or position.y() + button.height() > window.centralWidget().height()):
                                raise RuntimeError(f"Action clipped at {name}: {button.text()}")
                        if window.scroll_area.horizontalScrollBar().maximum():
                            raise RuntimeError(f"Settings overflow horizontally at {name}.")
                        filename = f"{name}-{mode}.png"
                        if not window.grab().save(str(args.output / filename)):
                            raise RuntimeError(f"Could not save {filename}")
                        captures.append({
                            "image": filename,
                            "window": [window.width(), window.height()],
                            "device_pixel_ratio": window.devicePixelRatioF(),
                            "scroll_max": window.scroll_area.verticalScrollBar().maximum(),
                        })
                window.resize(1180, 900)
                window.content_panel.selector.setCurrentIndex(0)
                window.period.setCurrentText("日期范围")
                window.end.setText("20270107")
                window.creator_checkbox.setChecked(True)
                window.creator_input.setText("林间书房 · 2027")
                window.scroll_area.verticalScrollBar().setValue(0)
                for _iteration in range(4):
                    app.processEvents()
                window.grab().save(str(args.output / "date-range.png"))
                captures.append({"image": "date-range.png", "scenario": "complete range dates and creator"})
                window.period.setCurrentText("单日")
                window.creator_checkbox.setChecked(False)
                window.resize(720, 600)
                for _iteration in range(4):
                    app.processEvents()
                window.scroll_area.ensureWidgetVisible(window.auto_update_checkbox)
                app.processEvents()
                position = window.auto_update_checkbox.mapTo(window.scroll_area.viewport(), QPoint())
                if (position.x() < 0 or position.y() < 0
                        or position.x() + window.auto_update_checkbox.width() > window.scroll_area.viewport().width()
                        or position.y() + window.auto_update_checkbox.height() > window.scroll_area.viewport().height()):
                    raise RuntimeError("Automatic update preference is clipped or cannot be reached.")
                window.grab().save(str(args.output / "update-settings.png"))
                captures.append({"image": "update-settings.png", "scenario": "automatic update preference"})
                window.period.grab().save(str(args.output / "dropdown.png"))
                window.period.setEnabled(False)
                window.period.grab().save(str(args.output / "dropdown-disabled.png"))
                events = queue.Queue()
                run_preview_job(window._layout_example_pages(), threading.Event(), events)
                result = None
                while not events.empty():
                    result = events.get_nowait()
                if not isinstance(result, PreviewCompleted):
                    raise RuntimeError(f"Layout examples failed: {result}")
                window._layout_images = result.images
                window._show_layouts()
                app.processEvents()
                dialog = window._layout_dialog
                dialog.resize(540, 600)
                for _iteration in range(5):
                    app.processEvents()
                for button in (dialog.random_button, dialog.all_button,
                               dialog.apply_button, dialog.close_button):
                    position = button.mapTo(dialog, QPoint())
                    if (position.x() < 0 or position.x() + button.width() > dialog.width()
                            or position.y() < 0 or position.y() + button.height() > dialog.height()):
                        raise RuntimeError(f"Layout chooser action clipped: {button.text()}")
                dialog.grab().save(str(args.output / "layout-chooser.png"))
                if dialog.scroll.horizontalScrollBar().maximum():
                    raise RuntimeError("Layout chooser thumbnails overflow horizontally.")
                captures.append({"image": "layout-chooser.png", "scenario": "narrow layout chooser"})
                dialog.reject()
                picker = QuotePickerDialog(window.quotes, window._date("20261127"), ("A", "B"), "", window)
                try:
                    picker.query.setText("苏轼 明月")
                    picker.show()
                    deadline = time.monotonic() + 15
                    while not picker.use_button.isEnabled() and time.monotonic() < deadline:
                        app.processEvents()
                        time.sleep(0.02)
                    if not picker.use_button.isEnabled():
                        raise RuntimeError(f"Quote picker preview failed: {picker.preview_status.text()}")
                    for name, width, height in (("wide", 1060, 760), ("narrow", 640, 600)):
                        picker.resize(width, height)
                        for _iteration in range(4):
                            app.processEvents()
                        for button in (picker.refresh_button, picker.use_button, picker.cancel_button,
                                       picker.preview_layout, picker.candidate_count):
                            position = button.mapTo(picker, QPoint())
                            if (position.x() < 0 or position.x() + button.width() > picker.width()
                                    or position.y() < 0 or position.y() + button.height() > picker.height()):
                                raise RuntimeError(f"Quote picker control clipped: {name}")
                        picker.grab().save(str(args.output / f"quote-picker-{name}.png"))
                        captures.append({"image": f"quote-picker-{name}.png", "scenario": "quote search and actual preview"})
                finally:
                    picker.reject()
                    picker.deleteLater()
                window.content_panel.selector.setCurrentIndex(0)
                window.generation_mode.setCurrentIndex(0)
                window.quantity.setText("3")
                window.layout_choice.set_selection("A")
                plan = window._plan_for_settings()
                previews = queue.Queue()
                run_preview_job(plan.pages, threading.Event(), previews)
                while not previews.empty():
                    result = previews.get_nowait()
                if not isinstance(result, PreviewCompleted):
                    raise RuntimeError(f"Batch preview failed: {result}")
                batch_dialog = BatchPreviewDialog(plan.pages, result.images, window)
                try:
                    batch_dialog.show()
                    batch_dialog.next_button.click()
                    app.processEvents()
                    if batch_dialog.index != 1:
                        raise RuntimeError("Batch preview did not navigate to the next page.")
                    batch_dialog.grab().save(str(args.output / "batch-preview.png"))
                    captures.append({"image": "batch-preview.png", "scenario": "second page in batch preview"})
                finally:
                    batch_dialog.reject()
                    batch_dialog.deleteLater()
                history_root = Path(scratch) / "history"
                write_batch(list(plan.pages[:2]), history_root / "sample-batch", on_progress=lambda *_: None)
                history = HistoryDialog(history_root, window)
                try:
                    history.show()
                    deadline = time.monotonic() + 5
                    while not history.model.rowCount() and time.monotonic() < deadline:
                        app.processEvents()
                        time.sleep(0.02)
                    if not history.model.rowCount():
                        raise RuntimeError("History scan did not return the saved sample batch.")
                    history.table.selectRow(0)
                    for name, width, height in (("wide", 980, 680), ("narrow", 620, 460)):
                        history.resize(width, height)
                        for _iteration in range(4):
                            app.processEvents()
                        if history.table.horizontalScrollBar().maximum():
                            raise RuntimeError(f"History status column is not visible at {name}.")
                        history.grab().save(str(args.output / f"history-{name}.png"))
                        captures.append({"image": f"history-{name}.png", "window": [history.width(), history.height()]})
                finally:
                    history.reject()
                    history.deleteLater()
                imported = Path(scratch) / "quotes.json"
                imported.write_text(json.dumps([
                    {"name": "山重水复疑无路，柳暗花明又一村。", "from": "《游山西村》 · 陆游"},
                    {"name": "山重水复疑无路，柳暗花明又一村。", "from": "重复记录"},
                    {"name": "短", "from": "无效记录"},
                ], ensure_ascii=False), encoding="utf-8")
                imported_preview = QuotePreviewDialog(inspect_quotes(imported), imported.name, window)
                try:
                    imported_preview.show()
                    for name, width, height in (("wide", 820, 690), ("narrow", 620, 540)):
                        imported_preview.resize(width, height)
                        for _iteration in range(4):
                            app.processEvents()
                        for button in imported_preview.findChildren(QPushButton):
                            if not button.isVisible():
                                continue
                            position = button.mapTo(imported_preview, QPoint())
                            if not imported_preview.rect().contains(button.rect().translated(position)):
                                raise RuntimeError(f"Import action clipped: {button.text()}")
                        imported_preview.grab().save(str(args.output / f"quote-import-{name}.png"))
                        captures.append({"image": f"quote-import-{name}.png", "window": [imported_preview.width(), imported_preview.height()]})
                finally:
                    imported_preview.reject()
                    imported_preview.deleteLater()
                prompt_errors = []

                def capture_update_prompt():
                    prompt = app.activeModalWidget()
                    try:
                        if not isinstance(prompt, QMessageBox):
                            raise RuntimeError("Update notification dialog was not shown.")
                        for button in prompt.buttons():
                            position = button.mapTo(prompt, QPoint())
                            if (position.x() < 0 or position.y() < 0
                                    or position.x() + button.width() > prompt.width()
                                    or position.y() + button.height() > prompt.height()):
                                raise RuntimeError(f"Update action clipped: {button.text()}")
                        if not prompt.grab().save(str(args.output / "update-prompt.png")):
                            raise RuntimeError("Could not save update notification screenshot.")
                    except RuntimeError as exc:
                        prompt_errors.append(str(exc))
                    finally:
                        if isinstance(prompt, QMessageBox):
                            prompt.done(QMessageBox.StandardButton.No)

                release = parse_update_manifest(create_update_manifest("9.0.0", "a" * 64, "界面验收示例，不代表线上发行版本。"), APP_VERSION)
                QTimer.singleShot(100, capture_update_prompt)
                window._show_update_prompt(release)
                if prompt_errors:
                    raise RuntimeError("; ".join(prompt_errors))
                captures.append({"image": "update-prompt.png", "scenario": "simulated v9.0.0 update"})
            finally:
                window.poll_timer.stop()
                window.update_poll_timer.stop()
                window.auto_update_timer.stop()
                window.close()
                window.deleteLater()
                app.processEvents()
    (args.output / "report.json").write_text(
        json.dumps({"version": APP_VERSION, "captures": captures}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Desktop UI checks passed: {len(captures)} layouts at Qt scale {os.environ.get('QT_SCALE_FACTOR', '1')}.")


if __name__ == "__main__":
    main()
