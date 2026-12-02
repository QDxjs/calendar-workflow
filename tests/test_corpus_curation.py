from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from calendar_workflow.page_validation import INVALID_XML_TEXT
from calendar_workflow.quote_library import QUOTE_CATEGORIES, QUOTE_DIRECTORY, builtin_curation, builtin_quotes, normalize_quote_key
from tools.verify_release import verify_builtin_corpus


class CorpusCurationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = builtin_curation()
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.safe = json.loads((QUOTE_DIRECTORY / "b.json").read_text(encoding="utf-8"))[0]
        self.fixed_id, self.fixed = next(
            (identifier, fields) for identifier, fields in self.policy["fixed_records"].items()
            if fields["hitokoto"].startswith("不管你说再多的谎")
        )
        self.write_library([self.safe])

    def write_library(self, records: list[dict]) -> None:
        for category in QUOTE_CATEGORIES:
            selected = [record for record in records if record["type"] == category]
            (self.root / f"{category}.json").write_text(json.dumps(selected, ensure_ascii=False), encoding="utf-8")
        (self.root / "CURATION.json").write_text(json.dumps(self.policy, ensure_ascii=False), encoding="utf-8")

    def load_temporary(self) -> list[dict[str, str]]:
        with patch("calendar_workflow.quote_library.QUOTE_DIRECTORY", self.root):
            return builtin_quotes()

    def test_reviewed_files_have_consistent_metadata_and_no_removed_or_duplicate_records(self) -> None:
        self.assertEqual(len(self.policy["blocked_uuids"]), 127)
        self.assertEqual(len(self.policy["fixed_records"]), 174)
        identifiers = set()
        texts = set()
        records_by_id = {}
        for category in QUOTE_CATEGORIES:
            filename = f"{category}.json"
            records = json.loads((QUOTE_DIRECTORY / filename).read_text(encoding="utf-8"))
            self.assertEqual(len(records), self.policy["files"][filename]["records"])
            for record in records:
                self.assertEqual(record["type"], category)
                self.assertNotIn(record["uuid"], self.policy["blocked_uuids"])
                self.assertNotIn(record["uuid"], identifiers)
                identifiers.add(record["uuid"])
                text_key = normalize_quote_key(record["hitokoto"])
                self.assertNotIn(text_key, texts)
                texts.add(text_key)
                self.assertEqual(record["length"], len(record["hitokoto"]))
                for field in ("hitokoto", "from", "from_who"):
                    value = record[field]
                    if value is None:
                        continue
                    self.assertEqual(value, value.strip())
                    self.assertNotRegex(value, "[\u200b\ufeff\ufffd]")
                    self.assertIsNone(INVALID_XML_TEXT.search(value))
                records_by_id[record["uuid"]] = record
        self.assertEqual(len(records_by_id), 2504)
        for identifier, fields in self.policy["fixed_records"].items():
            self.assertEqual({field: records_by_id[identifier][field] for field in fields}, fields)
        self.assertEqual(len(verify_builtin_corpus()), 2339)

    def test_known_misspellings_are_absent(self) -> None:
        quotes = builtin_quotes()
        text = "\n".join(quote["quote"] + quote["source"] for quote in quotes)
        for mistake in ("说再多的慌", "低墒", "低嫡", "想加你", "为难当前", "雉楚", "卖香鸡呢"):
            self.assertNotIn(mistake, text)
        for correction in ("说再多的谎", "低熵", "想见你", "危难当前", "稚楚", "麦香鸡呢"):
            self.assertIn(correction, text)

    def test_removed_uuid_is_blocked_if_old_record_returns(self) -> None:
        record = copy.deepcopy(self.safe)
        record["uuid"] = self.policy["blocked_uuids"][0]
        self.write_library([record])
        with self.assertRaisesRegex(ValueError, "没有找到"):
            self.load_temporary()

    def test_corrected_text_and_attribution_cannot_regress(self) -> None:
        record = copy.deepcopy(self.safe)
        record.update(self.fixed)
        record["uuid"] = self.fixed_id
        self.write_library([record])
        self.assertEqual(self.load_temporary()[0]["quote"], self.fixed["hitokoto"])
        for field, bad_value in (("hitokoto", self.fixed["hitokoto"].replace("谎", "慌")), ("from", "旧的错误出处")):
            bad = copy.deepcopy(record)
            bad[field] = bad_value
            self.write_library([bad])
            with self.assertRaisesRegex(ValueError, "没有找到"):
                self.load_temporary()

    def test_unsafe_characters_do_not_enter_builtin_selection(self) -> None:
        for unsafe in ("\u200b", "\ufeff", "\x00", "\ufffd"):
            for field in ("hitokoto", "from", "from_who"):
                with self.subTest(unsafe=repr(unsafe), field=field):
                    bad = copy.deepcopy(self.safe)
                    bad["uuid"] = "new-test-record"
                    bad[field] = (bad.get(field) or "测试") + unsafe
                    self.write_library([bad])
                    with self.assertRaisesRegex(ValueError, "没有找到"):
                        self.load_temporary()

    def test_missing_or_broken_policy_has_an_actionable_error(self) -> None:
        policy_path = self.root / "CURATION.json"
        policy_path.unlink()
        with self.assertRaisesRegex(FileNotFoundError, "完整解压"):
            self.load_temporary()
        for payload in ("{", "[]", '{"schema_version":1}', json.dumps({**self.policy, "blocked_uuids": []})):
            policy_path.write_text(payload, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "完整解压"):
                self.load_temporary()


if __name__ == "__main__":
    unittest.main()
