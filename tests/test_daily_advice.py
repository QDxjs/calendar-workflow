"""Keep exact advice pairing, approved typography and manifest replay consistent."""

import copy
import csv
from datetime import date, timedelta
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from calendar_workflow import daily_advice
from calendar_workflow.calendar_models import CalendarPage
from calendar_workflow.content_sources import ManualQuoteSource, plan_manual_page
from calendar_workflow.daily_advice import advice_catalog, advice_for_quote, advice_lines, snapshot_key
from generate import RENDERERS, metadata, prepare_pages, prepare_replay, validate_pages, write_batch
from launcher import plan_pages
from calendar_workflow.quote_library import builtin_curation, builtin_quotes
from calendar_workflow.svg_primitives import SERIF


NAMESPACE = "{http://www.w3.org/2000/svg}"


class DailyAdviceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.quotes = builtin_quotes()
        cls.first = cls.quotes[0]
        cls.day = date(2027, 1, 1)

    def render(self, layout, kind="yi", value="忠于本心", creator="", day=None):
        values = metadata(day or self.day, layout, self.first["quote"], self.first["source"],
                          creator, kind, value)
        return ET.fromstring(RENDERERS[layout](values))

    def group(self, root, role):
        return root.find(f"{NAMESPACE}g[@data-role='{role}']")

    def test_all_active_uuids_have_exact_snapshot_pairs_and_removed_ones_do_not_return(self):
        catalog = advice_catalog()
        self.assertEqual(set(catalog["by_id"]), {quote["quote_id"] for quote in self.quotes})
        self.assertFalse(set(catalog["by_id"]) & set(builtin_curation()["blocked_uuids"]))
        for quote in self.quotes:
            with self.subTest(quote_id=quote["quote_id"]):
                advice = advice_for_quote(quote["quote"], quote["source"], quote["quote_id"])
                self.assertIn(advice["advice_kind"], ("yi", "ji"))
                self.assertEqual(advice, advice_for_quote(quote["quote"], quote["source"]))
        corrected = next(quote for quote in self.quotes if quote["quote"].startswith("不管你说再多的谎"))
        self.assertTrue(advice_for_quote(corrected["quote"], corrected["source"], corrected["quote_id"]))
        self.assertEqual(advice_for_quote(corrected["quote"].replace("谎", "慌"),
                                         corrected["source"], corrected["quote_id"]), {})

    def test_changed_text_source_or_forged_uuid_never_reuses_a_pair(self):
        quote = self.first
        self.assertEqual(advice_for_quote(quote["quote"] + "新", quote["source"], quote["quote_id"]), {})
        self.assertEqual(advice_for_quote(quote["quote"], "其他出处", quote["quote_id"]), {})
        self.assertEqual(advice_for_quote(quote["quote"], quote["source"], "unknown-id"), {})

    def test_each_page_uses_one_quote_typeface_and_keeps_kind_with_the_phrase(self):
        for layout in RENDERERS:
            for kind, phrase in (("yi", "忠于本心"), ("ji", "口出狂言"), ("yi", "珍惜所有尽好本分")):
                with self.subTest(layout=layout, kind=kind, phrase=phrase):
                    root = self.render(layout, kind, phrase)
                    header = self.group(root, "advice")
                    self.assertEqual(len(header), 1)
                    body = header.find(f"{NAMESPACE}text")
                    quote = self.group(root, "quote-block").find(f"{NAMESPACE}text")
                    for attribute, default in (("font-family", SERIF), ("font-weight", "normal"), ("fill", "#171716")):
                        self.assertEqual(body.get(attribute, default), quote.get(attribute, default))
                    self.assertEqual("".join(body.itertext()), ("宜" if kind == "yi" else "忌") + phrase)
                    self.assertTrue(all(set(span.attrib) == {"x", "y"} for span in body))

    def test_approved_word_breaks_do_not_cut_common_words(self):
        for layout in ("B", "E"):
            self.assertEqual(advice_lines("yi", "接纳成长阵痛", layout), ["宜接纳", "成长阵痛"])
            self.assertEqual(advice_lines("yi", "珍惜所有尽好本分", layout), ["宜珍惜所有", "尽好本分"])
        self.assertEqual(advice_lines("yi", "换个角度看风景", "D"), ["宜换个角度", "看风景"])
        for record in advice_catalog()["by_id"].values():
            for layout, capacity in daily_advice.LINE_CAPACITIES.items():
                parts = advice_lines(record["kind"], record["text"], layout)
                self.assertNotIn(parts[0], ("宜", "忌"))
                self.assertTrue(all(len(part) <= capacity for part in parts))

    def test_d_vertical_characters_stay_in_light_half_of_circle(self):
        for phrase in {record["text"] for record in advice_catalog()["by_id"].values()}:
            root = self.render("D", value=phrase)
            spans = self.group(root, "advice")[0]
            for span in spans:
                position, baseline = float(span.get("x")), float(span.get("y"))
                self.assertLess(position + 17, 696)
                self.assertGreater(baseline - 29, 24)
                for horizontal in (position - 17, position + 17):
                    for vertical in (baseline - 29, baseline + 6):
                        self.assertLess(math.hypot(horizontal - 696, vertical - 115), 235)

    def test_footer_and_creator_are_centered_for_all_weekdays_and_layouts(self):
        for layout in RENDERERS:
            for offset in range(7):
                day = self.day + timedelta(days=offset)
                root = self.render(layout, creator='Studio & "署名" <测试>', day=day)
                footer = self.group(root, "footer-weekday")[0]
                creator = self.group(root, "creator")[0]
                self.assertEqual((footer.get("x"), footer.get("text-anchor")), ("561", "middle"))
                self.assertEqual((creator.get("x"), creator.get("text-anchor")), ("561", "middle"))
                self.assertEqual(creator.text, 'Studio & "署名" <测试>')
                labels = ["".join(node.itertext()) for node in root.iter(f"{NAMESPACE}text")]
                self.assertEqual(labels.count(footer.text), 1)
                self.assertNotIn("Every day has a margin.", labels)
                self.assertIn(f"{day.year} 年 {day.month} 月", labels)

    def test_selected_random_and_repeated_layout_pages_keep_the_same_advice(self):
        for layout in ("A+B", "RANDOM"):
            for quantity in (None, 3):
                pages = plan_pages([self.day], self.quotes, layout, 17, pages_per_date=quantity)
                for page in pages:
                    self.assertEqual({field: getattr(page, field) for field in
                                      ("advice_kind", "advice_text", "advice_method")},
                                     advice_for_quote(page.quote, page.source, page.quote_id))
        manual = plan_manual_page(self.day, ManualQuoteSource("手写的独立内容。"), "D").pages[0]
        self.assertEqual((manual.advice_kind, manual.advice_text, manual.advice_method), ("", "", ""))

    def test_manifest_freezes_advice_and_legacy_replay_never_looks_up_new_content(self):
        pages = plan_pages([self.day], self.quotes, "A+D", selected_quote=self.first)
        with tempfile.TemporaryDirectory() as scratch:
            batch = Path(scratch) / "advice"
            write_batch(pages, batch, seed=17, on_progress=lambda *_: None)
            with patch("calendar_workflow.calendar_imports.advice_for_quote", side_effect=AssertionError("replay looked up advice")):
                self.assertEqual(prepare_replay(batch / "manifest.csv"), (pages, 17))
                legacy = Path(scratch) / "legacy.csv"
                fields = ("date", "layout", "quote", "source", "quote_id")
                with legacy.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=fields)
                    writer.writeheader()
                    writer.writerow(dict(date=self.day.isoformat(), layout="A", **self.first))
                replayed = prepare_replay(legacy)[0][0]
                self.assertEqual((replayed.advice_kind, replayed.advice_text), ("", ""))

    def test_partial_unsupported_or_unsafe_advice_is_rejected(self):
        for kind, value, method in (("yi", "", ""), ("", "静心阅读", ""), ("bad", "静心阅读", ""),
                                    ("yi", "<script>", ""), ("yi", "静心\x00阅读", ""),
                                    ("yi", "长" * 9, ""), ("yi", "静心阅读", "unknown")):
            with self.subTest(kind=kind, value=value), self.assertRaises(ValueError):
                validate_pages([CalendarPage(self.day, "A", "A", "手写的独立内容。", "出处",
                                             advice_kind=kind, advice_text=value, advice_method=method)])

    def test_csv_advice_roundtrips_without_interpreting_it_as_quote_text(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "content.csv"
            path.write_text("date,quote,source,layout,advice_kind,advice_text,advice_method\n"
                            "2027-01-01,手写的独立内容。,出处,D,ji,口出狂言,custom\n", encoding="utf-8")
            page = prepare_pages(path)[0]
            self.assertEqual((page.quote, page.advice_kind, page.advice_text, page.advice_method),
                             ("手写的独立内容。", "ji", "口出狂言", "custom"))

    def test_missing_or_malformed_catalog_fails_with_an_actionable_error(self):
        self.addCleanup(advice_catalog.cache_clear)
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "DAILY_ADVICE.json"
            with patch.object(daily_advice, "ADVICE_PATH", path):
                for contents in (None, "{", "[]", '{"schema_version":1,"records":[]}'):
                    advice_catalog.cache_clear()
                    if contents is not None:
                        path.write_text(contents, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "完整解压"):
                        advice_catalog()


if __name__ == "__main__":
    unittest.main()
