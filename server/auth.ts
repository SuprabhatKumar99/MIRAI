import { createHash, randomBytes, randomUUID, scrypt, timingSafeEqual } from 'node:crypto';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import type { Request, Response } from 'express';

export interface Account {
  uid: string;
  email: string;
  displayName: string;
}

interface Credentials extends Account {
  salt: string;
  password_hash: string;
}

const COOKIE = 'mirai_session';
const SESSION_MS = 7 * 24 * 60 * 60 * 1000;
const WINDOW_MS = 10 * 60 * 1000;
const MAX_ATTEMPTS = 40;
const COOKIE_OPTIONS = { httpOnly: true, sameSite: 'lax', path: '/' } as const;
const DUMMY_SALT = randomBytes(16).toString('hex');
const DUMMY_HASH = Buffer.alloc(64);

const stateDir = path.resolve(process.env.CTF_STATE_DIR?.trim() || '.mirai-state');
mkdirSync(stateDir, { recursive: true, mode: 0o700 });
const db = new DatabaseSync(path.join(stateDir, 'auth.sqlite'));
db.exec(
  'PRAGMA busy_timeout = 5000; PRAGMA foreign_keys = ON; PRAGMA journal_mode = WAL;' +
  'CREATE TABLE IF NOT EXISTS users (' +
    'uid TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL, ' +
    'salt TEXT NOT NULL, password_hash TEXT NOT NULL' +
  ') STRICT;' +
  'CREATE TABLE IF NOT EXISTS sessions (' +
    'token_hash TEXT PRIMARY KEY, uid TEXT NOT NULL REFERENCES users(uid) ON DELETE CASCADE, ' +
    'expires_at INTEGER NOT NULL' +
  ') STRICT;' +
  'CREATE INDEX IF NOT EXISTS sessions_expiration ON sessions(expires_at);' +
  'CREATE TABLE IF NOT EXISTS auth_attempts (' +
    'address TEXT PRIMARY KEY, window_start INTEGER NOT NULL, attempts INTEGER NOT NULL' +
  ') STRICT;'
);

function fail(statusCode: number, message: string): never {
  throw Object.assign(new Error(message), { statusCode });
}

function hashPassword(password: string, salt: string): Promise<Buffer> {
  return new Promise((resolve, reject) => {
    scrypt(password, Buffer.from(salt, 'hex'), 64, { N: 32768, r: 8, p: 1, maxmem: 64 * 1024 * 1024 },
      (err, hash) => err ? reject(err) : resolve(hash));
  });
}

function tokenDigest(token: string) {
  return createHash('sha256').update(token).digest('hex');
}

function requestToken(req: Request) {
  const result = /(?:^|;\s*)mirai_session=([A-Za-z0-9_-]{43})(?:;|$)/.exec(req.headers.cookie || '');
  return result?.[1];
}

function secureCookie(req: Request) {
  return req.secure || process.env.AUTH_SECURE_COOKIE === 'true';
}

export function limitAuthAttempts(req: Request) {
  const now = Date.now();
  const windowStart = Math.floor(now / WINDOW_MS) * WINDOW_MS;
  db.prepare('DELETE FROM auth_attempts WHERE window_start < ?').run(windowStart);
  const row = db.prepare(
    'INSERT INTO auth_attempts (address, window_start, attempts) VALUES (?, ?, 1) ' +
    'ON CONFLICT(address) DO UPDATE SET attempts = auth_attempts.attempts + 1 RETURNING attempts'
  ).get(req.ip || req.socket.remoteAddress || 'unknown', windowStart);
  if (Number(row?.attempts) > MAX_ATTEMPTS) {
    fail(429, 'Too many sign-in or registration attempts. Try again in a few minutes.');
  }
}

export function accountByEmail(email: string): Account | undefined {
  return db.prepare(
    'SELECT uid, email, display_name AS displayName FROM users WHERE email = ?'
  ).get(email.trim().toLowerCase()) as unknown as Account | undefined;
}

export async function authenticate(input: unknown, register: boolean): Promise<Account> {
  const body = (input ?? {}) as Record<string, unknown>;
  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  const password = typeof body.password === 'string' ? body.password : '';
  if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    fail(400, 'Enter a valid email address.');
  }
  if (!password || password.length > 128 || (register && password.length < 12)) {
    fail(400, register ? 'Use a password with 12 to 128 characters.' : 'Enter your password.');
  }

  if (register) {
    const displayName = typeof body.displayName === 'string' ? body.displayName.trim() : '';
    if (displayName.length > 80) fail(400, 'Use a name with 80 characters or fewer.');
    const account = { uid: randomUUID(), email, displayName: displayName || email.split('@')[0].slice(0, 80) };
    const salt = randomBytes(16).toString('hex');
    const hash = await hashPassword(password, salt);
    const result = db.prepare(
      'INSERT INTO users (uid, email, display_name, salt, password_hash) VALUES (?, ?, ?, ?, ?) ' +
      'ON CONFLICT(email) DO NOTHING'
    ).run(account.uid, email, account.displayName, salt, hash.toString('hex'));
    if (!result.changes) fail(409, 'An account with that email already exists. Sign in instead.');
    return account;
  }

  const user = db.prepare('SELECT uid, email, display_name AS displayName, salt, password_hash FROM users WHERE email = ?')
    .get(email) as unknown as Credentials | undefined;
  const hash = await hashPassword(password, user?.salt ?? DUMMY_SALT);
  const matches = timingSafeEqual(hash, user ? Buffer.from(user.password_hash, 'hex') : DUMMY_HASH);
  if (!user || !matches) fail(401, 'Email or password is incorrect.');
  return { uid: user.uid, email: user.email, displayName: user.displayName };
}

export function readSession(req: Request): Account | undefined {
  const token = requestToken(req);
  if (!token) return undefined;
  return db.prepare(
    'SELECT u.uid, u.email, u.display_name AS displayName FROM sessions s JOIN users u ON u.uid = s.uid ' +
    'WHERE s.token_hash = ? AND s.expires_at > ?'
  ).get(tokenDigest(token), Date.now()) as unknown as Account | undefined;
}

function revokeSession(req: Request) {
  const token = requestToken(req);
  if (token) db.prepare('DELETE FROM sessions WHERE token_hash = ?').run(tokenDigest(token));
}

export function startSession(req: Request, res: Response, account: Account) {
  const now = Date.now();
  const token = randomBytes(32).toString('base64url');
  revokeSession(req);
  db.prepare('DELETE FROM sessions WHERE expires_at <= ?').run(now);
  db.prepare('INSERT INTO sessions (token_hash, uid, expires_at) VALUES (?, ?, ?)')
    .run(tokenDigest(token), account.uid, now + SESSION_MS);
  res.cookie(COOKIE, token, { ...COOKIE_OPTIONS, secure: secureCookie(req), maxAge: SESSION_MS });
}

export function endSession(req: Request, res: Response) {
  revokeSession(req);
  res.clearCookie(COOKIE, { ...COOKIE_OPTIONS, secure: secureCookie(req) });
}
