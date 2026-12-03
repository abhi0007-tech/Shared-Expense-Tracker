import { ShoppingBasket } from 'lucide-react';
import { signedMoney, balanceTone } from '../utils/money';
export default function SummaryCards({ itemCount, youOwe, owed, netBalance }) {
  return (
    <div className="summary-grid">
      <div className="stat card">
        <span className="stat-icon peach">
          <ShoppingBasket size={22} />
        </span>
        <div>
          <span>On the list</span>
          <strong>{itemCount}</strong>
        </div>
      </div>
      <div className="stat card">
        <div>
          <span>You owe</span>
          <strong className={balanceTone(-youOwe)}>{signedMoney(-youOwe)}</strong>
        </div>
      </div>
      <div className="stat card">
        <div>
          <span>Owed to you</span>
          <strong className={balanceTone(owed)}>{signedMoney(owed)}</strong>
        </div>
      </div>
      <div className="stat card">
        <div>
          <span>Net balance</span>
          <strong className={balanceTone(netBalance)}>{signedMoney(netBalance)}</strong>
        </div>
      </div>
    </div>
  );
}
