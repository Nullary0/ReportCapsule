# Contributing

Start from `dev` and target pull requests there. Keep each change small enough to review with its regression test. The maintainer selects tested candidates for `beta` and stable changes for `main`.

From the repository root, use Python 3.11 or newer.

```sh
python3 -I tests/test_cli.py
python3 -I reportcapsule.py tests/fixtures/complete --json
```

On Windows use `py -3` in place of `python3`. The suite runs the CLI in subprocesses and modifies temporary copies. It returns a failure if tests are skipped or no tests run. Symlink tests require permission to create local links.

Use only synthetic data. Describe the affected report structure and include an expected exit code. For a new layout, document the exact producer version, add a reduced fixture and verify an unmodified synthetic report separately. See [fixture notes](tests/fixtures/README.md).

Follow the [code of conduct](CODE_OF_CONDUCT.md). Report potential vulnerabilities [privately](SECURITY.md).
