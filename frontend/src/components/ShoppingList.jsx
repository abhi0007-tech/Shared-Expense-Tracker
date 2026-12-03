import { Plus, Check, ShoppingBag, Pencil, Trash2 } from 'lucide-react';
export default function ShoppingList({
  activeItems,
  bought,
  selected,
  setSelected,
  setModal,
  busy,
  mutate,
  user,
  person,
}) {
  return (
    <section className="card list-card">
      <div className="section-heading">
        <div>
          <h2>
            Items <span className="pill">{activeItems.length} items</span>
          </h2>
        </div>
        <button className="primary" onClick={() => setModal({ type: 'item' })}>
          <Plus size={18} /> Add item
        </button>
      </div>
      {activeItems.length === 0 && (
        <div className="empty">
          <ShoppingBag size={40} />
          <h3>No items yet</h3>
        </div>
      )}
      <div className="items">
        {activeItems.map((item) => (
          <div className="item" key={item.id}>
            <input
              aria-label={'Select ' + item.name + ' for purchase'}
              type="checkbox"
              checked={selected.includes(item.id)}
              onChange={(e) =>
                setSelected((s) =>
                  e.target.checked ? [...s, item.id] : s.filter((id) => id !== item.id),
                )
              }
            />
            <span className="item-art">
              <ShoppingBag size={22} />
            </span>
            <div className="item-description">
              <strong>{item.name}</strong>
              <small>{item.quantity}</small>
            </div>
            <div className="claim">
              {item.claimed_by ? (
                <>
                  <span className="claim-tag">
                    {item.claimed_by === user.id
                      ? 'Claimed by you'
                      : person(item.claimed_by) + ' claimed'}
                  </span>
                  {item.claimed_by === user.id && (
                    <button
                      disabled={busy}
                      className="text-button"
                      onClick={() => mutate('/items/' + item.id + '/release')}
                    >
                      Release
                    </button>
                  )}
                </>
              ) : (
                <button
                  disabled={busy}
                  className="claim-button"
                  onClick={() => mutate('/items/' + item.id + '/claim')}
                >
                  I’ll get this
                </button>
              )}
            </div>
            <div className="item-actions">
              <button
                className="icon-button"
                title="Edit item"
                aria-label={'Edit ' + item.name}
                onClick={() => setModal({ type: 'item', item })}
              >
                <Pencil size={16} />
              </button>
              <button
                disabled={busy}
                className="icon-button"
                title="Mark bought without expense"
                aria-label={'Mark ' + item.name + ' bought'}
                onClick={() => mutate('/items/' + item.id + '/bought')}
              >
                <Check size={17} />
              </button>
              <button
                className="icon-button"
                title="Remove item"
                aria-label={'Remove ' + item.name}
                onClick={() => setModal({ type: 'delete', item })}
              >
                <Trash2 size={16} />
              </button>
            </div>
          </div>
        ))}
      </div>
      <div className="list-footer">
        <span>
          {selected.length ? selected.length + ' selected' : 'Select items to record a purchase'}
        </span>
        <button
          disabled={!selected.length || busy}
          className="primary"
          onClick={() =>
            setModal({ type: 'purchase', request_id: crypto.randomUUID(), item_ids: [...selected] })
          }
        >
          <Check size={17} /> Bought & paid
        </button>
      </div>
      {bought.length > 0 && (
        <details className="bought">
          <summary>Bought · {bought.length}</summary>
          {bought.map((i) => (
            <div key={i.id}>
              <Check size={15} />
              <span>{i.name}</span>
              <small>{i.expense_id ? 'Expense recorded' : 'Bought · no expense'}</small>
            </div>
          ))}
        </details>
      )}
    </section>
  );
}
