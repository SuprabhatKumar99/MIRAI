import { useState, type FormEvent, type PropsWithChildren } from 'react';
import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { LoadingState } from './LoadingState';
import { ThemeToggle } from './ThemeToggle';
import './authGate.css';

export function AuthGate({ children }: PropsWithChildren) {
  const { user, authReady } = useAuth();
  if (!authReady) return <main className="auth-main"><LoadingState message="Checking your MIRAI session…" /></main>;
  return user ? <>{children}</> : <AccountAccess />;
}

function AccountAccess() {
  const { busy, authError, clearAuthError, signIn, register } = useAuth();
  const [creatingAccount, setCreatingAccount] = useState(false);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const email = String(form.get('email') || '');
    const password = String(form.get('password') || '');
    void (creatingAccount ? register(email, password, String(form.get('displayName') || '')) : signIn(email, password));
  };

  return (
    <div className="auth-shell">
      <header className="auth-header">
        <Link to="/" className="auth-brand"><ArrowLeft size={16} /> MIRAI</Link>
        <ThemeToggle />
      </header>
      <main className="auth-main">
        <section className="card auth-card" aria-labelledby="auth-title">
          <h1 id="auth-title">{creatingAccount ? 'Create your MIRAI account' : 'Sign in to MIRAI'}</h1>
          {authError && <p className="auth-error" role="alert"><AlertCircle size={16} /> {authError}</p>}
          <form className="auth-form" onSubmit={submit}>
            {creatingAccount && (
              <label>Name <span>(optional)</span><input name="displayName" autoComplete="name" maxLength={80} /></label>
            )}
            <label>Email<input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
            <label>
              Password
              <input name="password" type="password" required maxLength={128}
                autoComplete={creatingAccount ? 'new-password' : 'current-password'}
                minLength={creatingAccount ? 12 : undefined}
                aria-describedby={creatingAccount ? 'password-hint' : undefined} />
              {creatingAccount && <span id="password-hint">Use at least 12 characters.</span>}
            </label>
            <button className="btn btn-primary" disabled={busy}>
              {busy && <Loader2 size={16} className="animate-spin" />}
              {creatingAccount ? 'Create account' : 'Sign in'}
            </button>
          </form>
          <button className="btn btn-secondary" type="button" disabled={busy} onClick={() => {
            clearAuthError();
            setCreatingAccount(!creatingAccount);
          }}>
            {creatingAccount ? 'Back to sign in' : 'Create an account'}
          </button>
        </section>
      </main>
    </div>
  );
}
