"""Run the actual Windows HTTPS transport against a local HTTP fixture."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
from unittest.mock import patch

from calendar_workflow.update_service import UpdateError, UpdateProgress, _download_with_windows


METADATA = b'{"tag_name":"v0.6.11","draft":false,"prerelease":false}'
ARCHIVE = bytes(range(256)) * 1024


class UpdateRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/limited":
            self.send_response(429)
            self.send_header("Retry-After", "120")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path == "/forbidden":
            self.send_response(403)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/metadata")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        payload = ARCHIVE if self.path == "/archive" else METADATA
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        if self.path != "/unknown-length":
            self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        try:
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def log_message(self, format, *args):
        pass


@unittest.skipUnless(os.name == "nt" and shutil.which("powershell.exe"), "Windows PowerShell is required")
class UpdateTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), UpdateRequestHandler)
        cls.server.daemon_threads = True
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def _download(self, route, destination, *, maximum=1024 * 1024, progress=None):
        with patch.dict(os.environ, {
            "HTTPS_PROXY": "http://127.0.0.1:9",
            "ALL_PROXY": "http://127.0.0.1:9",
            "NO_PROXY": "127.0.0.1,localhost",
        }):
            return _download_with_windows(
                self.base_url + route, destination, maximum=maximum, timeout=5,
                accept="application/octet-stream", progress=progress,
            )

    def test_metadata_returns_complete_state_after_successful_request(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "metadata.bin"
            result = self._download("/metadata", destination)
            self.assertEqual(result, (self.base_url + "/metadata", len(METADATA), len(METADATA)))
            self.assertEqual(destination.read_bytes(), METADATA)

    def test_archive_reports_progress_and_returns_complete_bytes(self):
        progress = []
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "archive.bin"
            result = self._download("/archive", destination, progress=progress.append)
            self.assertEqual(result, (self.base_url + "/archive", len(ARCHIVE), len(ARCHIVE)))
            self.assertEqual(destination.read_bytes(), ARCHIVE)
        self.assertGreater(len(progress), 1)
        self.assertEqual(progress[-1], UpdateProgress(len(ARCHIVE), len(ARCHIVE)))
        self.assertEqual([item.received for item in progress], sorted(item.received for item in progress))

    def test_unknown_content_length_still_reports_success(self):
        progress = []
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "response.bin"
            result = self._download("/unknown-length", destination, progress=progress.append)
            self.assertEqual(result, (self.base_url + "/unknown-length", len(METADATA), None))
            self.assertEqual(destination.read_bytes(), METADATA)
        self.assertEqual(progress[-1], UpdateProgress(len(METADATA), None))

    def test_redirect_returns_final_response_url(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "response.bin"
            result = self._download("/redirect", destination)
            self.assertEqual(result[0], self.base_url + "/metadata")
            self.assertEqual(destination.read_bytes(), METADATA)

    def test_http_error_remains_an_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "response.bin"
            with self.assertRaises(UpdateError) as error:
                self._download("/forbidden", destination)
            self.assertEqual(error.exception.http_status, 403)
            self.assertIn("拒绝访问", str(error.exception))
            self.assertFalse(destination.exists())

    def test_real_http_retry_header_is_preserved_for_backoff(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "response.bin"
            with patch("calendar_workflow.update_service.time.time", return_value=1800000000), \
                    self.assertRaises(UpdateError) as error:
                self._download("/limited", destination)
            self.assertEqual(error.exception.http_status, 429)
            self.assertEqual(error.exception.retry_at, 1800000120)
            self.assertFalse(destination.exists())

    def test_known_and_unknown_length_responses_enforce_size_limit(self):
        for route in ("/metadata", "/unknown-length"):
            with self.subTest(route=route), tempfile.TemporaryDirectory() as temporary:
                destination = Path(temporary) / "response.bin"
                with self.assertRaisesRegex(UpdateError, "超过允许大小"):
                    self._download(route, destination, maximum=1)


if __name__ == "__main__":
    unittest.main()
