# MIRAI authentication and workspace ownership

- SQLite stores each account under a unique ID and normalized email. Passwords use salted scrypt hashes.
- An HTTP-only, SameSite session cookie holds an opaque token. SQLite stores its hash and expiry. Sign-out revokes the active session.
- Authenticated routes obtain the owner ID from the session. Client input never determines workspace ownership.
- Write requests need the same-origin request header. Set `AUTH_SECURE_COOKIE=true` behind an HTTPS reverse proxy.
- Workspace ownership transfers run offline with server file access and create a backup first. New registrations never claim older data by email.
