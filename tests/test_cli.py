"""CLI regression tests. All changes happen in disposable fixture copies."""

import base64
import io
import json
from html.parser import HTMLParser
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "reportcapsule.py"
FIXTURE = HERE / "fixtures" / "complete"
MARKER = b'<template id="playwrightReportBase64">data:application/zip;base64,'


class Preflight(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "report"
        shutil.copytree(FIXTURE, self.root)
        self.index = self.root / "index.html"
        self.data = self.root / "data"
        self.asset = next(self.data.iterdir())
        self.manifest = self.root / "reportcapsule.json"

    def run_cli(self, code, *options):
        proc = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), str(self.root), *options],
            text=True, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        self.assertEqual(proc.stderr, "")
        self.assertNotIn("PRIVATE", proc.stdout)
        self.assertNotIn(self.asset.name, proc.stdout)
        return proc.stdout

    def check(self, code=1):
        output = json.loads(self.run_cli(code, "--json"))
        self.assertEqual(output["passed"], code == 0)
        self.assertTrue(output["review_required"])
        self.assertEqual(output["files_included"], 0)
        return output

    def manifest_paths(self, paths):
        self.manifest.write_text(json.dumps({"version": 1, "attachments": paths}))

    def unpack(self):
        raw = self.index.read_bytes().split(MARKER)[1].split(b"<")[0]
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(raw))) as archive:
            return {k: json.loads(archive.read(k)) for k in archive.namelist()}

    def repack(self, files):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, obj in files.items():
                archive.writestr(name, json.dumps(obj))
        self.index.write_bytes(MARKER + base64.b64encode(stream.getvalue()) + b"</template>")

    def test_complete(self):
        result = self.check(0)
        self.assertEqual(result["manifest"], "absent")
        self.assertEqual([a["status"] for a in result["attachments"]], ["present", "inline"])
        self.assertEqual(result["attachments"][1]["position"], [1, 1, 1, 2])
        self.assertIn("Human review required", self.run_cli(0))

    def test_html_complete_is_static(self):
        html = self.run_cli(0, "--html")
        self.assertTrue(html.startswith("<!doctype html>"))
        self.assertIn("<strong>PASS</strong>", html)
        self.assertIn("present 1", html)
        self.assertIn("inline 1", html)
        self.assertIn("Human review required", html)
        self.assertIn("file 1, test 1, result 1, attachment 2", html)
        self.assertIn("default-src 'none'", html)

        class StaticMarkup(HTMLParser):
            def handle_starttag(parser, tag, attrs):
                self.assertNotIn(tag, {"script", "iframe", "object", "img", "link", "a"})
                for attr, _ in attrs:
                    self.assertFalse(attr.startswith("on") or attr in {"src", "href"})

        StaticMarkup().feed(html)

    def test_html_escapes_summary(self):
        render_html = runpy.run_path(str(SCRIPT))["render_html"]
        value = '<img src="example" onerror="alert(1)">&'
        result = {"entry": value, "manifest": "absent", "attachments": []}
        html = render_html(result)
        self.assertNotIn(value, html)
        self.assertIn("&lt;img src=&quot;example&quot;", html)
        self.assertIn("&gt;&amp;", html)

    def test_html_preserves_failed_status(self):
        self.asset.unlink()
        html = self.run_cli(1, "--html")
        self.assertIn("<strong>CHECK REQUIRED</strong>", html)
        self.assertIn("missing 1", html)
        self.assertIn("entry #1  missing", html)
        self.index.unlink()
        html = self.run_cli(1, "--html")
        self.assertIn("<code>index.html</code> &middot; missing", html)
        self.index.write_text("PRIVATE")
        html = self.run_cli(1, "--html")
        self.assertIn("<code>index.html</code> &middot; unknown", html)
        self.assertNotIn("<strong>PASS</strong>", html)

    def test_problems_only_keeps_number_and_exit_status(self):
        self.asset.unlink()
        self.manifest_paths(["../PRIVATE", "data/" + self.asset.name])
        full = self.check()
        filtered = json.loads(self.run_cli(1, "--problems-only", "--json"))
        self.assertEqual(filtered["attachments"], [full["attachments"][i] for i in (0, 2, 3)])
        self.assertEqual(filtered["omitted_attachments"], 1)
        self.assertEqual(filtered["entry"], full["entry"])
        self.assertFalse(filtered["passed"])
        for fmt in ((), ("--html",)):
            output = self.run_cli(1, "--problems-only", *fmt)
            self.assertIn("CHECK REQUIRED", output)
            self.assertIn("Present or inline findings hidden: 1.", output)
            self.assertIn("manifest #2  missing", output)
            self.assertNotIn("entry #2", output)

    def test_problems_only_preserves_complete_and_unknown_status(self):
        checked = json.loads(self.run_cli(0, "--json", "--problems-only"))
        self.assertEqual(checked["attachments"], [])
        self.assertEqual(checked["omitted_attachments"], 2)
        self.assertTrue(checked["passed"])
        self.index.write_text("<p>unsupported</p>")
        unknown = json.loads(self.run_cli(1, "--json", "--problems-only"))
        self.assertEqual(unknown["attachments"], [])
        self.assertEqual(unknown["omitted_attachments"], 0)
        self.assertEqual(unknown["entry"], "unknown")
        self.assertFalse(unknown["passed"])

    def test_missing_entry_even_with_manifest(self):
        self.index.unlink()
        self.manifest_paths(["data/" + self.asset.name])
        result = self.check()
        self.assertEqual(result["entry"], "missing")
        self.assertEqual(result["manifest"], "checked")

    def test_missing_attachment(self):
        self.asset.unlink()
        self.assertIn("entry #1  missing", self.run_cli(1))

    def test_additional_manifest(self):
        self.manifest_paths(["PRIVATE.bin", "data/" + self.asset.name])
        rows = self.check()["attachments"]
        self.assertEqual(rows[2], {"source": "manifest", "number": 1, "status": "missing"})
        (self.root / "PRIVATE.bin").write_bytes(b"PRIVATE")
        self.check(0)

    def test_inactive_report_templates(self):
        template = MARKER + self.index.read_bytes().split(MARKER, 1)[1].split(b"</template>", 1)[0]
        template += b"</template>"
        wrappers = {
            "comment": (b"<!--", b"-->"),
            "unterminated comment": (b"<!--", b""),
            "script": (b"<script>", b"</script>"),
            "attribute": (b"<div data-example='", b"'></div>"),
            "textarea": (b"<textarea>", b"</textarea>"),
            "noscript": (b"<noscript>", b"</noscript>"),
            "nested template": (b"<template>", b"</template>"),
        }
        for name, (before, after) in wrappers.items():
            with self.subTest(name=name):
                self.index.write_bytes(before + template + after)
                output = self.check()
                self.assertEqual(output["entry"], "unknown")
                self.assertEqual(output["attachments"], [])

    def test_active_template_with_inactive_decoys(self):
        original = self.index.read_bytes()
        self.index.write_bytes(b"<!--" + original + b"--><script>" + original + b"</script>" + original)
        self.assertEqual(self.check(0)["entry"], "checked")

    def test_duplicate_active_template(self):
        original = self.index.read_bytes()
        for copy in (original, b"<div>" + original + b"</div>"):
            self.index.write_bytes(original + copy)
            self.assertEqual(self.check()["entry"], "unknown")

    def test_unknown_html(self):
        for markup in [b"<script>PRIVATE</script>", MARKER + b"bad</template>",
                       self.index.read_bytes() * 2, MARKER + b"eA==</template>"]:
            self.index.write_bytes(markup)
            self.assertEqual(self.check()["entry"], "unknown")

    def test_malformed_manifest(self):
        for raw in ['{"version":2,"attachments":[]}', "[]", "{",
                    '{"version":1,"version":1,"attachments":[]}',
                    '{"version":1,"attachments":[null]}']:
            self.manifest.write_text(raw)
            self.assertEqual(self.check()["manifest"], "unknown")

    def test_unsafe_paths(self):
        paths = ["../PRIVATE", "data/../../PRIVATE", "/etc/passwd", "C:/file",
                 r"\\host\file", "a\\b", "file:///PRIVATE", "https://example.invalid",
                 "a/%2e%2e/b", "data//file", "./a", "CON.txt", "a:stream",
                 ".env", "a.", "q?token=PRIVATE", "a\x00b", "a#frag", "a" * 241]
        self.manifest_paths(paths)
        rows = self.check()["attachments"][2:]
        self.assertEqual([a["status"] for a in rows], ["unsafe"] * len(paths))

    def test_unsafe_report_path(self):
        files = self.unpack()
        for obj in files.values():
            file = obj["files"][0] if "files" in obj else obj
            file["tests"][0]["results"][0]["attachments"][0]["path"] = "../PRIVATE"
        self.repack(files)
        self.assertEqual(self.check()["attachments"][0]["status"], "unsafe")

    def test_summary_disagrees_with_detail(self):
        files = self.unpack()
        files["report.json"]["files"][0]["tests"][0]["results"][0]["attachments"] = []
        self.repack(files)
        self.assertEqual(self.check()["entry"], "unknown")

    def test_unknown_summary_attachment_shape(self):
        original = self.index.read_bytes()
        for field in ({"path": None}, {"body": "PRIVATE"}):
            self.index.write_bytes(original)
            files = self.unpack()
            summary = files["report.json"]["files"][0]["tests"][0]["results"][0]["attachments"][1]
            summary.update(field)
            self.repack(files)
            result = self.check()
            self.assertEqual(result["entry"], "unknown")
            self.assertEqual(result["attachments"], [])

    def test_playwright_1_59_1_layout(self):
        source = HERE / "fixtures" / "playwright-1.59.1" / "index.html"
        shutil.copyfile(source, self.index)
        expected = [
            {"source": "entry", "number": 1, "status": "present", "position": [1, 1, 1, 1]},
            {"source": "entry", "number": 2, "status": "inline", "position": [2, 1, 1, 1]},
        ]
        self.assertEqual(self.check(0)["attachments"], expected)
        self.asset.unlink()
        expected[0]["status"] = "missing"
        self.assertEqual(self.check()["attachments"], expected)

    def test_real_multi_file_retry_layout(self):
        source = HERE / "fixtures" / "multi-retry" / "index.html"
        shutil.copyfile(source, self.index)
        names = [
            "292c550676b83587307f6f644093298f98c5e682.zip",
            "017e347e6cf7421e12e850da7aebb24d8a2fdfcf.md",
            "b411bccbe525b0684474df1608b501a55608d492.bin",
        ]
        for name in names:
            (self.data / name).write_bytes(b"synthetic placeholder")
        positions = [[1, 1, 1, 1], [1, 1, 1, 2], [1, 1, 2, 1], [1, 2, 1, 1], [2, 1, 1, 1]]
        states = ["present", "present", "inline", "inline", "present"]
        rows = self.check(0)["attachments"]
        self.assertEqual([row["position"] for row in rows], positions)
        self.assertEqual([row["status"] for row in rows], states)
        (self.data / names[0]).unlink()
        states[0] = "missing"
        rows = self.check()["attachments"]
        self.assertEqual([row["status"] for row in rows], states)
        self.assertEqual([row["position"] for row in rows], positions)
        text = self.run_cli(1)
        html = self.run_cli(1, "--html")
        self.assertIn("entry #1  missing", text)
        self.assertIn("missing 1", html)
        self.assertIn("present 2", html)
        self.assertIn("inline 2", html)
        self.assertIn("entry #1  missing", html)
        for name in names:
            for output in (text, html, json.dumps(rows)):
                self.assertNotIn(name, output)

    def test_undeclared_zip_member(self):
        files = self.unpack()
        files["../PRIVATE"] = "PRIVATE"
        self.repack(files)
        self.assertEqual(self.check()["entry"], "unknown")
        self.assertFalse((self.root.parent / "PRIVATE").exists())

    def test_unexpected_zip_directory_member(self):
        files = self.unpack()
        files["unexpected/"] = None
        self.repack(files)
        self.assertEqual(self.check()["entry"], "unknown")

    def test_attachment_reasons_agree_across_formats(self):
        self.manifest_paths(["PRIVATE.bin", "../PRIVATE",
                             "https://example.invalid/PRIVATE?token=secret", "cOn.txt"])
        cases = [
            ("missing", None, ""),
            ("unsafe", "invalid_relative_path", " [unsupported relative path]"),
            ("unsafe", "url_reference", " [URL reference]"),
            ("unsafe", "reserved_name", " [reserved Windows filename]"),
        ]
        structured = self.check()["attachments"][2:]
        plain = self.run_cli(1)
        html = self.run_cli(1, "--html")
        for number, ((status, reason, detail), row) in enumerate(zip(cases, structured, strict=True), 1):
            self.assertEqual(row["status"], status)
            self.assertEqual(row.get("reason"), reason)
            label = f"manifest #{number}  {status}{detail}"
            self.assertIn(label, plain)
            self.assertIn(f"<li>{label}</li>", html)
        for output in (plain, html, json.dumps(structured)):
            for marker in ("example.invalid", "token=secret", "cOn.txt", "PRIVATE"):
                self.assertNotIn(marker, output)

    def test_mixed_case_windows_device_names(self):
        self.manifest_paths(["data/cOn.txt", "nUl.log"])
        rows = self.check()["attachments"][2:]
        self.assertEqual([row["status"] for row in rows], ["unsafe", "unsafe"])

    def test_inflated_metadata_limit(self):
        files = self.unpack()
        files["report.json"]["extra"] = "x" * (4 * 1024 * 1024)
        self.repack(files)
        self.assertEqual(self.check()["entry"], "unknown")

    def test_raw_content_never_printed(self):
        files = self.unpack()
        detail = next(obj for obj in files.values() if "tests" in obj)
        detail["tests"][0]["results"][0]["attachments"][1]["body"] = "<script>PRIVATE</script>"
        for obj in files.values():
            file = obj["files"][0] if "files" in obj else obj
            file["tests"][0]["title"] = "PRIVATE_TEST_TITLE"
        self.repack(files)
        self.asset.write_bytes(b"PRIVATE")
        self.index.write_bytes(b"<script>throw 'PRIVATE'</script>" + self.index.read_bytes())
        self.check(0)
        self.run_cli(0)
        self.assertNotIn("<script", self.run_cli(0, "--html"))
        self.manifest_paths(["PRIVATE\u003cimg\u003e"])
        self.assertIn("manifest #1  unsafe", self.run_cli(1, "--html"))

    def test_hardlink(self):
        (self.root.parent / "other").hardlink_to(self.asset)
        self.assertEqual(self.check()["attachments"][0]["status"], "unsafe")

    def symlink(self, path, target):
        try:
            path.symlink_to(target, target_is_directory=target.is_dir())
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows symlink privilege unavailable")
            raise

    def test_symlink_directory(self):
        outside = self.data.rename(self.root.parent / "outside")
        self.symlink(self.data, outside)
        row = self.check()["attachments"][0]
        self.assertEqual((row["status"], row["reason"]), ("unsafe", "filesystem_link"))
        self.assertIn("[symbolic link or reparse point]", self.run_cli(1))
        self.assertIn("[symbolic link or reparse point]", self.run_cli(1, "--html"))

    def test_symlink_entry(self):
        outside = self.index.rename(self.root.parent / "outside")
        self.symlink(self.index, outside)
        self.assertEqual(self.check()["entry"], "unsafe")

    def test_unknown_archive_structure(self):
        self.repack({"report.json": {"version": 999}})
        self.assertEqual(self.check()["entry"], "unknown")


if __name__ == "__main__":
    result = unittest.main(verbosity=2, exit=False).result
    if not result.testsRun or not result.wasSuccessful() or result.skipped:
        sys.exit(1)
