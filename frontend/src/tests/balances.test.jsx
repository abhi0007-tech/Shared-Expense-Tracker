import { test, expect, vi, afterEach } from 'vitest';
import { render, within, cleanup, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';
import BalanceList from '../components/BalanceList';

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});
const people = { 1: 'Asha', 2: 'Rohan', 3: 'Mira' };
const balances = [
  { from_id: 1, to_id: 2, amount: 30000 },
  { from_id: 3, to_id: 1, amount: 50000 },
  { from_id: 2, to_id: 3, amount: 10000 },
];

test('balances show personal debt in red, credit in green, and unrelated debt neutrally', async () => {
  const onRepay = vi.fn(),
    user = userEvent.setup();
  const view = render(
      <BalanceList
        balances={balances}
        userId={1}
        person={(id) => people[id]}
        onAdd={() => {}}
        onRepay={onRepay}
      />,
    ),
    q = within(view.container);
  const debt = q.getByText('You owe Rohan').closest('.balance-row');
  expect(debt.classList.contains('balance-negative')).toBe(true);
  expect(within(debt).getByText('-₹300.00')).toBeTruthy();
  const credit = q.getByText('Mira owes you').closest('.balance-row');
  expect(credit.classList.contains('balance-positive')).toBe(true);
  expect(within(credit).getByText('+₹500.00')).toBeTruthy();
  const other = q.getByText('Rohan owes Mira').closest('.balance-row');
  expect(other.classList.contains('balance-neutral')).toBe(true);
  expect(within(other).queryByRole('button')).toBeNull();
  await user.click(q.getByRole('button', { name: 'Record repayment' }));
  expect(onRepay).toHaveBeenCalledWith(balances[0]);
  view.rerender(
    <BalanceList
      balances={balances}
      userId={2}
      person={(id) => people[id]}
      onAdd={() => {}}
      onRepay={onRepay}
    />,
  );
  expect(
    q.getByText('Asha owes you').closest('.balance-row').classList.contains('balance-positive'),
  ).toBe(true);
  expect(
    q.getByText('You owe Mira').closest('.balance-row').classList.contains('balance-negative'),
  ).toBe(true);
});

test.each([
  { credit: 50000, net: '+₹200.00', tone: 'balance-positive' },
  { credit: 10000, net: '-₹200.00', tone: 'balance-negative' },
  { credit: 30000, net: '₹0.00', tone: 'balance-neutral' },
])('summary nets personal debts and credits: $net', async ({ credit, net, tone }) => {
  sessionStorage.setItem(
    'kulfi-session',
    JSON.stringify({ token: 'test', user: { id: 1, name: 'Asha', username: 'asha' } }),
  );
  const group = {
    id: 1,
    name: 'House',
    join_code: 'ABC234',
    members: Object.entries(people).map(([id, name]) => ({ id: Number(id), name })),
    items: [],
    expenses: [],
    repayments: [],
    balances: balances.map((b) => (b.to_id === 1 ? { ...b, amount: credit } : b)),
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => ({
      ok: true,
      json: async () => (url === '/api/groups' ? [{ id: 1, name: 'House' }] : group),
    })),
  );
  const view = render(<App />),
    q = within(view.container);
  await waitFor(() => expect(q.getByText('Net balance')).toBeTruthy());
  const amount = (label) => q.getByText(label).parentElement.querySelector('strong');
  expect(amount('You owe').textContent).toBe('-₹300.00');
  expect(amount('Owed to you').textContent).toBe(
    '+' +
      new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 2,
      }).format(credit / 100),
  );
  expect(amount('Net balance').textContent).toBe(net);
  expect(amount('Net balance').classList.contains(tone)).toBe(true);
  // Being owed overall doesn't erase the separate repayment obligation.
  await userEvent.setup().click(q.getByRole('button', { name: 'Expenses & balances' }));
  expect(q.getByText('You owe Rohan')).toBeTruthy();
  expect(q.getByText('Mira owes you')).toBeTruthy();
});
