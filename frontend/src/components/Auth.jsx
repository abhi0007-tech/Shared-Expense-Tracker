import { useState } from 'react';

export default function Auth({ error, busy, onSubmit }) {
  const [signup, setSignup] = useState(true);
  return (
    <section className="auth-form">
      <div>
        <h1>{signup ? 'Create an account' : 'Sign in'}</h1>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const data = Object.fromEntries(new FormData(e.currentTarget));
            onSubmit(data, signup);
          }}
        >
          {signup && (
            <label>
              Your name
              <input name="name" required maxLength={80} autoComplete="name" placeholder="Alex" />
            </label>
          )}
          <label>
            Username
            <input
              name="username"
              required
              minLength={3}
              maxLength={32}
              pattern="[A-Za-z0-9][A-Za-z0-9._-]*"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              placeholder="e.g. alex_21"
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              required
              minLength={8}
              maxLength={128}
              autoComplete={signup ? 'new-password' : 'current-password'}
              placeholder="At least 8 characters"
            />
          </label>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <button className="primary full" disabled={busy}>
            {busy ? 'Just a moment…' : signup ? 'Create your account' : 'Sign in'}
          </button>
        </form>
        <p className="auth-switch">
          {signup ? 'Already have an account?' : 'New here?'}{' '}
          <button className="text-button" onClick={() => setSignup(!signup)}>
            {signup ? 'Sign in' : 'Create an account'}
          </button>
        </p>
      </div>
    </section>
  );
}
