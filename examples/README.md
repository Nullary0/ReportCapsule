# Share a numbered diagnostic from GitHub Actions

The example uses ReportCapsule's committed synthetic fixture. Start with a
disposable repository containing the files from the ReportCapsule `dev` branch,
including the script and tests. Make that branch the disposable repository's
default branch, then copy `examples/reportcapsule-diagnostic.yml` into
`.github/workflows/`. Run it from the Actions tab.
Leave **Upload the numbered HTML diagnostic** unchecked for the first run.
[Manual workflows](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

To adapt it, run your Playwright tests with the HTML reporter in the step with
`id: tests`. Keep `reportcapsule.py` from a trusted revision available at the
path used by the scan. Set `REPORT_DIR` to the generated report folder.
The scan runs after the test step succeeds or fails and skips canceled runs.
A missing or unsupported report displays **CHECK REQUIRED** and exits 1.
The example preserves both test and scanner failures.

The upload uses one exact file, `reportcapsule.html`, and retains it for one day.
Review a local export before opting in for a real report. Counts and positions
can reveal information about a run. Signed-in users with repository read
access can download the artifact. Keep Playwright's full report and raw traces
out of artifact uploads, including any upload steps already in your workflow.
[Artifact access](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) · [Playwright artifact guidance](https://playwright.dev/docs/ci-intro#properly-handling-secrets)

## Check the example

From the repository root, generate a local sample.

```sh
python3 -I reportcapsule.py tests/fixtures/complete --html > diagnostic.html
```

Use a disposable copy of the fixture for failure checks. Remove its file in
`data/` to see a numbered `missing` finding and exit 1. Replace its
`index.html` with unsupported markup to see entry status `unknown` and exit 1.

For an authorized synthetic CI trial, check that an opt-out run lists no
artifacts and an opt-in run lists exactly one artifact containing only
`reportcapsule.html`. With the missing or unknown fixture, the job should
still fail. Open the downloaded HTML offline and check that it contains no
test titles, report paths or attachment contents.
