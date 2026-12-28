# ReportCapsule

Check an existing Playwright HTML report for missing attachments before you move it. Run the check on the **copy** you intend to use. A copy of `index.html` alone can leave screenshots behind.

## Try it in a minute

Use Python 3.11 or newer. Download the [dev branch ZIP](https://github.com/Nullary0/ReportCapsule/archive/refs/heads/dev.zip), extract it and open a terminal in the folder containing `reportcapsule.py`. No packages or browsers to install.

On Linux or macOS, try the sample first.

```sh
python3 -I reportcapsule.py tests/fixtures/complete
```

On Windows, run this in PowerShell.

```powershell
py -3 -I reportcapsule.py tests/fixtures/complete
```

The sample has one file and one inline note.

```text
ReportCapsule 0.4.0 | PASS
index.html  checked    reportcapsule.json  absent
entry #1  present  (file 1, test 1, result 1, attachment 1)
entry #2  inline  (file 1, test 1, result 1, attachment 2)
All source files and attachment contents omitted.
Human review required before sharing. No secrets were redacted.
```

Replace `tests/fixtures/complete` with the folder containing your `index.html`. Run from the trusted tool directory and keep the report folder unchanged during the check.

**Review before sharing.** PASS means the supported attachment references resolved locally or had an inline body. It says nothing about test outcomes, file integrity, viewer behavior or secrets. Playwright [warns that reports and traces can contain credentials and source code](https://playwright.dev/docs/ci-intro#artifacts). Nothing is uploaded or redacted.

## Optional console command

In a Python virtual environment, run `python -m pip install .` from the extracted source.
Pip uses setuptools to build the package. The installed command has no runtime
dependencies. After installation, run it from any directory.

```sh
reportcapsule "/path/to/playwright-report" --html > diagnostic.html
```

## Save a diagnostic

Open the generated HTML in any browser. It works offline and contains a status,
attachment counts, and numbered findings. Keep the report and diagnostic in
separate files.

```sh
python3 -I reportcapsule.py "/path/to/playwright-report" --html > diagnostic.html
```

On Windows use `py -3` in place of `python3`. Choose a new destination outside
the report folder. Shell redirection can overwrite an existing file. A failing
check still writes a diagnostic and exits with status 1.

For plain text or JSON, use these commands.

```sh
python3 -I reportcapsule.py "/path/to/playwright-report" > summary.txt
python3 -I reportcapsule.py "/path/to/playwright-report" --json > summary.json
python3 -I reportcapsule.py --version
```

Each diagnostic omits names, paths, report markup, attachments and error messages. Counts and positions may still be sensitive.

Exit 0 means the checks passed. Exit 1 means something needs attention. Exit 2 indicates incorrect command syntax.

| Finding | What to do |
| --- | --- |
| `missing` | Restore the entry file or the referenced asset from the original run. Recheck the copy. |
| `unsafe` | Check for a link, special file or unsupported path. Keep external URLs and credentials out of the report. |
| `unknown` | Check the format, permissions and size limits below. No attachment list is inferred from an unreadable source. |
| `present` | A regular file exists. Its bytes were never opened as an attachment. |
| `inline` | The report includes a body. Its contents are omitted from the diagnostic. |
| `absent` | There is no optional manifest. |

Unsafe attachment findings include a fixed explanation in text and HTML. JSON
adds a `reason` field to those rows, for example `url_reference`,
`reserved_name` or `filesystem_link`. The finding still has status `unsafe`.
The explanation omits the original path and any URL or credentials.

Entry positions count from 1 in the embedded `report.json`, in the order of files, tests, results and attachments. A retry can add another result. Manifest numbers count from 1 in your list. The two sources are checked independently, so the same file can appear twice.

### Focus on problems

For a long report, add `--problems-only` to any output format.

```sh
python3 -I reportcapsule.py "/path/to/playwright-report" --problems-only
```

The scan still checks every reference. The output hides present and inline
rows, keeps original finding numbers, and reports the number hidden. JSON
calls this count `omitted_attachments`. HTML counts are for the displayed
findings. File statuses and exit codes keep their usual meaning.

## Check extra files

Optionally add `reportcapsule.json` beside `index.html`. Version 1 accepts exactly these two keys and a list of relative paths.

```json
{
  "version": 1,
  "attachments": ["data/extra.png", "trace/index.html"]
}
```

A manifest supplements the report. It cannot turn a missing or unrecognized entry into a pass. Unlisted files and viewer assets outside the attachment list remain unchecked.

## Supported input in 0.4.0

Tested with reports generated by these exact Playwright Test versions using the default HTML reporter.

| Playwright Test | Checked with |
| --- | --- |
| [1.59.1](https://www.npmjs.com/package/@playwright/test/v/1.59.1) | Two files, one binary attachment, one inline note, and removal of the binary attachment |
| [1.60.0](https://www.npmjs.com/package/@playwright/test/v/1.60.0) | Single-file and multi-file fixtures with file and inline attachments, a retry, and removal of a synthetic ZIP reference |

The [internal layout](https://github.com/microsoft/playwright/blob/v1.60.0/packages/playwright/src/reporters/html.ts) can change. The CLI checks the layout without identifying the producer version. See [fixture provenance](tests/fixtures/README.md) for how the samples were made.

- One standalone `playwrightReportBase64` data template in `index.html`, at the document level or directly within the HTML, head or body structure. Commented and inactive copies do not count. Ambiguous or unsupported markup can yield `unknown`. The embedded ZIP contains `report.json` and one JSON detail file per 20-character lowercase hexadecimal file ID. The tool compares the two attachment lists by test ID and result order. The summary must omit inline bodies and must not contain a null path. It reads no standalone JSON reporter output, blob report or trace.
- Up to 8 MiB of HTML, 4 MiB each of decoded ZIP and declared uncompressed JSON combined across members, 512 central directory signatures, and 1 MiB of optional UTF-8 manifest. ZIP members must be stored or deflated and unencrypted. Each source allows up to 5,000 references.
- Paths use forward slashes and at most 240 ASCII characters. Each component starts with a letter, digit, underscore or hyphen and may also contain internal dots. Trailing dots, Windows device names, URL syntax, dot segments, links and multiply linked files are rejected. File lookup uses local case sensitivity.
- The check never runs report scripts, opens attachment bodies from disk, follows remote URLs or builds a ZIP. It does not check arbitrary HTML links, trace viewer dependencies or whether an image will display.

The [broken attachment example](https://github.com/microsoft/playwright/issues/43771) and [trace privacy discussion](https://github.com/microsoft/playwright/issues/19992) explain the scope. ReportCapsule runs after the test job. You can use it without changing your reporter configuration.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md) · [Changes](CHANGELOG.md) · [MIT license](LICENSE)
