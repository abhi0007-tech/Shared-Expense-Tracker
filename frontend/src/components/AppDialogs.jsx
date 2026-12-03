import { Copy } from 'lucide-react';
import Modal from './Modal';
import ExpenseForm from './ExpenseForm';
import { money } from '../utils/money';
import { localDate } from '../utils/dates';

function submitForm(handler) {
  return (event) => {
    event.preventDefault();
    handler(new FormData(event.currentTarget));
  };
}

function CreateGroupForm({ busy, onSubmit }) {
  return (
    <form onSubmit={submitForm((data) => onSubmit(data.get('name')))}>
      <label>
        Group name
        <input autoFocus name="name" required maxLength={100} placeholder="The Mango House" />
      </label>
      <button disabled={busy} className="primary full">
        Create group
      </button>
    </form>
  );
}

function JoinGroupForm({ busy, onSubmit }) {
  return (
    <form onSubmit={submitForm((data) => onSubmit(data.get('code')))}>
      <label>
        Group ID
        <input
          autoFocus
          className="join-code-input"
          name="code"
          required
          minLength={6}
          maxLength={6}
          autoComplete="off"
          autoCapitalize="characters"
          spellCheck={false}
          placeholder="ABC234"
        />
      </label>
      <button disabled={busy} className="primary full">
        Join group
      </button>
    </form>
  );
}

function ItemForm({ item, busy, onSubmit }) {
  return (
    <form
      onSubmit={submitForm((data) =>
        onSubmit({ name: data.get('name'), quantity: data.get('quantity') }),
      )}
    >
      <label>
        Item name
        <input
          autoFocus
          name="name"
          required
          maxLength={100}
          defaultValue={item?.name}
          placeholder="Oat milk"
        />
      </label>
      <label>
        Quantity or note
        <input
          name="quantity"
          required
          maxLength={80}
          defaultValue={item?.quantity || '1'}
          placeholder="2 cartons"
        />
      </label>
      <button disabled={busy} className="primary full">
        {item ? 'Save changes' : 'Add to the list'}
      </button>
    </form>
  );
}

function RepaymentForm({ debt, person, busy, onSubmit }) {
  return (
    <form
      onSubmit={submitForm((data) =>
        onSubmit({ amount: data.get('amount'), occurred_on: data.get('occurred_on') }),
      )}
    >
      <p>
        You owe {person(debt.to_id)} <strong>{money(debt.amount)}</strong>.
      </p>
      <label>
        Amount already repaid (₹)
        <input
          autoFocus
          name="amount"
          required
          type="number"
          min="0.01"
          step="0.01"
          max={debt.amount / 100}
          defaultValue={debt.amount / 100}
        />
      </label>
      <label>
        Date
        <input name="occurred_on" type="date" required defaultValue={localDate()} />
      </label>
      <p className="form-hint">This records a payment made outside Shared Space.</p>
      <button disabled={busy} className="primary full">
        Record repayment
      </button>
    </form>
  );
}

export default function AppDialogs({ modal, group, user, busy, error, actions, person, onClose }) {
  if (!modal) return null;
  const titles = {
    group: 'Create a group',
    item: modal.item ? 'Edit shopping item' : 'Add item',
    invite: 'Share your group ID',
    join: 'Join a group',
    expense: 'Record a shared expense',
    purchase: 'Bought & paid',
    repay: 'Record a repayment',
    delete: 'Remove this item?',
  };
  let content;
  switch (modal.type) {
    case 'group':
      content = <CreateGroupForm busy={busy} onSubmit={actions.createGroup} />;
      break;
    case 'join':
      content = <JoinGroupForm busy={busy} onSubmit={actions.joinGroup} />;
      break;
    case 'invite':
      content = (
        <div>
          <label>
            Group ID
            <input className="join-code-input" readOnly value={modal.code} />
          </label>
          <p className="form-hint">Anyone with this ID can join {modal.name}.</p>
          <button className="primary full" onClick={actions.copyGroupId}>
            <Copy size={17} /> Copy group ID
          </button>
        </div>
      );
      break;
    case 'item':
      content = <ItemForm item={modal.item} busy={busy} onSubmit={actions.saveItem} />;
      break;
    case 'delete':
      content = (
        <div>
          <p>Remove “{modal.item.name}” from your shopping list?</p>
          <button disabled={busy} className="primary full" onClick={actions.removeItem}>
            Remove item
          </button>
        </div>
      );
      break;
    case 'repay':
      content = (
        <RepaymentForm
          debt={modal.debt}
          person={person}
          busy={busy}
          onSubmit={actions.recordRepayment}
        />
      );
      break;
    default:
      content = (
        <ExpenseForm
          key={modal.request_id || modal.type}
          group={group}
          user={user}
          busy={busy}
          purchase={modal.type === 'purchase'}
          onSubmit={actions.saveExpense}
          locked={!!modal.body}
        />
      );
  }
  return (
    <Modal title={titles[modal.type]} onClose={onClose}>
      <div className="modal-error" role="alert">
        {error}
      </div>
      {content}
    </Modal>
  );
}
