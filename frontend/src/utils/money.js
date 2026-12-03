export const money = (n) =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
  }).format(n / 100);
export const signedMoney = (n) => (n > 0 ? '+' : '') + money(n || 0);
export const balanceTone = (n) =>
  n < 0 ? 'balance-negative' : n > 0 ? 'balance-positive' : 'balance-neutral';

export const paise = (value) => {
  if (!/^\d+(\.\d{1,2})?$/.test(value))
    throw Error('Enter an amount with up to two decimal places');
  const [a, b = ''] = value.split('.');
  const n = Number(a) * 100 + Number(b.padEnd(2, '0'));
  if (!Number.isSafeInteger(n) || n <= 0) throw Error('Enter a positive amount');
  return n;
};
