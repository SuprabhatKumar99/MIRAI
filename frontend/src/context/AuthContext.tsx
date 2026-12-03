import React, { createContext, useContext, useEffect, useState } from 'react';
import { requestJson } from '../services/api';

interface Account {
  uid: string;
  email: string;
  displayName: string;
}

type Session = { signed_in: false } | { signed_in: true; user: Account };

interface AuthContextValue {
  user: Account | null;
  authReady: boolean;
  busy: boolean;
  authError: string;
  clearAuthError: () => void;
  signIn: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, displayName: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<React.PropsWithChildren> = ({ children }) => {
  const [user, setUser] = useState<Account | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [authError, setAuthError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    const clearSession = () => setUser(null);
    window.addEventListener('ctf:unauthorized', clearSession);
    requestJson<Session>('/auth/session', { signal: controller.signal }).then((session) => {
      if (!controller.signal.aborted) setUser(session.signed_in ? session.user : null);
    }).catch((err: Error) => {
      if (!controller.signal.aborted) setAuthError(err.message);
    }).finally(() => {
      if (!controller.signal.aborted) setAuthReady(true);
    });
    return () => {
      controller.abort();
      window.removeEventListener('ctf:unauthorized', clearSession);
    };
  }, []);

  const updateSession = async (endpoint: string, options: RequestInit) => {
    setAuthError('');
    setBusy(true);
    try {
      const session = await requestJson<Session>(endpoint, options);
      setUser(session.signed_in ? session.user : null);
    } catch (err) {
      setAuthError((err as Error).message || 'Could not update your session.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthContext.Provider value={{
      user, authReady, busy, authError,
      clearAuthError: () => setAuthError(''),
      signIn: (email, password) =>
        updateSession('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
      register: (email, password, displayName) =>
        updateSession('/auth/register', { method: 'POST', body: JSON.stringify({ email, password, displayName }) }),
      signOut: () => updateSession('/auth/session', { method: 'DELETE' }),
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used within AuthProvider');
  return context;
}
