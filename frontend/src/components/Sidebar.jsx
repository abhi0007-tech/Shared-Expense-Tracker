import { ShoppingBasket, Wallet, History, Plus, LogOut, Users } from 'lucide-react';
import Brand from './Brand';
export default function Sidebar({
  groups,
  gid,
  setGid,
  setSelected,
  setModal,
  tab,
  setTab,
  activeItems,
  user,
  logout,
}) {
  return (
    <aside className="sidebar">
      <Brand />
      <label className="sr-only" htmlFor="group-select">
        Current group
      </label>
      <select
        id="group-select"
        value={gid || ''}
        onChange={(e) => {
          if (e.target.value === 'new') {
            setModal({ type: 'group' });
            return;
          }
          if (e.target.value === 'join') {
            setModal({ type: 'join' });
            return;
          }
          setGid(Number(e.target.value));
          setSelected([]);
        }}
      >
        <option value="" disabled>
          Choose a group
        </option>
        {groups.map((g) => (
          <option key={g.id} value={g.id}>
            {g.name}
          </option>
        ))}
        <option value="new">+ Create a new group</option>
        <option value="join">Join with group ID</option>
      </select>
      <button className="text-button new-group" onClick={() => setModal({ type: 'group' })}>
        <Plus size={16} /> Create a group
      </button>
      <button className="text-button join-group" onClick={() => setModal({ type: 'join' })}>
        <Users size={16} /> Join group
      </button>
      <nav>
        {[
          ['shopping', ShoppingBasket, 'Shopping list'],
          ['balances', Wallet, 'Expenses & balances'],
          ['history', History, 'Activity'],
        ].map(([id, Icon, label]) => (
          <button
            key={id}
            className={tab === id ? 'nav-item active' : 'nav-item'}
            onClick={() => setTab(id)}
          >
            <Icon size={20} />
            {label}
            {id === 'shopping' && activeItems.length > 0 && (
              <span className="count">{activeItems.length}</span>
            )}
          </button>
        ))}
      </nav>
      <div className="profile">
        <span className="avatar">{user.name[0]}</span>
        <div>
          <strong>{user.name}</strong>
          <small>{user.username ? '@' + user.username : 'Your personal account'}</small>
        </div>
        <button title="Sign out" aria-label="Sign out" className="icon-button" onClick={logout}>
          <LogOut size={18} />
        </button>
      </div>
    </aside>
  );
}
