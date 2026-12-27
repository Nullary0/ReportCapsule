# ReportCapsule roadmap

Start from `dev` and run `python3 -I tests/test_cli.py`. Try the sample with `python3 -I reportcapsule.py tests/fixtures/complete --html > diagnostic.html`. The README lists the supported input and limits. The order below reflects dependencies. Version numbers beyond 0.2.0 are proposals.

## Done

- [x] **0.1.0** Inspected existing Playwright HTML reports and an optional version 1 path manifest offline. A real synthetic Playwright Test 1.60.0 report and reduced fixture exercised file and inline attachments. The 16-test suite passed on Linux and Windows, including missing files, unsafe paths, links and unknown input. [Commit](https://github.com/Nullary0/ReportCapsule/commit/f9e03489557ab54d6b161d049631de5233cb25c3) · [CI](https://github.com/Nullary0/ReportCapsule/actions/runs/52057682233)
- [x] **0.2.0** Added a standalone HTML diagnostic with numbered findings, counts and a human review notice. The 19-test suite and HTML export passed on Linux and Windows. The synthetic export opened offline in Chromium at a 320 px viewport without subresource requests. [Commit](https://github.com/Nullary0/ReportCapsule/commit/ba33539d7d5d4c1305bcdcf6c209d2804f73668d) · [CI](https://github.com/Nullary0/ReportCapsule/actions/runs/52058294544)

## In development

- [ ] **Review the 0.2.0 checkpoint.** Compare the HTML, JSON and text diagnostics on the same complete, missing and unknown samples. Confirm they agree on findings and exit status and review what the HTML omits. Capture any gaps before starting the next implementation.

## Planned

1. [ ] **Proposed 0.3.0 · Verify more Playwright layouts.** Generate a multi-file 1.60.0 report with retries, changed test ordering and a synthetic trace reference. Test the full generated report and commit a reduced fixture. Deleting the trace file must yield a missing finding with the right position, and an unsupported layout must exit 1 as unknown. Publish a small tested version and format matrix. Add another Playwright version only after repeating the fixture check against it.
2. [ ] **Proposed 0.3.0 · Improve diagnosis of missing and unsafe references.** Check whether the existing numbers are enough to locate a missing attachment in the multi-file fixture. Add fixed explanations where needed, such as “external URL” or “symlink,” without printing the input. Tests must distinguish missing from unsafe and keep filenames, URLs and tokens out of each output format.
3. [ ] **Validate macOS and the offline HTML.** Run the opt-in macOS GitHub Actions job and verify the actual regression and export steps and test count before listing macOS as verified. Add a repeatable browser smoke check against synthetic HTML for no network requests, readable content at narrow widths and 200% zoom, sensible heading order, and clear status text without color. Keep browser tooling outside the runtime.
4. [ ] **Evaluate a machine-readable export manifest.** First check whether the existing `--json` output meets the need. If a separate manifest is useful, define a versioned allowlist of numbered findings, counts and omission statuses. Verify the output against the checked references and assert it contains no source paths or payloads. A checksum may cover the emitted diagnostic bytes and detect a changed export. Verifying attachment bytes would require reading them and falls outside this proposal.
5. [ ] **Document an opt-in CI example.** After the supported layout and export rules are clear, show a workflow using a synthetic report. Run preflight after the test step, preserve failures and retain only generated diagnostics when the owner opts in. Check the artifact listing and confirm that a missing reference does not become a passing job. Require owner review before sharing an artifact.
6. [ ] **Evaluate CLI packaging.** Keep the single-file command available. Add packaging only if installation or invocation poses a recurring problem. A candidate package must install into a clean environment with zero runtime dependencies and match the source script’s default output, export flags and exit codes.

## Deferred / out of scope

- [ ] Standalone JSON reporter, blob and custom reporter formats need their own documented layouts and real fixtures before support can be considered.
- [ ] A replayable Playwright report bundle would need a different review model. The current diagnostic omits viewer code and raw attachments, including traces, screenshots, videos and network data.
- [ ] Secret detection, redaction and automatic sharing are outside the project. A passing check covers supported local references. Review the diagnostic before sharing, since counts and positions may still be sensitive.
