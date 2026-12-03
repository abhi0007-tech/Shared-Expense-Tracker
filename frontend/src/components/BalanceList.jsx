import { Plus, Check } from 'lucide-react';
import { money, signedMoney, balanceTone } from '../utils/money';
export default function BalanceList({ balances, userId, person, onAdd, onRepay }) {
  const yours = balances.filter((b) => b.from_id === userId || b.to_id === userId),
    others = balances.filter((b) => b.from_id !== userId && b.to_id !== userId);
  return (
    <section className="card list-card">
      <div className="section-heading">
        <h2>Your balances</h2>
        <button className="primary" onClick={onAdd}>
          <Plus size={18} /> Add expense
        </button>
      </div>
      {!yours.length && (
        <div className="empty">
          <Check size={36} />
          <h3>You are settled up</h3>
        </div>
      )}
      {yours.map((b) => {
        const owing = b.from_id === userId,
          other = owing ? b.to_id : b.from_id,
          amount = owing ? -b.amount : b.amount;
        return (
          <div className={'balance-row ' + balanceTone(amount)} key={b.from_id + '-' + b.to_id}>
            <span className="avatar">{person(other)[0]}</span>
            <div>
              <strong>{owing ? 'You owe ' + person(other) : person(other) + ' owes you'}</strong>
            </div>
            <strong className={'balance-amount ' + balanceTone(amount)}>
              {signedMoney(amount)}
            </strong>
            {owing && (
              <button className="secondary" onClick={() => onRepay(b)}>
                Record repayment
              </button>
            )}
          </div>
        );
      })}
      {!!others.length && (
        <>
          <div className="section-heading other-balances">
            <h2>Other group balances</h2>
          </div>
          {others.map((b) => (
            <div className="balance-row balance-neutral" key={b.from_id + '-' + b.to_id}>
              <div>
                <strong>
                  {person(b.from_id)} owes {person(b.to_id)}
                </strong>
              </div>
              <strong className="balance-amount balance-neutral">{money(b.amount)}</strong>
            </div>
          ))}
        </>
      )}
    </section>
  );
}
