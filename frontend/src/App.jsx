import { Plus, X, Users, Leaf, RefreshCw } from 'lucide-react';
import useSharedSpace from './hooks/useSharedSpace';
import Brand from './components/Brand';
import Auth from './components/Auth';
import Sidebar from './components/Sidebar';
import SummaryCards from './components/SummaryCards';
import ShoppingList from './components/ShoppingList';
import BalanceList from './components/BalanceList';
import TransactionHistory from './components/TransactionHistory';
import AppDialogs from './components/AppDialogs';

export default function App() {
  const {
    session,
    groups,
    gid,
    setGid,
    group,
    tab,
    setTab,
    error,
    setError,
    notice,
    setNotice,
    modal,
    setModal,
    busy,
    selected,
    setSelected,
    online,
    mutate,
    person,
    logout,
    activeItems,
    bought,
    youOwe,
    owed,
    netBalance,
    actions,
  } = useSharedSpace();
  if (!session)
    return (
      <div className="auth-layout">
        <Brand />
        <Auth error={error} busy={busy} onSubmit={actions.signIn} />
      </div>
    );
  return (
    <div className="app-shell">
      <Sidebar
        groups={groups}
        gid={gid}
        setGid={setGid}
        setSelected={setSelected}
        setModal={setModal}
        tab={tab}
        setTab={setTab}
        activeItems={activeItems}
        user={session.user}
        logout={logout}
      />
      <main>
        <header className="topbar">
          <span>
            <span className="muted">Your spaces</span>
            <span className="slash">/</span>
            {group?.name || 'Your groups'}
          </span>
          {!online && (
            <span className="sync offline">
              <RefreshCw size={13} />
              Connection interrupted
            </span>
          )}
        </header>
        <div className="content">
          {error && (
            <div role="alert" className="alert">
              {error}
              <button aria-label="Dismiss error" onClick={() => setError('')}>
                <X size={16} />
              </button>
            </div>
          )}
          {notice && (
            <div role="status" className="notice">
              {notice}
              <button aria-label="Dismiss notification" onClick={() => setNotice('')}>
                <X size={16} />
              </button>
            </div>
          )}
          {!gid ? (
            <div className="welcome card">
              <Leaf size={48} />
              <h1>Your groups</h1>
              <button className="primary" onClick={() => setModal({ type: 'group' })}>
                <Plus size={18} /> Create a group
              </button>
              <button className="secondary join-welcome" onClick={() => setModal({ type: 'join' })}>
                <Users size={18} /> Join group
              </button>
            </div>
          ) : !group ? (
            <p role="status">Loading…</p>
          ) : (
            <>
              <section className="page-heading">
                <div>
                  <h1>
                    {tab === 'shopping'
                      ? 'Shopping list'
                      : tab === 'balances'
                        ? 'Expenses & balances'
                        : 'Activity'}
                  </h1>
                </div>
                <button
                  className="secondary group-id-button"
                  onClick={() =>
                    setModal({ type: 'invite', code: group.join_code, name: group.name })
                  }
                >
                  <Users size={17} /> Group ID
                </button>
              </section>
              <SummaryCards
                itemCount={activeItems.length}
                youOwe={youOwe}
                owed={owed}
                netBalance={netBalance}
              />
              <div className="group-strip">
                <div className="avatar-stack">
                  {group.members.map((m, i) => (
                    <span key={m.id} className={'avatar color-' + (i % 3)} title={m.name}>
                      {m.name[0]}
                    </span>
                  ))}
                </div>
                <span>
                  {group.members.map((m) => (m.id === session.user.id ? 'You' : m.name)).join(', ')}
                </span>
              </div>
              {tab === 'shopping' && (
                <ShoppingList
                  activeItems={activeItems}
                  bought={bought}
                  selected={selected}
                  setSelected={setSelected}
                  setModal={setModal}
                  busy={busy}
                  mutate={mutate}
                  user={session.user}
                  person={person}
                />
              )}
              {tab === 'balances' && (
                <BalanceList
                  balances={group.balances}
                  userId={session.user.id}
                  person={person}
                  onAdd={() => setModal({ type: 'expense' })}
                  onRepay={(debt) => setModal({ type: 'repay', debt })}
                />
              )}
              {tab === 'history' && (
                <TransactionHistory
                  key={gid}
                  group={group}
                  person={person}
                  onAdd={() => setModal({ type: 'expense' })}
                />
              )}
            </>
          )}
        </div>
      </main>
      <AppDialogs
        modal={modal}
        group={group}
        user={session.user}
        busy={busy}
        error={error}
        actions={actions}
        person={person}
        onClose={() => {
          if (!busy) setModal(null);
        }}
      />
    </div>
  );
}
