import assert from 'node:assert/strict';
import { afterEach, mock, test } from 'node:test';
import { ApiError, request } from '../src/api';

afterEach(() => mock.restoreAll());

const success = {
  ok: true,
  category: 'success',
  code: 'OK',
  message: 'Done.',
  retryable: false,
  request_id: 'req-test',
  data: {},
};

test('malformed JSON envelopes are rejected before application state is updated', async () => {
  for (const value of [
    null,
    [],
    { ok: true },
    { ...success, data: null },
    { ...success, data: undefined },
  ]) {
    mock.method(globalThis, 'fetch', async () => Response.json(value));
    await assert.rejects(request('/v1/orders/O-A', 'token'), /unexpected response/);
    mock.restoreAll();
  }
});

test('structured denials retain their category, code, status and request ID', async () => {
  mock.method(globalThis, 'fetch', async () =>
    Response.json(
      { ...success, ok: false, category: 'authorization_denied', code: 'ACCESS_DENIED' },
      { status: 403 },
    ),
  );
  await assert.rejects(
    request('/v1/orders/O-OTHER', 'token'),
    (error: unknown) =>
      error instanceof ApiError &&
      error.status === 403 &&
      error.result.code === 'ACCESS_DENIED' &&
      error.result.request_id === 'req-test',
  );
});

test('writes have distinct operation keys and bounded waits; reads have no write key', async () => {
  const fetch = mock.method(globalThis, 'fetch', async () => Response.json(success));
  await request('/v1/orders/O-A/drafts', 'token', 'POST', {});
  await request('/v1/orders/O-A/drafts', 'token', 'POST', {});
  await request('/v1/orders/O-A', 'token');
  const options = fetch.mock.calls.map((call) => call.arguments[1] as RequestInit);
  const keys = options.map(
    (option) => (option.headers as Record<string, string>)['Idempotency-Key'],
  );
  assert.ok(keys[0] && keys[1] && keys[0] !== keys[1]);
  assert.equal(keys[2], undefined);
  assert.ok(options.every((option) => option.signal instanceof AbortSignal));
});
