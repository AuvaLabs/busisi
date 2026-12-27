import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

for (const script of ['verify-live.mjs', 'deploy-publication.mjs']) {
  test(`${script} refuses unapproved Cloudflare usage`, () => {
    const result = spawnSync(
      process.execPath,
      [fileURLToPath(new URL(`../scripts/${script}`, import.meta.url))],
      { encoding: 'utf8', timeout: 2000, env: { ...process.env, BUSISI_ORIGIN: 'http://127.0.0.1:1' } },
    );
    assert.equal(result.status, 2);
    assert.match(result.stderr, /explicit approval/i);
  });
}
