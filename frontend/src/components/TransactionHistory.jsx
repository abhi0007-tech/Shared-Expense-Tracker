import { useState } from 'react';
import { History, Plus, Check, ShoppingBag, CalendarDays } from 'lucide-react';
import { money } from '../utils/money';
import { localDate, displayDate } from '../utils/dates';
export default function TransactionHistory({ group, person, onAdd }) {
  const [month, setMonth] = useState(() => localDate().slice(5, 7)),
    [year, setYear] = useState(() => localDate().slice(0, 4)),
    [kind, setKind] = useState('all'),
    [period, setPeriod] = useState('month'),
    [exactDate, setExactDate] = useState(localDate),
    [fromDate, setFromDate] = useState(''),
    [toDate, setToDate] = useState('');
  const entries = [
    ...group.expenses.map((e) => ({ ...e, kind: 'expense' })),
    ...group.repayments.map((r) => ({ ...r, kind: 'repayment' })),
  ].map((e) => ({ ...e, day: e.occurred_on || e.created_at.slice(0, 10) }));
  const years = [
    ...new Set([
      ...Array.from({ length: 12 }, (_, i) => String(new Date().getFullYear() + 1 - i)),
      ...entries.map((e) => e.day.slice(0, 4)),
    ]),
  ]
    .sort()
    .reverse();
  const months = Array.from({ length: 12 }, (_, i) => ({
    value: String(i + 1).padStart(2, '0'),
    label: new Date(2026, i, 1).toLocaleDateString('en-IN', { month: 'long' }),
  }));
  const rangeInvalid = period === 'range' && fromDate && toDate && fromDate > toDate;
  const filtered = entries
    .filter((e) => {
      if (rangeInvalid || (kind !== 'all' && e.kind !== kind)) return false;
      if (period === 'day') return !exactDate || e.day === exactDate;
      if (period === 'range')
        return (!fromDate || e.day >= fromDate) && (!toDate || e.day <= toDate);
      return (!year || e.day.slice(0, 4) === year) && (!month || e.day.slice(5, 7) === month);
    })
    .sort((a, b) => b.day.localeCompare(a.day) || b.created_at.localeCompare(a.created_at));
  const reset = () => {
    setMonth('');
    setYear('');
    setKind('all');
    setPeriod('month');
    setExactDate(localDate());
    setFromDate('');
    setToDate('');
  };
  const scope =
    period === 'day'
      ? exactDate
        ? displayDate(exactDate)
        : 'All dates'
      : period === 'range'
        ? rangeInvalid
          ? 'Invalid date range'
          : (fromDate ? displayDate(fromDate) : 'Any start date') +
            ' to ' +
            (toDate ? displayDate(toDate) : 'Any end date')
        : [
            month ? months.find((m) => m.value === month).label : 'All months',
            year || 'all years',
          ].join(' / ');
  const spending = filtered
    .filter((e) => e.kind === 'expense')
    .reduce((sum, e) => sum + e.amount, 0);
  const repayments = filtered
    .filter((e) => e.kind === 'repayment')
    .reduce((sum, e) => sum + e.amount, 0);
  return (
    <section className="card list-card">
      <div className="section-heading">
        <div>
          <h2>History</h2>
        </div>
        <button className="primary" onClick={onAdd}>
          <Plus size={18} /> Add expense
        </button>
      </div>
      <div className="history-filters date-filter-grid">
        <label>
          Filter by
          <select value={period} onChange={(e) => setPeriod(e.target.value)}>
            <option value="month">Month &amp; year</option>
            <option value="day">Exact date</option>
            <option value="range">Date range</option>
          </select>
        </label>
        {period === 'month' && (
          <>
            <label>
              Month
              <span className="month-select-control">
                <CalendarDays size={18} aria-hidden="true" />
                <select value={month} onChange={(e) => setMonth(e.target.value)}>
                  <option value="">All months</option>
                  {months.map((m) => (
                    <option key={m.value} value={m.value}>
                      {m.label}
                    </option>
                  ))}
                </select>
              </span>
            </label>
            <label>
              Year
              <select value={year} onChange={(e) => setYear(e.target.value)}>
                <option value="">All years</option>
                {years.map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
            </label>
          </>
        )}
        {period === 'day' && (
          <label className="date-filter-wide">
            Date
            <input type="date" value={exactDate} onChange={(e) => setExactDate(e.target.value)} />
          </label>
        )}
        {period === 'range' && (
          <>
            <label>
              From date
              <input
                type="date"
                value={fromDate}
                max={toDate || undefined}
                onChange={(e) => setFromDate(e.target.value)}
                aria-invalid={!!rangeInvalid}
              />
            </label>
            <label>
              To date
              <input
                type="date"
                value={toDate}
                min={fromDate || undefined}
                onChange={(e) => setToDate(e.target.value)}
                aria-invalid={!!rangeInvalid}
              />
            </label>
          </>
        )}
        <label>
          Activity type
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="all">All activity</option>
            <option value="expense">Expenses</option>
            <option value="repayment">Repayments</option>
          </select>
        </label>
        <button className="secondary" onClick={reset}>
          All time
        </button>
      </div>
      {rangeInvalid && (
        <p role="alert" className="date-range-error">
          End date must be on or after the start date.
        </p>
      )}
      <div className="history-totals" aria-live="polite">
        <div>
          <span>Expenses in view</span>
          <strong>{money(spending)}</strong>
        </div>
        <div>
          <span>Repayments in view</span>
          <strong>{money(repayments)}</strong>
        </div>
        <div>
          <span>Transactions</span>
          <strong>{filtered.length}</strong>
        </div>
      </div>
      <p className="history-scope">{scope} · Balances above include all activity.</p>
      {!rangeInvalid && !filtered.length && (
        <div className="empty">
          <History size={40} />
          <h3>{entries.length ? 'No activity for these filters.' : 'No activity yet'}</h3>
        </div>
      )}
      {filtered.map((e) => (
        <div className="history-row" key={e.kind + e.id}>
          <span className={'stat-icon ' + (e.kind === 'expense' ? 'peach' : 'mint')}>
            {e.kind === 'expense' ? <ShoppingBag size={20} /> : <Check size={20} />}
          </span>
          <div>
            <strong>{e.kind === 'expense' ? e.title : 'Repayment recorded'}</strong>
            <small>
              {e.kind === 'expense'
                ? person(e.payer_id) +
                  ' paid · ' +
                  e.shares.length +
                  ' sharing (' +
                  ({ equal: 'equal', percentage: 'percentage', exact: 'exact amounts' }[
                    e.split_mode
                  ] || 'equal') +
                  ')'
                : person(e.from_id) + ' paid ' + person(e.to_id)}{' '}
              · <time dateTime={e.day}>{displayDate(e.day)}</time>
            </small>
            {e.kind === 'expense' && (
              <small>
                {e.shares.map((s) => person(s.user_id) + ': ' + money(s.amount)).join(' · ')}
              </small>
            )}
          </div>
          <strong>{money(e.amount)}</strong>
        </div>
      ))}
    </section>
  );
}
