import { test, expect, vi, afterEach } from 'vitest';
import { render, within, cleanup } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ExpenseForm from '../components/ExpenseForm';

afterEach(cleanup);
test('percentage and exact amount forms validate totals and submit integer shares', async () => {
  const submit = vi.fn(),
    user = userEvent.setup();
  const view = render(
      <ExpenseForm
        group={{
          members: [
            { id: 1, name: 'Asha' },
            { id: 2, name: 'Rohan' },
          ],
        }}
        user={{ id: 1 }}
        busy={false}
        locked={false}
        purchase={false}
        onSubmit={submit}
      />,
    ),
    q = within(view.container);
  await user.type(q.getByLabelText('What was it for?'), 'Dinner');
  await user.type(q.getByLabelText('Total paid (₹)'), '1000');
  await user.click(q.getByRole('button', { name: 'Percentage', exact: true }));
  await user.clear(q.getByLabelText('Asha percentage'));
  await user.type(q.getByLabelText('Asha percentage'), '70');
  expect(q.getByRole('button', { name: 'Save expense' }).disabled).toBe(true);
  expect(q.getByRole('status').textContent).toContain('120.00%');
  await user.clear(q.getByLabelText('Rohan percentage'));
  await user.type(q.getByLabelText('Rohan percentage'), '30');
  expect(q.getByText('₹700.00')).toBeTruthy();
  expect(q.getByText('₹300.00')).toBeTruthy();
  await user.click(q.getByRole('button', { name: 'Save expense' }));
  expect(submit.mock.calls[0][0]).toMatchObject({
    amount: 100000,
    split_mode: 'percentage',
    split_values: { 1: 7000, 2: 3000 },
  });
  await user.click(q.getByRole('button', { name: 'Exact amount' }));
  await user.clear(q.getByLabelText('Asha share amount'));
  await user.type(q.getByLabelText('Asha share amount'), '250.25');
  expect(q.getByRole('button', { name: 'Save expense' }).disabled).toBe(true);
  await user.clear(q.getByLabelText('Rohan share amount'));
  await user.type(q.getByLabelText('Rohan share amount'), '749.75');
  await user.click(q.getByRole('button', { name: 'Save expense' }));
  expect(submit.mock.calls[1][0]).toMatchObject({
    split_mode: 'exact',
    split_values: { 1: 25025, 2: 74975 },
  });
  await user.click(q.getByRole('checkbox', { name: 'Include Rohan' }));
  expect(q.getByRole('button', { name: 'Save expense' }).disabled).toBe(true);
});
