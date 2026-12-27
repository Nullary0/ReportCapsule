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
