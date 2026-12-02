"""Static feed discovery, public-release compatibility and persistent throttling."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from calendar_workflow import update_service as updates
from tools.write_update_manifest import APP_VERSION, write_update_manifest


class UpdateDiscoveryTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.cache = self.root / "update-cache.json"
        self.manifest = updates.create_update_manifest("0.6.12", "a" * 64, "发行说明")
        clock_patch = patch("calendar_workflow.update_service.time.time", return_value=1800000000)
        self.clock = clock_patch.start()
        self.addCleanup(clock_patch.stop)

    def _check(self, version="0.6.11", *, automatic=False):
        return updates.check_for_update(version, automatic=automatic, cache_path=self.cache)

    def test_static_feed_is_sufficient_and_never_uses_api(self):
        with patch("calendar_workflow.update_service._read_url", return_value=json.dumps(self.manifest).encode()) as read, \
                patch("calendar_workflow.update_service._read_response") as fallback:
            release = self._check()
        self.assertEqual(release.version, "0.6.12")
        self.assertEqual(release.sha256, "a" * 64)
        read.assert_called_once_with(updates.MANIFEST_URL, maximum=updates.MAX_RELEASE_METADATA)
        self.assertNotIn("api.github.com", read.call_args.args[0])
        fallback.assert_not_called()

    def test_legacy_release_uses_official_redirect_and_checksum_without_api(self):
        archive = "CalendarWorkflow-0.6.12-windows-x64.zip"
        checksum = f"{'b' * 64}  {archive}\n".encode()
        with patch("calendar_workflow.update_service._read_url", side_effect=[updates._transport_error("HTTP:404"), checksum]) as read, \
                patch("calendar_workflow.update_service._read_response", return_value=(b"html", self.manifest["html_url"])) as page:
            release = self._check()
        self.assertEqual(release.sha256, "b" * 64)
        page.assert_called_once_with(updates.LATEST_RELEASE_URL, maximum=updates.MAX_RELEASE_METADATA, accept="text/html")
        for call in read.call_args_list:
            self.assertNotIn("api.github.com", call.args[0])
        self.assertEqual(read.call_args_list[-1].args[0], release.checksum_url)

    def test_invalid_manifest_is_rejected_without_silent_fallback(self):
        for mutate in (
            lambda payload: payload.update(schema=True),
            lambda payload: payload.update(channel="beta"),
            lambda payload: payload.update(sha256="bad"),
            lambda payload: payload.update(tag_name="v9.9.9"),
            lambda payload: payload.update(prerelease=True),
            lambda payload: payload["assets"][0].update(browser_download_url="https://example.com/evil.zip"),
        ):
            payload = copy.deepcopy(self.manifest)
            mutate(payload)
            with self.subTest(payload=payload), \
                    patch("calendar_workflow.update_service._read_url", return_value=json.dumps(payload).encode()), \
                    patch("calendar_workflow.update_service._read_response") as fallback:
                with self.assertRaises(updates.UpdateError):
                    updates._discover_release_manifest()
                fallback.assert_not_called()

    def test_legacy_redirect_cannot_change_repository_or_version_channel(self):
        for url in (
            "https://example.com/QDxjs/calendar-workflow/releases/tag/v0.6.12",
            "https://github.com/other/repo/releases/tag/v0.6.12",
            "https://github.com/QDxjs/calendar-workflow/releases/tag/v0.6.12-beta",
            self.manifest["html_url"] + "?download=other",
        ):
            with self.subTest(url=url), \
                    patch("calendar_workflow.update_service._read_url", side_effect=updates._transport_error("HTTP:404")), \
                    patch("calendar_workflow.update_service._read_response", return_value=(b"html", url)):
                with self.assertRaises(updates.UpdateError):
                    updates._discover_release_manifest()

    def test_manual_cache_deduplicates_checks_and_recompares_current_version(self):
        with patch("calendar_workflow.update_service._read_url", return_value=json.dumps(self.manifest).encode()) as read:
            self.assertIsNotNone(self._check())
            self.assertIsNone(self._check("0.6.12"))
            self.assertIsNotNone(self._check())
        self.assertEqual(read.call_count, 1)

    def test_automatic_cache_lasts_one_day_but_manual_check_refreshes_after_one_minute(self):
        with patch("calendar_workflow.update_service._read_url", return_value=json.dumps(self.manifest).encode()) as read:
            self._check(automatic=True)
            self.clock.return_value += 61
            self._check(automatic=True)
            self.assertEqual(read.call_count, 1)
            self.assertFalse(updates.automatic_update_due(cache_path=self.cache))
            self._check()
            self.assertEqual(read.call_count, 2)
            self.clock.return_value += updates.AUTO_CHECK_INTERVAL
            self.assertTrue(updates.automatic_update_due(cache_path=self.cache))
            self._check(automatic=True)
            self.assertEqual(read.call_count, 3)

    def test_failed_checks_back_off_and_never_claim_current_version(self):
        with patch("calendar_workflow.update_service._read_url", side_effect=updates._transport_error("TLS")) as read:
            with self.assertRaisesRegex(updates.UpdateError, "证书链"):
                self._check()
            self.assertFalse(updates.automatic_update_due(cache_path=self.cache))
            with self.assertRaisesRegex(updates.UpdateError, "分钟后"):
                self._check()
            self.assertEqual(read.call_count, 1)
            self.clock.return_value += 61
            with self.assertRaises(updates.UpdateError):
                self._check()
        stored = json.loads(self.cache.read_text())
        self.assertEqual(stored["failures"], 2)
        self.assertEqual(stored["retry_at"], self.clock.return_value + 120)

    def test_server_retry_time_is_respected_without_fallback_requests(self):
        retry_at = self.clock.return_value + 600
        error = updates._transport_error("HTTP:429", json.dumps({"retry_after": "600"}))
        with patch("calendar_workflow.update_service._read_url", side_effect=error), \
                patch("calendar_workflow.update_service._read_response") as fallback:
            with self.assertRaises(updates.UpdateError):
                self._check()
        self.assertEqual(json.loads(self.cache.read_text())["retry_at"], retry_at)
        fallback.assert_not_called()

    def test_forbidden_is_not_assumed_to_be_rate_limiting(self):
        denied = updates._transport_error("HTTP:403")
        self.assertIn("拒绝访问", str(denied))
        self.assertIsNone(denied.retry_at)
        limited = updates._transport_error("HTTP:403", json.dumps({"remaining": "0", "reset": "1800000600"}))
        self.assertIn("配额", str(limited))
        self.assertEqual(limited.retry_at, 1800000600)

    def test_corrupt_or_future_dated_cache_requires_a_real_check(self):
        for content in ("{broken", "[]", json.dumps({
            "schema": 1, "checked_at": self.clock.return_value + 86400, "manifest": self.manifest,
        })):
            self.cache.write_text(content)
            with self.subTest(content=content), \
                    patch("calendar_workflow.update_service._read_url", return_value=json.dumps(self.manifest).encode()) as read:
                self.assertTrue(updates.automatic_update_due(cache_path=self.cache))
                self.assertIsNotNone(self._check())
                read.assert_called_once()

    def test_cache_write_failure_does_not_break_successful_network_result(self):
        with patch("calendar_workflow.update_service._read_url", return_value=json.dumps(self.manifest).encode()), \
                patch("calendar_workflow.update_service.os.replace", side_effect=PermissionError("read only")):
            self.assertIsNotNone(self._check())
        self.assertFalse(self.cache.exists())
        self.assertEqual(list(self.root.glob(".update-*")), [])

    def test_manifest_checksum_disagreement_stops_before_archive_download(self):
        release = updates.parse_update_manifest(self.manifest, "0.6.11")
        install = self.root / "CalendarWorkflow"
        install.mkdir()
        checksum = f"{'b' * 64}  {release.archive_name}\n".encode()
        with patch("calendar_workflow.update_service._read_url", return_value=checksum), \
                patch("calendar_workflow.update_service._download_archive") as download:
            with self.assertRaisesRegex(updates.UpdateError, "不一致"):
                updates.download_and_stage_update(release, install)
        download.assert_not_called()
        self.assertEqual(list(self.root.glob(".CalendarWorkflow.update-*")), [])


class UpdateManifestWriterTests(unittest.TestCase):
    def test_writer_checks_archive_and_does_not_overwrite_existing_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / f"CalendarWorkflow-{APP_VERSION}-windows-x64.zip"
            archive.write_bytes(b"archive fixture")
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            checksum = Path(str(archive) + ".sha256")
            checksum.write_text(f"{digest}  {archive.name}\n")
            output = root / "update.json"
            manifest = write_update_manifest(archive, output, "更新说明")
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), manifest)
            self.assertEqual(manifest["version"], APP_VERSION)
            self.assertEqual(manifest["sha256"], digest)
            with self.assertRaises(FileExistsError):
                write_update_manifest(archive, output, "other notes")
            checksum.write_text(f"{'0' * 64}  {archive.name}\n")
            with self.assertRaisesRegex(updates.UpdateError, "不匹配"):
                write_update_manifest(archive, root / "bad.json", "notes")
            self.assertFalse((root / "bad.json").exists())


if __name__ == "__main__":
    unittest.main()
