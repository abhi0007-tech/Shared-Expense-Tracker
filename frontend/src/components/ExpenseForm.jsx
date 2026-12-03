import { useState } from 'react';

import { money, paise } from '../utils/money';
import { localDate } from '../utils/dates';
import { splitPreview } from '../utils/splits';
export default function ExpenseForm({ group, user, busy, purchase, onSubmit, locked }) {
  const [amount, setAmount] = useState(''),
    [participants, setParticipants] = useState(group.members.map((m) => m.id)),
    [mode, setMode] = useState('equal'),
    [custom, setCustom] = useState({});
  let total = 0;
  try {
    total = paise(amount);
  } catch {}
  const ids = [...participants].sort((a, b) => a - b),
    preview = splitPreview(total, ids, mode, custom);
  function changeMode(next) {
    setMode(next);
    if (next !== 'equal') {
      const target = next === 'percentage' ? 10000 : total;
      setCustom(
        Object.fromEntries(
          ids.map((id, i) => [
            id,
            ((Math.floor(target / ids.length) + (i < target % ids.length ? 1 : 0)) / 100).toFixed(
              2,
            ),
          ]),
        ),
      );
    }
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (preview.error || !total) return;
        const f = new FormData(e.currentTarget);
        onSubmit({
          title: f.get('title'),
          amount: total,
          payer_id: Number(f.get('payer_id')),
          participants,
          occurred_on: f.get('occurred_on'),
          split_mode: mode,
          ...(mode !== 'equal' ? { split_values: preview.values } : {}),
        });
      }}
    >
      <fieldset disabled={busy || locked}>
        <label>
          What was it for?
          <input
            name="title"
            required
            maxLength={120}
            defaultValue={purchase ? 'Weekly groceries' : ''}
            placeholder="Dinner, groceries, or a coffee run"
          />
        </label>
        <label>
          Total paid (&#8377;)
          <input
            required
            inputMode="decimal"
            type="number"
            min="0.01"
            max="1000000"
            step="0.01"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
        </label>
        <label>
          Date
          <input name="occurred_on" type="date" required defaultValue={localDate()} />
        </label>
        <label>
          Who paid?
          <select name="payer_id" defaultValue={user.id}>
            {group.members.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
                {m.id === user.id ? ' (you)' : ''}
              </option>
            ))}
          </select>
        </label>
        <div className="field-label">How should we split it?</div>
        <div className="split-methods" role="group" aria-label="Split method">
          {[
            ['equal', 'Equal'],
            ['percentage', 'Percentage'],
            ['exact', 'Exact amount'],
          ].map(([value, label]) => (
            <button
              type="button"
              key={value}
              aria-pressed={mode === value}
              onClick={() => changeMode(value)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="field-label">Split between</div>
        <div className="split-list">
          {group.members.map((m) => {
            const included = participants.includes(m.id);
            return (
              <div className="split-member" key={m.id}>
                <label className="split-person">
                  <input
                    type="checkbox"
                    aria-label={'Include ' + m.name}
                    checked={included}
                    onChange={(e) =>
                      setParticipants((s) =>
                        e.target.checked ? [...s, m.id] : s.filter((id) => id !== m.id),
                      )
                    }
                  />
                  <span>{m.name}</span>
                </label>
                <div className="split-allocation">
                  {included && mode !== 'equal' && (
                    <div className="split-value">
                      <input
                        aria-label={
                          m.name + (mode === 'percentage' ? ' percentage' : ' share amount')
                        }
                        inputMode="decimal"
                        type="number"
                        min="0"
                        max={mode === 'percentage' ? '100' : total / 100}
                        step="0.01"
                        required
                        value={custom[m.id] ?? ''}
                        onChange={(e) => setCustom((v) => ({ ...v, [m.id]: e.target.value }))}
                      />
                      <span>{mode === 'percentage' ? '%' : 'INR'}</span>
                    </div>
                  )}
                  <strong>
                    {included && preview.amounts[m.id] !== undefined
                      ? money(preview.amounts[m.id])
                      : '—'}
                  </strong>
                </div>
              </div>
            );
          })}
        </div>
        <p className="split-validation" role="status" aria-live="polite">
          {preview.error}
        </p>
      </fieldset>
      {locked && (
        <p className="form-hint">
          Submission preserved. Try saving again to safely check the original result.
        </p>
      )}
      <button disabled={busy || !!preview.error || !total} className="primary full">
        {busy
          ? 'Saving...'
          : locked
            ? 'Try saving again'
            : purchase
              ? 'Save purchase & expense'
              : 'Save expense'}
      </button>
    </form>
  );
}
