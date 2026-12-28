"""Offline attachment checks for an existing Playwright HTML report."""

import argparse
import base64
from collections import Counter
from html import escape
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
import stat
import struct
import zipfile
import zlib

VERSION = "0.4.0"
MIB = 1024 * 1024
MAX_ATTACHMENTS = 5000
TEMPLATE_ID = "playwrightReportBase64"
TEMPLATE_OPEN = f'<template id="{TEMPLATE_ID}">'
ZIP_PREFIX = "data:application/zip;base64,"
RESERVED = re.compile(r"(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(\..*)?", re.I)


def require(condition):
    if not condition:
        raise ValueError("Unsupported report structure")


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)


def linked(info):
    return (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


UNSAFE_REASONS = {
    "invalid_relative_path": "unsupported relative path",
    "url_reference": "URL reference",
    "reserved_name": "reserved Windows filename",
    "filesystem_link": "symbolic link or reparse point",
    "not_directory": "parent component is not a directory",
    "not_regular_file": "target is not a regular file",
    "multiple_links": "file has multiple hard links",
}


def file_status(root, path):
    """Check each component before descending. Never open an attachment."""
    if not isinstance(path, str) or not path or len(path) > 240:
        return "unsafe", "invalid_relative_path"
    if re.match(r"[A-Za-z][A-Za-z0-9+.-]*://", path):
        return "unsafe", "url_reference"
    parts = path.split("/")
    for part in parts:
        if RESERVED.fullmatch(part):
            return "unsafe", "reserved_name"
        if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", part) or part.endswith("."):
            return "unsafe", "invalid_relative_path"
    current = root
    try:
        for i, part in enumerate(parts):
            current = current / part
            info = current.lstat()
            if linked(info):
                return "unsafe", "filesystem_link"
            if i < len(parts) - 1 and not stat.S_ISDIR(info.st_mode):
                return "unsafe", "not_directory"
        if not stat.S_ISREG(info.st_mode):
            return "unsafe", "not_regular_file"
        if info.st_nlink != 1:
            return "unsafe", "multiple_links"
        return "present", None
    except FileNotFoundError:
        return "missing", None
    except OSError:
        return "unknown", None


class InputTooLarge(ValueError):
    """The input file exceeds the preflight read limit."""


def read_limited(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise InputTooLarge
    return raw


def attachments(file):
    """Index by test ID because Playwright sorts the summary separately."""
    tests = file["tests"]
    require(isinstance(tests, list))
    index = {}
    for test in tests:
        key = test["testId"]
        require(isinstance(key, str) and key and key not in index)
        require(isinstance(test["results"], list))
        index[key] = []
        for result in test["results"]:
            items = result["attachments"]
            require(isinstance(items, list))
            index[key].append(items)
    return index


def report_paths(archive):
    summary = decode(archive.read("report.json"))
    require(isinstance(summary["files"], list))
    expected = {"report.json"}
    paths = []
    count = 0
    require(isinstance(summary["projectNames"], list))
    require(type(summary["stats"]["total"]) is int)
    for f, file in enumerate(summary["files"], 1):
        key = file["fileId"]
        require(re.fullmatch("[0-9a-f]{20}", key))
        member = key + ".json"
        require(member not in expected)
        expected.add(member)
        detail = decode(archive.read(member))
        require(detail["fileId"] == key)
        short, full = attachments(file), attachments(detail)
        require(short.keys() == full.keys())
        count += len(short)
        for t, (test, results) in enumerate(short.items(), 1):
            pairs = zip(results, full[test], strict=True)
            for r, (refs, items) in enumerate(pairs, 1):
                for a, (ref, item) in enumerate(zip(refs, items, strict=True), 1):
                    require(isinstance(item, dict) and isinstance(ref, dict))
                    for field in ("name", "contentType"):
                        require(isinstance(item[field], str) and item[field] == ref[field])
                    require(("path" in item) == ("path" in ref))
                    require(item.get("path") == ref.get("path") and "body" not in ref)
                    if "path" in item and "body" not in item:
                        require(isinstance(item["path"], str))
                        path = item["path"]
                    elif "path" not in item and isinstance(item.get("body"), str):
                        path = None
                    else:
                        raise ValueError("Unknown attachment")
                    paths.append((path, [f, t, r, a]))
                    require(len(paths) <= MAX_ATTACHMENTS)
    require(count == summary["stats"]["total"])
    require(len(expected) == len(archive.infolist()) and expected == set(archive.namelist()))
    return paths


class ReportTemplate(HTMLParser):
    """Recognize the standalone data element emitted by the tested reporters."""

    CDATA_CONTENT_ELEMENTS = (
        "script", "style", "title", "textarea", "xmp", "iframe", "noembed",
        "noframes", "noscript",
    )
    VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())
    CONTAINERS = {"html", "head", "body"}
    INACTIVE = {"template", "svg", "math", *CDATA_CONTENT_ELEMENTS}

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.tags = []
        self.collecting = False
        self.payload = None

    def handle_starttag(self, tag, attrs):
        require(not self.collecting and len(self.tags) < 128 and tag != "plaintext")
        if (("id", TEMPLATE_ID) in attrs
                and self.INACTIVE.isdisjoint(self.tags)):
            require(all(parent in self.CONTAINERS for parent in self.tags))
            require(self.payload is None and self.get_starttag_text() == TEMPLATE_OPEN)
            self.collecting = True
        if tag not in self.VOID:
            self.tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        # HTML ignores the self-closing slash on non-void elements.
        require(tag in self.VOID and not self.collecting)
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.collecting:
            require(tag == "template" and self.payload is not None)
            self.collecting = False
        if self.tags and self.tags[-1] == tag:
            self.tags.pop()

    def handle_data(self, data):
        if self.collecting:
            require(self.payload is None and data.startswith(ZIP_PREFIX))
            self.payload = data[len(ZIP_PREFIX):]
        elif self.tags and self.tags[-1] == "script":
            # Script escape states can differ from the standard-library tokenizer.
            require("<!--" not in data)

    def handle_comment(self, data):
        require(not self.collecting)

    handle_entityref = handle_comment
    handle_charref = handle_comment
    handle_decl = handle_comment
    handle_pi = handle_comment
    unknown_decl = handle_comment


def parse_html(raw):
    # Feed a bounded document with no EOF recovery of incomplete markup.
    parser = ReportTemplate()
    parser.feed(raw.decode("utf-8"))
    require(not parser.rawdata and not parser.collecting and parser.payload is not None)
    data = base64.b64decode(parser.payload, validate=True)
    require(len(data) <= 4 * MIB)
    # Bound central directory allocation before constructing ZipInfo objects.
    require(data.count(b"PK\x01\x02") <= 512)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        require(sum(m.file_size for m in members) <= 4 * MIB)
        for m in members:
            require(m.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED))
            require(not (m.flag_bits & 1) and m.filename == m.orig_filename)
            require(not stat.S_ISLNK(m.external_attr >> 16))
        return report_paths(archive)


