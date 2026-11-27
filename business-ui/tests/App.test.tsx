import './dom';
import React from 'react';
import assert from 'node:assert/strict';
import { afterEach, mock, test } from 'node:test';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import App from '../src/App';

afterEach(() => {
  cleanup();
  mock.restoreAll();
});

const draft = {
  draft_id: 'D-A',
  order_id: 'O-A',
  project_id: 'PR-A',
  delivery_location_id: 'LOC-A',
  status: 'editable',
  version: 1,
  currency: 'EUR',
  total_minor: 2000,
  lines: [
    {
      requirement_id: 'R-1',
      product_id: 'P-A',
      quantity: 1,
      unit_price_minor: 2000,
      line_total_minor: 2000,
    },
  ],
};

function api(overrides: Record<string, unknown> = {}) {
  return mock.method(globalThis, 'fetch', async (input: string, options?: RequestInit) => {
    const data =
      input in overrides
        ? overrides[input]
        : input === '/v1/auth/login'
          ? { access_token: 'test-token', expires_at: 9999999999 }
          : input === '/v1/drafts/D-A'
            ? draft
            : { order_id: 'O-A', project_id: 'PR-A', supplier_note: '', requirements: [] };
    if (data === null)
      return Response.json(
        {
          ok: false,
          category: 'authorization_denied',
          code: 'ACCESS_DENIED',
          message: 'Access denied.',
          retryable: false,
          request_id: 'req-denied',
        },
        { status: 403 },
      );
    return Response.json({
      ok: true,
      category: 'success',
      code: 'OK',
      message: 'Operation completed.',
      retryable: false,
      request_id: 'req-test',
      data,
    });
  });
}

async function signIn() {
  render(<App />);
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'test-password' } });
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));
  await screen.findByText('Session connected');
}

async function openDrafts() {
  fireEvent.click(screen.getByRole('button', { name: /Order drafts/ }));
  fireEvent.click(screen.getByRole('button', { name: 'Open draft' }));
  await screen.findByRole('button', { name: /Save changes/ });
}

test('a failed draft lookup removes the previous editable target', async () => {
  api({ '/v1/drafts/D-MISSING': null });
  await signIn();
  await openDrafts();
  fireEvent.change(screen.getAllByLabelText('Draft ID')[0], { target: { value: 'D-MISSING' } });
  fireEvent.click(screen.getByRole('button', { name: 'Open draft' }));
  await screen.findByText('Access denied.');
  assert.ok(
    screen.queryByRole('button', { name: /Save changes/ }) === null,
    'The previous draft must no longer be editable',
  );
});

test('new drafts use the explicit current order ID instead of a previously loaded order', async () => {
  api();
  await signIn();
  fireEvent.click(screen.getByRole('button', { name: /Load order/ }));
  await screen.findByText('No supplier note.');
  fireEvent.click(screen.getByRole('button', { name: /Order drafts/ }));
  fireEvent.change(screen.getAllByLabelText('Order ID')[0], { target: { value: 'O-B' } });
  fireEvent.click(screen.getByRole('button', { name: /New draft/ }));
  const editor = screen.getByRole('heading', { name: 'Create a draft' }).closest('section')!;
  assert.equal((within(editor).getByLabelText('Order ID') as HTMLInputElement).value, 'O-B');
});

test('unchanged drafts send no mutation; destination-only changes omit lines', async () => {
  const fetch = api({ '/v1/drafts/D-A': draft });
  await signIn();
  await openDrafts();
  fireEvent.click(screen.getByRole('button', { name: /Save changes/ }));
  await screen.findByText('No changes to save');
  assert.equal(fetch.mock.calls.filter((call) => call.arguments[1]?.method === 'PATCH').length, 0);
  fireEvent.change(screen.getByLabelText('Delivery location ID'), { target: { value: 'LOC-B' } });
  fireEvent.click(screen.getByRole('button', { name: /Save changes/ }));
  await waitFor(() =>
    assert.equal(
      fetch.mock.calls.filter((call) => call.arguments[1]?.method === 'PATCH').length,
      1,
    ),
  );
  const patch = fetch.mock.calls.find((call) => call.arguments[1]?.method === 'PATCH')!;
  assert.deepEqual(JSON.parse(patch.arguments[1]!.body as string), {
    expected_version: 1,
    delivery_location_id: 'LOC-B',
  });
  await screen.findByText('Draft updated');
});

test('a failed order lookup clears the old order and draft editor', async () => {
  api({ '/v1/orders/O-MISSING': null });
  await signIn();
  fireEvent.click(screen.getByRole('button', { name: /Load order/ }));
  await screen.findByText('No supplier note.');
  fireEvent.change(screen.getByLabelText('Order ID'), { target: { value: 'O-MISSING' } });
  fireEvent.click(screen.getByRole('button', { name: /Load order/ }));
  await screen.findByText('Access denied.');
  assert.ok(screen.queryByText('No supplier note.') === null);
  fireEvent.click(screen.getByRole('button', { name: /Order drafts/ }));
  assert.ok(screen.queryByRole('button', { name: /^Create draft/ }) === null);
});

test('an uncertain write blocks another save until the saved draft is reloaded', async () => {
  api();
  await signIn();
  await openDrafts();
  const network = mock.method(globalThis, 'fetch', async () => {
    throw new TypeError('Network interrupted');
  });
  fireEvent.change(screen.getByLabelText('Units'), { target: { value: '2' } });
  fireEvent.click(screen.getByRole('button', { name: /Save changes/ }));
  await screen.findByText(/The write outcome may be uncertain/);
  const save = screen.getByRole('button', { name: /Save changes/ }) as HTMLButtonElement;
  assert.ok(save.closest('fieldset')?.disabled);
  assert.equal(network.mock.callCount(), 1);
  network.mock.restore();
  fireEvent.click(screen.getByRole('button', { name: 'Open draft' }));
  await screen.findByText('Draft loaded');
  const reloaded = screen.getByRole('button', { name: /Save changes/ });
  assert.ok(!reloaded.closest('fieldset')?.disabled);
  assert.equal((screen.getByLabelText('Units') as HTMLInputElement).value, '1');
});

test('a write-only acknowledgment requires an explicit next operation', async () => {
  api({ '/v1/orders/O-A/drafts': { draft_id: 'D-NEW', version: 1, status: 'editable' } });
  await signIn();
  fireEvent.click(screen.getByRole('button', { name: /Order drafts/ }));
  fireEvent.click(screen.getByRole('button', { name: /New draft/ }));
  fireEvent.click(screen.getByRole('button', { name: 'Use development example' }));
  fireEvent.click(screen.getByRole('button', { name: /^Create draft/ }));
  await screen.findByText('Saved D-NEW');
  assert.ok(screen.queryByRole('button', { name: /^Create draft/ }) === null);
  assert.ok(screen.queryByRole('button', { name: /Save changes/ }) === null);
});
