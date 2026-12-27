# Fixture provenance

The complete fixture comes from a browser-free run of `@playwright/test@1.60.0` using this synthetic `sample.spec.js`.

```js
const { test } = require('@playwright/test');
test('sample', async ({}, info) => {
  await info.attach('example', {body: Buffer.from('example'), contentType: 'application/octet-stream'});
  await info.attach('note', {body: 'example', contentType: 'text/plain'});
});
```

To reproduce the full report in a disposable npm project, install that exact version, set `PLAYWRIGHT_HTML_OPEN=never` and run `npx playwright test sample.spec.js --reporter=html`. Point the CLI at `playwright-report`. Expect one present and one inline reference. No browser binaries are needed.

The committed fixture retains the data template and the seven-byte example attachment. The HTML viewer, host metadata, timestamps in JSON and steps were removed before repacking the JSON members. This sample is for inspection only. The tests generate missing, unsafe and unknown variants in temporary directories.


## Multi-file retry fixture

The reduced `multi-retry/index.html` retains the attachment metadata and test
IDs from another browser-free `@playwright/test@1.60.0` run. It used two
specs with three tests, one retry and one worker. The flaky test attached a
synthetic ZIP reference, failed on attempt 0, and attached a text note on
attempt 1. The passing tests attached a note and a binary reference. Playwright
also attached its generated error-context Markdown reference. The summary
sorts the flaky test before the first passing test; the detail preserves
source order.

The full report checked five references: present, present, inline, inline,
present. Only attachment paths, names, types, test IDs, result ordering,
file IDs, project names and total test count are retained. The test creates
dummy files for the three references. No raw attachments or viewer code are
copied into this fixture; the dummy ZIP is not a trace file.
