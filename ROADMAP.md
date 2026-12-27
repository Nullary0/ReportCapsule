# ReportCapsule roadmap

Start from `dev` and run `python3 -I tests/test_cli.py`. Try the sample with `python3 -I reportcapsule.py tests/fixtures/complete --html > diagnostic.html`. The README lists the supported input and limits. The order below reflects dependencies. Version numbers beyond 0.3.2 are proposals.

## Done

- [x] **0.1.0** Inspected existing Playwright HTML reports and an optional version 1 path manifest offline. A real synthetic Playwright Test 1.60.0 report and reduced fixture exercised file and inline attachments. The 16-test suite passed on Linux and Windows, including missing files, unsafe paths, links and unknown input. [Commit](https://github.com/Nullary0/ReportCapsule/commit/f9e03489557ab54d6b161d049631de5233cb25c3) · [CI](https://github.com/Nullary0/ReportCapsule/actions/runs/52057682233)
- [x] **0.2.0** Added a standalone HTML diagnostic with numbered findings, counts and a human review notice. The 19-test suite and HTML export passed on Linux and Windows. The synthetic export opened offline in Chromium at a 320 px viewport without subresource requests. [Commit](https://github.com/Nullary0/ReportCapsule/commit/ba33539d7d5d4c1305bcdcf6c209d2804f73668d) · [CI](https://github.com/Nullary0/ReportCapsule/actions/runs/52058294544)

- [x] **0.3.0** Added optional CLI packaging. A wheel installed offline in a clean environment outside the checkout, with no runtime dependencies. The installed command matched the source script in text, JSON and HTML for complete, missing and unknown inputs.

- [x] **0.3.1** Reject unsupported inline summary attachment shapes. Checked an actual synthetic Playwright Test 1.60.0 multi-file report with one retry. A reduced fixture checks five references in summary order and exact positions after removing a synthetic ZIP placeholder.

- [x] Verified default HTML reports from Playwright Test 1.59.1 alongside 1.60.0. A two-file run checked one binary reference and one inline note. Removing the binary produced exit 1 at the same numbered position. The README records the tested versions.

- [x] **0.3.2** Fixed the false pass from comment-only report metadata. Regression tests cover inactive decoys and ambiguous active copies. The original synthetic reports from Playwright Test 1.59.1 and 1.60.0 still pass attachment inspection.

## In development

- [ ] **Review the 0.2.0 checkpoint.** Compare the HTML, JSON and text diagnostics on the same complete, missing and unknown samples. Confirm they agree on findings and exit status and review what the HTML omits. Capture any gaps before starting the next implementation.

## Planned

1. [ ] **Verify more Playwright layouts.** The multi-file 1.60.0 retry fixture is covered in 0.3.1. Maintain the tested version matrix in the README and extend it only with generated fixtures; do not claim trace viewer validation from a synthetic ZIP reference. Add another Playwright version only after repeating the fixture check against it.
2. [ ] **Improve diagnosis of missing and unsafe references.** Check whether the existing numbers are enough to locate a missing attachment in the multi-file fixture. Add fixed explanations where needed, such as “external URL” or “symlink,” without printing the input. Tests must distinguish missing from unsafe and keep filenames, URLs and tokens out of each output format.
3. [ ] **Validate macOS and the offline HTML.** Run the opt-in macOS GitHub Actions job and verify the actual regression and export steps and test count before listing macOS as verified. Add a repeatable browser smoke check against synthetic HTML for no network requests, readable content at narrow widths and 200% zoom, sensible heading order, and clear status text without color. Keep browser tooling outside the runtime.
4. [ ] **Evaluate a machine-readable export manifest.** First check whether the existing `--json` output meets the need. If a separate manifest is useful, define a versioned allowlist of numbered findings, counts and omission statuses. Verify the output against the checked references and assert it contains no source paths or payloads. A checksum may cover the emitted diagnostic bytes and detect a changed export. Verifying attachment bytes would require reading them and falls outside this proposal.
5. [ ] **Document an opt-in CI example.** The [copyable synthetic workflow](examples/README.md) is documented. A hosted synthetic trial is still pending. Run preflight after the test step, preserve failures and retain only generated diagnostics when the owner opts in. Check the artifact listing and confirm that a missing reference does not become a passing job. Require owner review before sharing an artifact.

## Research / validation backlog

Use real public synthetic reports, official Playwright documentation, and explicit data-omission notes. Record build/drop decisions before broadening support.

- [ ] **Report format compatibility.** Generate small Playwright HTML reports across supported versions, multiple test files, retries, shards, inline assets, relative attachments and trace references. Verify actual schema/ZIP markers and unknown version behavior; support only reproducible formats.
- [ ] **Missing attachments and useful diagnostics.** Reproduce the broken standalone-report issue with real fixture files removed or moved. Test whether numbered findings are enough to locate a problem without exposing names/paths. Add constrained locating guidance only if it preserves privacy.
- [ ] **Comparison with existing reporters/sanitizers.** Compare native HTML report, Playwright-reborn, Monocart, trace scrubbers and portable report packages. Choose a narrow preflight gap for existing reports rather than reinventing reporter output or claiming comprehensive privacy redaction.
- [ ] **Safe artifact manifest and evidence completeness.** Evaluate hashing allowlisted metadata without opening raw attachments; inspect zip bombs, path traversal, symlink handling, duplicate paths and size caps. Build only a bounded manifest that explicitly distinguishes omitted, unchecked and missing files; do not certify assets are safe to share.
- [ ] **Portable summary UX.** Test the current self-contained HTML diagnostic with tiny screens, keyboard and screen readers; compare text/JSON versus HTML for a QA recipient. Keep output non-executable and private by default. Add no raw traces, DOM snapshots, credentials or screenshots automatically.
- [ ] **CI integration and real-world demand.** Pilot an opt-in local workflow that audits a synthetic report and attaches only the reviewed diagnostic. Review actual user requests and support cost before adding provider-specific exporters or an installed CLI.

### Research findings — 27 Dec 2026: opt-in CI diagnostic sharing

**Decision: document an optional GitHub Actions example before considering a dedicated Action.** The Playwright default example uploads the entire report directory, which can retain sensitive source, traces, and tokens. Existing reporters and redactors solve related but different problems. ReportCapsule's role is to preflight an existing report and create a narrow numbered diagnostic, not certify redaction or publish raw artifacts.

A trusted workflow can run the scanner after tests finish (including failure, excluding cancellation), preserve its exit status, and write exactly one HTML diagnostic into runner temporary storage. An explicitly opted-in step uploads only that file with short retention and a missing-file error; no default uploads. Inspect real diagnostics before enabling public artifact sharing: counts and positions can themselves be sensitive. No automatic trace, screenshot, or source upload.

Acceptance: with a pinned synthetic Playwright report fixture, off means zero uploaded assets; on means only the diagnostic. Complete input exits 0. Missing attachment and unknown entrypoint exit 1 without concealing the failed job. A synthetic source-only marker must not appear in the report. Verify offline rendering. Do not promise this recipe has been run until actual CI evidence exists.

Sources: [Playwright CI](https://playwright.dev/docs/ci), [Playwright artifact guidance](https://playwright.dev/docs/ci-intro#properly-handling-secrets), [GitHub expressions](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions), [upload-artifact](https://github.com/actions/upload-artifact#usage), [artifact access](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts), [Monocart](https://github.com/cenfun/monocart-reporter), [pw-sanitizer](https://github.com/4M01/pw-sanitizer).

## Deferred / out of scope

- [ ] Standalone JSON reporter, blob and custom reporter formats need their own documented layouts and real fixtures before support can be considered.
- [ ] A replayable Playwright report bundle would need a different review model. The current diagnostic omits viewer code and raw attachments, including traces, screenshots, videos and network data.
- [ ] Secret detection, redaction and automatic sharing are outside the project. A passing check covers supported local references. Review the diagnostic before sharing, since counts and positions may still be sensitive.
