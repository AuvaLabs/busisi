import assert from 'node:assert/strict';
import test from 'node:test';

import { fetchWithTransportRetry, hasSafeFacilityRegistryState } from '../scripts/verify-live-contract.mjs';

test('accepts every reader-safe facility registry heading', () => {
  for (const heading of [
    'DepEd school list is temporarily under maintenance',
    'Official school list is currently blocked',
    'The official school list needs checking',
    'The school list passed, but links still need review',
    'The school-link review did not pass',
    'The checked school links are ready to publish',
    'The checked school links are published',
  ]) {
    assert.equal(hasSafeFacilityRegistryState(`<h2>${heading}</h2>`), true, heading);
  }
});

test('rejects a page without a recognized facility registry state', () => {
  assert.equal(hasSafeFacilityRegistryState('<h2>Unknown source state</h2>'), false);
});

test('retries a failed connection and an interrupted response body', async () => {
  let attempts = 0;
  const delays = [];
  const response = await fetchWithTransportRetry('https://busisi.org/research/', {}, {
    fetcher: async () => {
      attempts++;
      if (attempts === 1) throw new TypeError('fetch failed');
      if (attempts === 2) {
        return new Response(new ReadableStream({
          start(controller) { controller.error(new TypeError('connection reset')); },
        }), { headers: { 'content-type': 'text/html' } });
      }
      return new Response('verified', { headers: { 'content-type': 'text/html' } });
    },
    delay: async (ms) => { delays.push(ms); },
  });
  assert.equal(attempts, 3);
  assert.equal(delays.length, 2);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('content-type'), 'text/html');
  assert.equal(await response.text(), 'verified');
});

test('preserves HTTP errors and never retries an unsafe method', async () => {
  let attempts = 0;
  const options = {
    fetcher: async () => { attempts++; return new Response('unavailable', { status: 503 }); },
    delay: async () => {},
  };
  const response = await fetchWithTransportRetry('https://busisi.org/', {}, options);
  assert.equal(response.status, 503);
  assert.equal(attempts, 1);
  await assert.rejects(fetchWithTransportRetry('https://busisi.org/', { method: 'POST' }, {
    ...options,
    fetcher: async () => { attempts++; throw new TypeError('network failure'); },
  }), /\/.*transport failure.*1 attempt/);
  assert.equal(attempts, 2);
});

test('bounds read time and reports the failing path after exhausted retries', async () => {
  let attempts = 0;
  const options = {
    timeoutMs: 5,
    delay: async () => {},
    fetcher: async (_url, { signal }) => {
      attempts++;
      return new Response(new ReadableStream({
        start(controller) {
          signal.addEventListener('abort', () => controller.error(signal.reason), { once: true });
        },
      }));
    },
  };
  await assert.rejects(fetchWithTransportRetry('https://busisi.org/api/v1/stats', {}, options),
    /\/api\/v1\/stats.*transport failure.*3 attempts/);
  assert.equal(attempts, 3);
});