def parse_manifest(raw):
    obj = decode(raw)
    require(isinstance(obj, dict) and set(obj) == {"version", "attachments"})
    require(type(obj["version"]) is int and obj["version"] == 1)
    paths = obj["attachments"]
    require(isinstance(paths, list) and len(paths) <= MAX_ATTACHMENTS)
    require(all(isinstance(path, str) for path in paths))
    return [(path, None) for path in paths]


def inspect(root):
    result = {"version": VERSION, "entry": "unknown", "manifest": "unknown",
              "attachments": [], "review_required": True, "files_included": 0}
    try:
        info = root.lstat()
        if linked(info) or not stat.S_ISDIR(info.st_mode):
            result["entry"] = "unsafe"
            return result
    except FileNotFoundError:
        result["entry"] = "missing"
        return result
    except OSError:
        return result

    for source, name, limit, parse in (
        ("entry", "index.html", 8 * MIB, parse_html),
        ("manifest", "reportcapsule.json", MIB, parse_manifest),
    ):
        status, _ = file_status(root, name)
        if status == "unknown":
            result[f"{source}_reason"] = "unreadable"
        if source == "manifest" and status == "missing":
            status = "absent"
        if status == "present":
            try:
                paths = parse(read_limited(root / name, limit))
            except OSError:
                status = "unknown"
                result[f"{source}_reason"] = "unreadable"
            except InputTooLarge:
                status = "unknown"
                result[f"{source}_reason"] = "input_too_large"
            except (ValueError, TypeError, KeyError, RecursionError, zipfile.BadZipFile,
                    RuntimeError, EOFError, struct.error, zlib.error):
                status = "unknown"
                result[f"{source}_reason"] = "invalid_or_unsupported_metadata"
            else:
                status = "checked"
                for number, (path, position) in enumerate(paths, 1):
                    state, reason = ("inline", None) if path is None else file_status(root, path)
                    row = {"source": source, "number": number, "status": state}
                    if reason:
                        row["reason"] = reason
                    if position:
                        row["position"] = position
                    result["attachments"].append(row)
        result[source] = status
    return result


