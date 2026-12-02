"""Exercise generated file:// galleries in the installed Qt Chromium engine.

Run separately from unittest so WebEngine owns its application lifecycle.
No network or additional packages are required beyond the pinned PySide6.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from PySide6.QtCore import QEventLoop, QTimer, QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInterceptor, QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from calendar_workflow.calendar_models import CalendarPage
from calendar_workflow.generate import write_batch
from calendar_workflow.content_sources import ManualQuoteSource, plan_manual_page


class OfflineOnly(QWebEngineUrlRequestInterceptor):
    def __init__(self, parent):
        super().__init__(parent)
        self.remote = []

    def interceptRequest(self, info):
        if info.requestUrl().scheme() in ('http', 'https'):
            self.remote.append(info.requestUrl().toString())
            info.block(True)


def evaluate(page, expression):
    loop = QEventLoop()
    results = []
    page.runJavaScript(expression, 0, lambda result: (results.append(result), loop.quit()))
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    if not results:
        raise RuntimeError('Browser JavaScript timed out.')
    return results[0]


def check(page, expression, message):
    if not evaluate(page, f'Boolean({expression})'):
        raise AssertionError(message)


def wait_for(page, expression, message, timeout=3.0):
    deadline = time.monotonic() + timeout
    while True:
        if evaluate(page, f'Boolean({expression})'):
            return
        if time.monotonic() >= deadline:
            state = evaluate(page, 'JSON.stringify({search:document.getElementById("search").value,'
                                   'month:document.getElementById("month").value,'
                                   'layout:document.getElementById("layout").value,'
                                   'visible:document.querySelectorAll(".card:not([hidden])").length,'
                                   'viewerOpen:document.getElementById("viewer").open,'
                                   'result:document.getElementById("result-count").textContent})')
            raise AssertionError(f'{message} Browser state: {state}')
        loop = QEventLoop()
        QTimer.singleShot(50, loop.quit)
        loop.exec()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    app = QApplication([])
    profile = QWebEngineProfile(app)
    interceptor = OfflineOnly(profile)
    profile.setUrlRequestInterceptor(interceptor)
    view = QWebEngineView()
    page = QWebEnginePage(profile, view)
    view.setPage(page)
    view.resize(1000, 780)
    view.show()
    with tempfile.TemporaryDirectory(prefix='calendar-gallery-ui-') as temporary:
        batch = Path(temporary) / 'batch'
        days = (date(2027, 1, 1), date(2028, 1, 1), date(2028, 2, 29), date(2028, 3, 1))
        pages = [CalendarPage(day, layout, layout, f'离线浏览测试语录{index}', '测试出处')
                 for index, (day, layout) in enumerate(zip(days, 'ABCD'), start=1)]
        manual = '手写第一行\n第二行 & <script>alert("手写")</script>'
        pages[0] = plan_manual_page(days[0], ManualQuoteSource(manual), 'A', 17).pages[0]
        pages[1] = plan_manual_page(days[1], ManualQuoteSource(''), 'B', 17).pages[0]
        pages[2] = CalendarPage(days[2], 'C', 'C', '离线浏览测试语录3', '测试出处',
                                advice_kind='yi', advice_text='静心阅读', advice_method='custom')
        write_batch(pages, batch, seed=17, on_progress=lambda *_: None)
        # Deliberately broken image must not prevent navigation or close.
        (batch / 'png' / '2028-03-01_layout-D.png').unlink()
        loop = QEventLoop()
        loaded = []
        page.loadFinished.connect(lambda ok: (loaded.append(ok), loop.quit()))
        view.load(QUrl.fromLocalFile(str(batch / 'index.html')))
        QTimer.singleShot(30000, loop.quit)
        loop.exec()
        if loaded != [True]:
            raise AssertionError(f'Local gallery failed to load: {loaded}')
        js = lambda value: evaluate(page, value)
        check(page, '!document.getElementById("filters").hidden', 'Filters did not initialize.')
        check(page, 'document.querySelectorAll(".card:not([hidden])").length===4', 'Wrong initial count.')
        manual_json = json.dumps(manual, ensure_ascii=True)
        check(page, f'document.querySelector(".quote").textContent==={manual_json}', 'Manual newlines or escaping changed.')
        check(page, 'document.querySelector(".source").textContent===""', 'Empty manual attribution not preserved.')
        check(page, '[...document.querySelectorAll(".card")][1].querySelector(".quote").textContent===""', 'Blank card gained placeholder text.')
        check(page, '!document.querySelector(".card script")', 'Manual text became executable markup.')
        check(page, 'document.querySelectorAll(".advice").length===1&&'
                    'document.querySelector(".advice").textContent==="宜静心阅读"',
              'Advice details were changed or added to an unmatched calendar.')
        js('document.getElementById("search").value="宜静心阅读";'
           'document.getElementById("search").dispatchEvent(new Event("input"))')
        wait_for(page, 'document.querySelectorAll(".card:not([hidden])").length===1&&'
                       'document.querySelector(".card:not([hidden])").dataset.layout==="C"',
                 'Searching advice did not isolate the matching calendar.')
        js('document.getElementById("search").value="";'
           'document.getElementById("search").dispatchEvent(new Event("input"))')
        wait_for(page, 'document.querySelectorAll(".card:not([hidden])").length===4',
                 'Clearing advice search did not restore all calendars.')
        wait_for(page, 'document.querySelector(".preview img").naturalWidth===2244&&'
                       'document.querySelector(".preview img").naturalHeight===2804',
                 'Gallery preview did not load the 2x image.')
        js('document.querySelector(".preview").click()')
        check(page, 'document.getElementById("viewer").open', 'Lightbox did not open.')
        wait_for(page, 'document.getElementById("viewer-image").naturalWidth===2244&&'
                       'document.getElementById("viewer-image").naturalHeight===2804',
                 'Lightbox did not load the full-resolution 2x image.')
        check(page, f'document.getElementById("viewer-caption").textContent==={manual_json}', 'Lightbox manual content or escaping changed.')
        check(page, 'getComputedStyle(document.querySelector(".quote")).whiteSpace==="pre-wrap"', 'Manual visual line breaks collapsed.')
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
            wait = QEventLoop()
            QTimer.singleShot(250, wait.quit)
            wait.exec()
            view.grab().save(str(args.screenshots / 'gallery-manual.png'))
        check(page, 'document.getElementById("viewer-prev").disabled', 'First page boundary missing.')
        js('document.getElementById("viewer").dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowRight",bubbles:true}))')
        check(page, 'document.getElementById("viewer-title").textContent.includes("2 / 4")', 'Keyboard next failed.')
        check(page, 'document.getElementById("viewer-caption").textContent===""', 'Blank calendar lightbox did not keep an empty caption.')
        check(page, 'document.getElementById("viewer-png").getAttribute("href").includes("2028-01-01_layout-B.png")', 'Download points to wrong page.')
        js('document.getElementById("viewer-zoom").click()')
        check(page, '!document.getElementById("viewer-stage").classList.contains("fit")', 'Original size failed.')
        js('document.getElementById("viewer").close()')
        js('document.getElementById("month").value="2028-01";document.getElementById("month").dispatchEvent(new Event("change"))')
        wait_for(page, 'document.querySelectorAll(".card:not([hidden])").length===1', 'Year-month filtering failed.')
        js('document.querySelector(".card:not([hidden]) .preview").click()')
        check(page, 'document.getElementById("viewer-prev").disabled&&document.getElementById("viewer-next").disabled', 'Filtered lightbox navigation escaped result set.')
        js('document.getElementById("search").value="NO_MATCH";document.getElementById("search").dispatchEvent(new Event("input"))')
        wait_for(page, '!document.getElementById("viewer").open&&document.querySelectorAll(".card:not([hidden])").length===0', 'Zero-result state failed.')
        js('document.getElementById("search").value="";document.getElementById("month").value="";document.getElementById("layout").value="C";document.getElementById("layout").dispatchEvent(new Event("change"))')
        wait_for(page, 'document.querySelectorAll(".card:not([hidden])").length===1', 'Combined filter reset failed.')
        js('document.getElementById("layout").value="";document.getElementById("layout").dispatchEvent(new Event("change"));document.querySelector(".preview").click()')
        # Actual key events exercise native Escape and browser focus restoration.
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        QTest.keyClick(view.focusProxy(), Qt.Key.Key_Escape)
        wait = QEventLoop()
        QTimer.singleShot(200, wait.quit)
        wait.exec()
        check(page, '!document.getElementById("viewer").open', 'Native Escape failed.')
        check(page, 'document.activeElement.classList.contains("preview")', 'Focus did not return to trigger.')
        js('document.querySelectorAll(".preview")[3].click()')
        # An event-loop turn lets the file decoder report the missing image.
        wait = QEventLoop()
        QTimer.singleShot(300, wait.quit)
        wait.exec()
        check(page, '!document.getElementById("viewer-error").hidden', 'Missing-image message not shown.')
        js('document.getElementById("viewer-prev").click()')
        check(page, '!document.getElementById("viewer-image").hidden', 'Broken image blocked healthy page.')
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
            js('document.getElementById("viewer-zoom").click()')
            wait = QEventLoop()
            QTimer.singleShot(250, wait.quit)
            wait.exec()
            view.grab().save(str(args.screenshots / 'gallery-lightbox.png'))
        if interceptor.remote:
            raise AssertionError('Gallery attempted network access.')
        variants = [CalendarPage(date(2026, 11, 28), 'A', 'A', f'同日同版式候选 {number}',
                                 '测试出处', variant=number) for number in range(1, 4)]
        variant_batch = Path(temporary) / 'variants'
        write_batch(variants, variant_batch, seed=17, on_progress=lambda *_: None)
        loaded.clear()
        view.load(QUrl.fromLocalFile(str(variant_batch / 'index.html')))
        QTimer.singleShot(30000, loop.quit)
        loop.exec()
        if loaded != [True]:
            raise AssertionError(f'Variant gallery failed to load: {loaded}')
        check(page, 'document.querySelectorAll(".card").length===3', 'Repeated-layout cards were lost.')
        js('document.querySelector(".preview").click()')
        for index, variant in enumerate(variants):
            for extension in ('png', 'svg'):
                expected = json.dumps(f'{extension}/{variant.basename}.{extension}')
                check(page, f'document.getElementById("viewer-{extension}").getAttribute("href")==={expected}',
                      f'Variant {index + 1} {extension} download points to the wrong page.')
            caption = json.dumps(f'{variant.quote} · {variant.source}', ensure_ascii=True)
            check(page, f'document.getElementById("viewer-caption").textContent==={caption}',
                  'Variant navigation reused another page caption.')
            if index < len(variants) - 1:
                js('document.getElementById("viewer-next").click()')
        check(page, 'document.getElementById("viewer-next").disabled', 'Last variant boundary missing.')
        js('document.getElementById("viewer").close();document.getElementById("search").value="候选 2";'
           'document.getElementById("search").dispatchEvent(new Event("input"))')
        wait_for(page, 'document.querySelectorAll(".card:not([hidden])").length===1',
                 'Variant search did not isolate the selected quote.')
        js('document.querySelector(".card:not([hidden]) .preview").click()')
        expected = json.dumps(f'png/{variants[1].basename}.png')
        check(page, f'document.getElementById("viewer-png").getAttribute("href")==={expected}',
              'Filtered variant points to another page.')
        check(page, 'document.getElementById("viewer-prev").disabled&&document.getElementById("viewer-next").disabled',
              'Filtered variant navigation escaped the result set.')
        js('document.getElementById("viewer").close();document.getElementById("search").value="";'
           'document.getElementById("search").dispatchEvent(new Event("input"))')
        for width in (1000, 640, 390, 320):
            view.resize(width, 640)
            wait = QEventLoop()
            QTimer.singleShot(150, wait.quit)
            wait.exec()
            check(page, 'document.documentElement.scrollWidth<=innerWidth',
                  f'Gallery overflows horizontally at {width}px.')
            if args.screenshots:
                view.grab().save(str(args.screenshots / f'gallery-{width}.png'))
            js('document.querySelector(".preview").click()')
            check(page, '[...document.querySelectorAll(".viewer-controls button,.viewer-controls a")].every(element=>{'
                  'const box=element.getBoundingClientRect();return box.left>=0&&box.right<=innerWidth;})',
                  f'Lightbox actions clipped at {width}px.')
            check(page, 'document.getElementById("viewer-stage").clientHeight>=100',
                  f'Lightbox controls consume the image viewport at {width}px.')
            if args.screenshots:
                wait = QEventLoop()
                QTimer.singleShot(150, wait.quit)
                wait.exec()
                view.grab().save(str(args.screenshots / f'gallery-viewer-{width}.png'))
            js('document.getElementById("viewer").close()')
        if interceptor.remote:
            raise AssertionError('Variant gallery attempted network access.')
        print('Offline Chromium gallery passed: advice details/search, navigation, keyboard/Escape, focus, zoom, year-month filters, downloads, zero results, broken images and same-date/layout variants.')
    view.close()
    page.deleteLater()
    app.processEvents()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
