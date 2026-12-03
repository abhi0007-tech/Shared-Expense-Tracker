import { test, expect, vi, afterEach } from 'vitest';
import { render, within, cleanup, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
const deferred = () => {
  let resolve;
  const promise = new Promise((r) => {
    resolve = r;
  });
  return { promise, resolve };
};
const response = (value) => ({ ok: true, json: async () => value });
const group = (amount) => ({
  id: 1,
  name: 'House',
  join_code: 'ABC234',
  members: [
    { id: 1, name: 'Asha' },
    { id: 2, name: 'Rohan' },
  ],
  items: [],
  expenses: [],
  repayments: [],
  balances: [{ from_id: 2, to_id: 1, amount }],
});
function setup(fetcher) {
  sessionStorage.setItem(
    'kulfi-session',
    JSON.stringify({ token: 'test', user: { id: 1, name: 'Asha', username: 'asha' } }),
  );
  let poll;
  vi.spyOn(globalThis, 'setInterval').mockImplementation((fn) => {
    poll = fn;
    return 123;
  });
  vi.spyOn(globalThis, 'clearInterval').mockImplementation(() => {});
  vi.stubGlobal('fetch', vi.fn(fetcher));
  const view = render(<App />),
    q = within(view.container);
  return { q, poll: () => poll() };
}

test('saving updates immediately and late pre-save polling cannot restore the old balance', async () => {
  const oldPoll = deferred(),
    write = deferred();
  let reads = 0;
  const { q, poll } = setup(async (url, options) => {
    if (url === '/api/groups') return response([{ id: 1, name: 'House' }]);
    if (options.method === 'POST') return write.promise;
    reads++;
    if (reads === 2) return oldPoll.promise;
    return response(group(reads === 1 ? 10000 : 40000));
  });
  const net = () => q.getByText('Net balance').parentElement.querySelector('strong').textContent;
  await waitFor(() => expect(net()).toBe('+₹100.00'));
  // Keep a poll taken before the write in flight.
  act(() => {
    poll();
  });
  const user = userEvent.setup();
  await user.click(q.getByRole('button', { name: 'Expenses & balances' }));
  await user.click(q.getByRole('button', { name: 'Add expense' }));
  const dialog = within(q.getByRole('dialog'));
  await user.type(dialog.getByLabelText('What was it for?'), 'Dinner');
  await user.type(dialog.getByLabelText('Total paid (₹)'), '600');
  await user.click(dialog.getByRole('button', { name: 'Save expense' }));
  const before = reads;
  act(() => {
    poll();
  });
  expect(reads).toBe(before); // No snapshot is read while the write is uncommitted.
  await act(async () => {
    write.resolve(response({ id: 1 }));
  });
  await waitFor(() => expect(q.queryByRole('dialog')).toBeNull());
  // No polling tick or page reload is needed after Save.
  expect(net()).toBe('+₹400.00');
  expect(q.getByText('Rohan owes you')).toBeTruthy();
  await act(async () => {
    oldPoll.resolve(response(group(10000)));
  });
  expect(net()).toBe('+₹400.00');
  expect(globalThis.fetch.mock.calls.every(([, options]) => options.cache === 'no-store')).toBe(
    true,
  );
});

test('out-of-order polls cannot replace newer data and returning to the window refreshes immediately', async () => {
  const older = deferred(),
    newer = deferred();
  let reads = 0;
  const { q, poll } = setup(async (url) => {
    if (url === '/api/groups') return response([{ id: 1, name: 'House' }]);
    reads++;
    if (reads === 2) return older.promise;
    if (reads === 3) return newer.promise;
    return response(group(reads === 1 ? 10000 : 50000));
  });
  const net = () => q.getByText('Net balance').parentElement.querySelector('strong').textContent;
  await waitFor(() => expect(net()).toBe('+₹100.00'));
  act(() => {
    poll();
    poll();
  });
  await act(async () => {
    newer.resolve(response(group(30000)));
  });
  expect(net()).toBe('+₹300.00');
  await act(async () => {
    older.resolve(response(group(20000)));
  });
  expect(net()).toBe('+₹300.00');
  await act(async () => {
    window.dispatchEvent(new Event('focus'));
  });
  expect(net()).toBe('+₹500.00');
});
