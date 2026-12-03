import { money } from './money';
export function splitPreview(total, ids, mode, values) {
  const amounts = {};
  if (!ids.length) return { amounts, error: 'Select at least one person.' };
  if (mode === 'equal') {
    ids.forEach((id, i) => {
      amounts[id] = Math.floor(total / ids.length) + (i < total % ids.length ? 1 : 0);
    });
    return { amounts, error: '' };
  }
  const parsed = {};
  for (const id of ids) {
    const value = values[id] ?? '';
    if (!/^\d+(\.\d{1,2})?$/.test(value))
      return { amounts, error: 'Enter a share for every selected person (up to two decimals).' };
    const [whole, fraction = ''] = value.split('.');
    parsed[id] = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
    if (
      !Number.isSafeInteger(parsed[id]) ||
      parsed[id] < 0 ||
      (mode === 'percentage' && parsed[id] > 10000)
    )
      return { amounts, error: 'Enter a valid, non-negative share.' };
  }
  const sum = Object.values(parsed).reduce((a, b) => a + b, 0),
    target = mode === 'percentage' ? 10000 : total;
  if (sum !== target)
    return {
      amounts,
      error:
        mode === 'percentage'
          ? 'Percentages must total 100%. Current total: ' + (sum / 100).toFixed(2) + '%.'
          : 'Shares must total ' + money(total) + '. Current total: ' + money(sum) + '.',
    };
  if (mode === 'exact') return { amounts: parsed, values: parsed, error: '' };
  ids.forEach((id) => {
    amounts[id] = Math.floor((total * parsed[id]) / 10000);
  });
  const remaining = total - Object.values(amounts).reduce((a, b) => a + b, 0);
  [...ids]
    .sort((a, b) => ((total * parsed[b]) % 10000) - ((total * parsed[a]) % 10000) || a - b)
    .slice(0, remaining)
    .forEach((id) => {
      amounts[id]++;
    });
  return { amounts, values: parsed, error: '' };
}