def passed(result):
    return (result["entry"] == "checked" and result["manifest"] in ("checked", "absent")
            and all(a["status"] in ("present", "inline") for a in result["attachments"]))


def attachment_label(row):
    label = f"{row['source']} #{row['number']}  {row['status']}"
    if "position" in row:
        f, t, r, a = row["position"]
        label += f"  (file {f}, test {t}, result {r}, attachment {a})"
    if "reason" in row:
        label += f" [{UNSAFE_REASONS[row['reason']]}]"
    return label


SOURCE_REASONS = {
    "unreadable": "could not read file",
    "input_too_large": "file exceeds the read limit",
    "invalid_or_unsupported_metadata": "invalid or unsupported metadata",
}


def source_label(result, source):
    status = result[source]
    reason = result.get(f"{source}_reason")
    return f"{status} [{SOURCE_REASONS[reason]}]" if reason else status


def render(result):
    lines = [f"ReportCapsule {VERSION} | {'PASS' if passed(result) else 'CHECK REQUIRED'}",
             f"index.html  {source_label(result, 'entry')}    "
             f"reportcapsule.json  {source_label(result, 'manifest')}"]
    lines.extend(attachment_label(row) for row in result["attachments"])
    lines.append("All source files and attachment contents omitted.")
    lines.append("Human review required before sharing. No secrets were redacted.")
    return "\n".join(lines)


def render_html(result):
    status = "PASS" if passed(result) else "CHECK REQUIRED"
    counts = Counter(row["status"] for row in result["attachments"])
    totals = " &middot; ".join(
        f"{state} {counts[state]}"
        for state in ("present", "inline", "missing", "unsafe", "unknown")
    )
    findings = "\n".join(
        f"<li>{escape(attachment_label(row))}</li>" for row in result["attachments"]
    )
    details = f"<ol>{findings}</ol>" if findings else "<p>No attachment findings.</p>"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
      content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>ReportCapsule diagnostic</title>
<style>
  :root {{ color-scheme: light dark; font-family: system-ui, sans-serif; }}
  body {{ margin: 0; line-height: 1.55; }}
  main {{ max-width: 48rem; margin: auto; padding: clamp(1rem, 4vw, 2.5rem); }}
  h1, h2 {{ line-height: 1.2; }}
  li {{ margin-block: .35em; overflow-wrap: anywhere; }}
  section {{ border-top: 1px solid currentColor; margin-top: 1.5rem; }}
</style>
</head>
<body>
<main>
<h1>ReportCapsule diagnostic</h1>
<p>Version {escape(VERSION)} &middot; <strong>{status}</strong></p>
<p><strong>Human review required before sharing.</strong> No secrets were redacted.</p>
<section>
<h2>Report files</h2>
<ul>
<li><code>index.html</code> &middot; {escape(source_label(result, "entry"))}</li>
<li><code>reportcapsule.json</code> &middot; {escape(source_label(result, "manifest"))}</li>
</ul>
</section>
<section>
<h2>Attachment findings</h2>
<p>{totals}</p>
{details}
</section>
<section>
<h2>Scope</h2>
<p>This diagnostic includes numbered findings and counts. It omits all source
files, test names, paths, and attachment contents, including screenshots and traces.</p>
<p>PASS covers supported attachment references only. Test outcomes, file integrity,
viewer behavior, and secrets are outside the check.</p>
</section>
</main>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Local Playwright HTML report folder")
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--html", action="store_true", help="Print a static HTML diagnostic")
    formats.add_argument("--json", action="store_true", help="Print numbered findings as JSON")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    result = inspect(args.folder)
    result["passed"] = passed(result)
    if args.html:
        print(render_html(result))
    else:
        print(json.dumps(result, indent=2) if args.json else render(result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
