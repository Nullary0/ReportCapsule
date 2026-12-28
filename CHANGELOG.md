# Changelog

## Unreleased

- Explain unknown entrypoint and manifest findings with fixed reasons while omitting source content and parser error details.

## 0.4.0 (dev prototype)

- Explain unsafe attachment findings with fixed wording in text and HTML and an optional JSON reason code. Statuses and exit codes retain their previous meaning.

## 0.3.2 (dev prototype)

- Require a standalone Playwright metadata template. A report with metadata only in an HTML comment or other inactive context now returns `unknown`. Reject ambiguous active copies. [Issue #1](https://github.com/Nullary0/ReportCapsule/issues/1)

## 0.3.1 (dev prototype)

- Reject inconsistent inline attachment records in the summary instead of reporting PASS.
- Verify a multi-file report with a retry, reordered summary tests and missing ZIP reference.

## 0.3.0 (dev prototype)

- Add an optional `reportcapsule` console command with no runtime dependencies.
- Cover unexpected ZIP directory members and mixed-case Windows device names.

## 0.2.0 (dev prototype)

- Export a standalone HTML diagnostic to stdout with numbered findings, counts and the review notice.
- Keep the text and JSON formats and their existing exit codes.
- Run Linux and Windows CI on pushes and pull requests. macOS is available on demand.

## 0.1.0 (dev prototype)

- Check an existing Playwright HTML report and an optional attachment manifest offline.
- Report missing and unsupported references by position in plain text or JSON.
- Exercise the CLI with a reduced Playwright 1.60.0 fixture and damaged copies.
