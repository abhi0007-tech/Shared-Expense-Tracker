import { test, expect, afterEach, vi } from 'vitest';
import { render, within, cleanup, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import TransactionHistory from '../components/TransactionHistory';

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});
test('month and type filters use transaction dates, preserve years, and show matching totals', async () => {
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date(2026, 11, 3, 12));
  const expense = (id, title, day, amount) => ({
    id,
    title,
    occurred_on: day,
    created_at: '2026-12-03T10:00:00Z',
    amount,
    payer_id: 1,
    shares: [{ user_id: 1, amount }],
  });
  const group = {
    expenses: [
      expense(1, 'November groceries', '2026-11-30', 90000),
      expense(2, 'December coffee', '2026-12-01', 10000),
      expense(3, 'Previous year shop', '2025-12-31', 20000),
    ],
    repayments: [
      {
        id: 1,
        occurred_on: '2026-12-02',
        created_at: '2026-12-03T11:00:00Z',
        amount: 10000,
        from_id: 2,
        to_id: 1,
      },
    ],
  };
  const view = render(
      <TransactionHistory
        group={group}
        person={(id) => (id === 1 ? 'Asha' : 'Rohan')}
        onAdd={() => {}}
      />,
    ),
    q = within(view.container),
    user = userEvent.setup();
  expect(q.getByLabelText('Year').value).toBe('2026');
  expect(q.getByLabelText('Month').value).toBe('12');
  expect(q.getByText('December coffee')).toBeTruthy();
  expect(q.getByText('Repayment recorded')).toBeTruthy();
  expect(q.queryByText('November groceries')).toBeNull();
  expect(q.queryByText('Previous year shop')).toBeNull();
  expect(q.getByText('Expenses in view').parentElement.textContent).toContain('100.00');
  expect(q.getByText('Repayments in view').parentElement.textContent).toContain('100.00');
  expect(q.getByText('Transactions').parentElement.textContent).toContain('2');
  expect(view.container.querySelector('time').dateTime).toBe('2026-12-02');
  await user.selectOptions(q.getByLabelText('Month'), '11');
  expect(q.getByText('November groceries')).toBeTruthy();
  expect(q.queryByText('December coffee')).toBeNull();
  await user.selectOptions(q.getByLabelText('Month'), '12');
  await user.selectOptions(q.getByLabelText('Activity type'), 'expense');
  expect(q.queryByText('Repayment recorded')).toBeNull();
  await user.selectOptions(q.getByLabelText('Month'), '01');
  expect(q.getByText('No activity for these filters.')).toBeTruthy();
  await user.click(q.getByRole('button', { name: 'All time' }));
  expect(q.getByText('Previous year shop')).toBeTruthy();
  expect(q.getByText('Repayment recorded')).toBeTruthy();
  expect(q.getByText('Transactions').parentElement.textContent).toContain('4');
  await user.selectOptions(q.getByLabelText('Year'), '2025');
  expect(q.getByText('Previous year shop')).toBeTruthy();
  expect(q.queryByText('December coffee')).toBeNull();
});

test('exact dates and inclusive custom ranges handle leap days, invalid ranges, and reset', async () => {
  const expense = (id, title, day) => ({
    id,
    title,
    occurred_on: day,
    created_at: '2026-12-03T10:00:00Z',
    amount: 10000,
    payer_id: 1,
    shares: [{ user_id: 1, amount: 10000 }],
  });
  const group = {
    expenses: [
      expense(1, 'Before leap day', '2024-02-28'),
      expense(2, 'Leap day shop', '2024-02-29'),
      expense(3, 'March shop', '2024-03-01'),
    ],
    repayments: [],
  };
  const view = render(<TransactionHistory group={group} person={() => 'Asha'} onAdd={() => {}} />),
    q = within(view.container),
    user = userEvent.setup();
  await user.selectOptions(q.getByLabelText('Filter by'), 'day');
  fireEvent.change(q.getByLabelText('Date'), { target: { value: '2024-02-29' } });
  expect(q.getByText('Leap day shop')).toBeTruthy();
  expect(q.queryByText('March shop')).toBeNull();
  expect(view.container.querySelector('time').textContent).toContain('Thu');
  await user.selectOptions(q.getByLabelText('Filter by'), 'range');
  fireEvent.change(q.getByLabelText('From date'), { target: { value: '2024-02-29' } });
  fireEvent.change(q.getByLabelText('To date'), { target: { value: '2024-03-01' } });
  expect(q.getByText('Leap day shop')).toBeTruthy();
  expect(q.getByText('March shop')).toBeTruthy();
  expect(q.queryByText('Before leap day')).toBeNull();
  expect(q.getByText('Expenses in view').parentElement.textContent).toContain('200.00');
  fireEvent.change(q.getByLabelText('To date'), { target: { value: '2024-02-28' } });
  expect(q.getByRole('alert').textContent).toContain('End date must be on or after');
  expect(q.queryByText('Leap day shop')).toBeNull();
  await user.click(q.getByRole('button', { name: 'All time' }));
  expect(q.getByLabelText('Year').value).toBe('');
  expect(q.getByLabelText('Month').value).toBe('');
  expect(q.queryByRole('alert')).toBeNull();
  expect(q.getByText('Transactions').parentElement.textContent).toContain('3');
});
