// A real React/DOM + live FastAPI integration check, not a browser visual test.

import { test, expect, afterEach } from 'vitest';
import { render, within, waitFor, cleanup, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';

const nativeFetch = globalThis.fetch;
const apiUrl = process.env.TEST_API_URL || 'http://127.0.0.1:8000';
globalThis.fetch = (url, opts) => nativeFetch(new URL(url, apiUrl), opts);
afterEach(() => {
  cleanup();
  sessionStorage.clear();
});
test('two independent React sessions: signup, group ID join, polling, claim, purchase and partial repayment', async () => {
  const user = userEvent.setup();
  const suffix = Date.now();
  const a = render(<App />),
    qa = within(a.container);
  await user.type(qa.getByLabelText('Your name'), 'Test Asha');
  await user.type(qa.getByLabelText('Username'), `react-a-${suffix}`);
  await user.type(qa.getByLabelText('Password'), 'fictional123');
  await user.click(qa.getByRole('button', { name: 'Create your account' }));
  await waitFor(() => expect(qa.getByRole('heading', { name: 'Your groups' })).toBeTruthy());
  await user.click(qa.getAllByRole('button', { name: /Create a group/ }).at(-1));
  let dialog = within(qa.getByRole('dialog'));
  await user.type(dialog.getByLabelText('Group name'), 'React flow household');
  await user.click(dialog.getByRole('button', { name: 'Create group' }));
  await waitFor(() => expect(qa.getByRole('dialog').textContent).toContain('Share your group ID'));
  const code = within(qa.getByRole('dialog')).getByLabelText('Group ID').value;
  expect(code).toMatch(/^[A-HJ-NP-Z2-9]{6}$/);
  await user.click(within(qa.getByRole('dialog')).getByRole('button', { name: 'Close dialog' }));
  await waitFor(() => expect(qa.getByRole('heading', { name: 'Shopping list' })).toBeTruthy());
  await user.click(qa.getByRole('button', { name: 'Group ID', exact: true }));
  expect(within(qa.getByRole('dialog')).getByLabelText('Group ID').value).toBe(code);
  await user.click(within(qa.getByRole('dialog')).getByRole('button', { name: 'Close dialog' }));
  // A second mounted app has separate authentication state, like an independent tab.
  sessionStorage.clear();
  history.replaceState({}, '', '/');
  const b = render(<App />),
    qb = within(b.container);
  await user.type(qb.getByLabelText('Your name'), 'Test Rohan');
  await user.type(qb.getByLabelText('Username'), `react-b-${suffix}`);
  await user.type(qb.getByLabelText('Password'), 'fictional123');
  await user.click(qb.getByRole('button', { name: 'Create your account' }));
  await waitFor(() => expect(qb.getByRole('heading', { name: 'Your groups' })).toBeTruthy());
  await user.click(qb.getAllByRole('button', { name: 'Join group' }).at(-1));
  dialog = within(qb.getByRole('dialog'));
  await user.type(dialog.getByLabelText('Group ID'), code.toLowerCase());
  await user.click(dialog.getByRole('button', { name: 'Join group' }));
  await waitFor(() => expect(qb.getByRole('heading', { name: 'Shopping list' })).toBeTruthy());
  await user.click(qb.getByRole('button', { name: 'Group ID', exact: true }));
  expect(within(qb.getByRole('dialog')).getByLabelText('Group ID').value).toBe(code);
  expect(
    within(qb.getByRole('dialog')).getByRole('button', { name: 'Copy group ID' }),
  ).toBeTruthy();
  await user.click(within(qb.getByRole('dialog')).getByRole('button', { name: 'Close dialog' }));
  await user.click(qa.getByRole('button', { name: 'Add item' }));
  dialog = within(qa.getByRole('dialog'));
  await user.type(dialog.getByLabelText('Item name'), 'Test rice');
  await user.click(dialog.getByRole('button', { name: 'Add to the list' }));
  await waitFor(() => expect(qb.getByText('Test rice')).toBeTruthy(), { timeout: 6000 });
  await user.click(qb.getByRole('button', { name: 'I’ll get this' }));
  await waitFor(() => expect(qa.getByText('Test Rohan claimed')).toBeTruthy(), { timeout: 6000 });
  await user.click(qa.getByRole('checkbox', { name: 'Select Test rice for purchase' }));
  await user.click(qa.getByRole('button', { name: 'Bought & paid' }));
  dialog = within(qa.getByRole('dialog'));
  await user.type(dialog.getByLabelText('Total paid (₹)'), '600');
  fireEvent.change(dialog.getByLabelText('Date'), { target: { value: '2026-11-30' } });
  expect(dialog.getAllByText('₹300.00').length).toBe(2);
  await user.click(dialog.getByRole('button', { name: 'Percentage', exact: true }));
  await user.clear(dialog.getByLabelText('Test Asha percentage'));
  await user.type(dialog.getByLabelText('Test Asha percentage'), '60');
  await user.clear(dialog.getByLabelText('Test Rohan percentage'));
  await user.type(dialog.getByLabelText('Test Rohan percentage'), '40');
  expect(dialog.getByText('₹360.00')).toBeTruthy();
  expect(dialog.getByText('₹240.00')).toBeTruthy();
  await user.click(dialog.getByRole('button', { name: 'Save purchase & expense' }));
  await waitFor(() => expect(qa.queryByRole('dialog')).toBeNull());
  await user.click(qb.getByRole('button', { name: 'Expenses & balances' }));
  await waitFor(() => expect(qb.getByText('You owe Test Asha')).toBeTruthy(), { timeout: 6000 });
  await user.click(qb.getByRole('button', { name: 'Record repayment' }));
  dialog = within(qb.getByRole('dialog'));
  const amount = dialog.getByLabelText('Amount already repaid (₹)');
  await user.clear(amount);
  await user.type(amount, '100');
  fireEvent.change(dialog.getByLabelText('Date'), { target: { value: '2026-12-01' } });
  await user.click(dialog.getByRole('button', { name: 'Record repayment' }));
  await waitFor(() => expect(qb.queryByRole('dialog')).toBeNull());
  expect(qb.getAllByText('-₹140.00').length).toBeGreaterThan(0);
  await user.click(qa.getByRole('button', { name: 'Expenses & balances' }));
  await waitFor(() => expect(qa.getAllByText('+₹140.00').length).toBeGreaterThan(0), {
    timeout: 6000,
  });
  await user.click(qa.getByRole('button', { name: 'Activity' }));
  await user.selectOptions(qa.getByLabelText('Year'), '2026');
  await user.selectOptions(qa.getByLabelText('Month'), '11');
  expect(qa.getByText('Weekly groceries')).toBeTruthy();
  expect(qa.queryByText('Repayment recorded')).toBeNull();
  await user.selectOptions(qa.getByLabelText('Month'), '12');
  expect(qa.queryByText('Weekly groceries')).toBeNull();
  expect(qa.getByText('Repayment recorded')).toBeTruthy();
});
