import { useEffect, useState, useRef } from 'react';
import { request } from '../api/client';
import { paise } from '../utils/money';
import { readSession, saveSession, clearSession } from '../utils/session';

export default function useSharedSpace() {
  const [session, setSession] = useState(readSession);
  const [groups, setGroups] = useState([]);
  const [gid, setGid] = useState(null);
  const [group, setGroup] = useState(null);
  const [tab, setTab] = useState('shopping');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [modal, setModal] = useState(null);
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState([]);
  const [online, setOnline] = useState(true);
  const currentGid = useRef(gid);
  currentGid.current = gid;
  const refreshEpoch = useRef(0);
  const refreshSequence = useRef(0);
  const lastAppliedRefresh = useRef(0);
  const pendingWrites = useRef(0);
  async function api(path, method = 'GET', data) {
    const writing = method !== 'GET';
    if (writing) {
      pendingWrites.current++;
      refreshEpoch.current++;
    }
    try {
      return await request(path, session?.token, method, data);
    } finally {
      if (writing) {
        pendingWrites.current--;
        refreshEpoch.current++;
      }
    }
  }

  async function loadGroups() {
    const list = await api('/groups');
    setGroups(list);
    setGid((current) => current ?? list[0]?.id ?? null);
  }
  async function refresh() {
    if (!gid || pendingWrites.current) return;
    const id = gid,
      epoch = refreshEpoch.current,
      sequence = ++refreshSequence.current;
    const isCurrent = () =>
      currentGid.current === id &&
      refreshEpoch.current === epoch &&
      !pendingWrites.current &&
      sequence > lastAppliedRefresh.current;
    try {
      const g = await api('/groups/' + id);
      // An older poll must never undo the fresh response fetched after a save.
      if (isCurrent()) {
        lastAppliedRefresh.current = sequence;
        setGroup(g);
        setOnline(true);
        setSelected((s) => s.filter((i) => g.items.some((x) => x.id === i && !x.bought)));
      }
    } catch (e) {
      if (isCurrent()) throw e;
    }
  }
  useEffect(() => {
    if (!session) return;
    let active = true;
    (async () => {
      try {
        const invite = new URLSearchParams(location.search).get('invite');
        if (invite) {
          const g = await api('/invites/' + encodeURIComponent(invite), 'POST');
          if (active) setGid(g.id);
          history.replaceState({}, '', '/');
          setNotice('Group joined');
        }
        await loadGroups();
      } catch (e) {
        setError(e.message);
      }
    })();
    return () => {
      active = false;
    };
  }, [session]);
  useEffect(() => {
    if (!session || session.user.username) return;
    let active = true;
    const token = session.token;
    api('/me')
      .then((user) => {
        if (!active) return;
        setSession((current) => {
          if (current?.token !== token) return current;
          const next = { ...current, user };
          saveSession(next);
          return next;
        });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [session?.token]);
  useEffect(() => {
    if (!session || !gid) return;
    refreshEpoch.current++;
    setGroup(null);
    refresh().catch((e) => setError(e.message));
    const update = () => refresh().catch(() => setOnline(false));
    const onVisible = () => {
      if (document.visibilityState === 'visible') update();
    };
    const t = setInterval(update, 3000);
    window.addEventListener('focus', update);
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      clearInterval(t);
      refreshEpoch.current++;
      window.removeEventListener('focus', update);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [gid, session]);
  async function perform(fn) {
    setError('');
    setBusy(true);
    try {
      await fn();
      return true;
    } catch (e) {
      setError(e.message);
      return false;
    } finally {
      setBusy(false);
    }
  }
  async function mutate(path, data, method = 'POST') {
    return perform(async () => {
      await api('/groups/' + gid + path, method, data);
      await refresh();
    });
  }
  const netBalance = (group?.balances || []).reduce(
    (sum, b) =>
      sum +
      (b.to_id === session?.user.id ? b.amount : 0) -
      (b.from_id === session?.user.id ? b.amount : 0),
    0,
  );
  const person = (id) => group?.members.find((m) => m.id === id)?.name || 'Member';
  function logout() {
    clearSession();
    setSession(null);
    setGroup(null);
    setGid(null);
    setGroups([]);
  }

  const activeItems = group?.items.filter((i) => !i.bought) || [],
    bought = group?.items.filter((i) => i.bought) || [];
  const youOwe =
    group?.balances
      .filter((b) => b.from_id === session?.user.id)
      .reduce((s, b) => s + b.amount, 0) || 0;
  const owed =
    group?.balances.filter((b) => b.to_id === session?.user.id).reduce((s, b) => s + b.amount, 0) ||
    0;
  const actions = {
    signIn: (data, signup) =>
      perform(async () => {
        const next = await api(signup ? '/signup' : '/login', 'POST', data);
        saveSession(next);
        setSession(next);
      }),
    createGroup: (name) =>
      perform(async () => {
        const next = await api('/groups', 'POST', { name });
        await loadGroups();
        setGid(next.id);
        setModal({ type: 'invite', code: next.join_code, name: next.name });
      }),
    joinGroup: (code) =>
      perform(async () => {
        const next = await api('/groups/join', 'POST', { code });
        await loadGroups();
        setGid(next.id);
        setSelected([]);
        setModal(null);
        setNotice('You joined ' + next.name);
      }),
    copyGroupId: () =>
      perform(async () => {
        await navigator.clipboard.writeText(modal.code);
        setNotice('Group ID copied');
        setModal(null);
      }),
    saveItem: async (data) => {
      if (
        await mutate(
          '/items' + (modal.item ? '/' + modal.item.id : ''),
          data,
          modal.item ? 'PATCH' : 'POST',
        )
      )
        setModal(null);
    },
    removeItem: async () => {
      if (await mutate('/items/' + modal.item.id, null, 'DELETE')) setModal(null);
    },
    recordRepayment: (data) =>
      perform(async () => {
        await api('/groups/' + gid + '/repayments', 'POST', {
          from_id: session.user.id,
          to_id: modal.debt.to_id,
          ...data,
          amount: paise(data.amount),
        });
        await refresh();
        setModal(null);
        setNotice('Repayment recorded');
      }),
    saveExpense: (data) =>
      perform(async () => {
        const purchase = modal.type === 'purchase';
        const body = modal.body || {
          ...data,
          ...(purchase ? { request_id: modal.request_id, item_ids: modal.item_ids } : {}),
        };
        if (purchase) setModal((current) => ({ ...current, body }));
        await api('/groups/' + gid + (purchase ? '/purchase' : '/expenses'), 'POST', body);
        await refresh();
        setSelected([]);
        setModal(null);
        setNotice('Saved');
      }),
  };
  return {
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
  };
}
