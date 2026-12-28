# Demo authentication

The API exposes a small email/password login flow for the standalone prototype.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/v1/auth/login` | Verify credentials and set the auth cookie |
| POST | `/api/v1/auth/logout` | Clear the auth cookie in the browser |
| GET | `/api/v1/auth/me` | Return the authenticated user's ID, name, email and role |

The cookie is HTTP-only, uses SameSite=Lax, and expires with the configured token lifetime. The token is signed with HS256. Passwords are stored as Argon2 hashes; plaintext passwords are never stored.

## Configuration

Set these backend environment variables:

- `AUTH_SECRET_KEY`: long, random secret used to sign tokens. Replace the development default.
- `AUTH_TOKEN_EXPIRE_MINUTES`: token lifetime (default 480).
- `AUTH_COOKIE_NAME`: cookie name (default `judge_panel_token`).
- `AUTH_COOKIE_SECURE`: set to `true` behind HTTPS. Set to `false` only for local HTTP development.

## Provision demo accounts

There is intentionally no public registration endpoint. Admin accounts use the existing `admins` table. Judge accounts use the existing `judges` table with the new nullable `password_hash` column.

Generate a hash from the backend directory:

```bash
python -c 'from app.core.security import hash_password; print(hash_password("replace-with-a-demo-password"))'
```

Store the resulting hash in the appropriate account's `password_hash` column, and ensure the account has an email address. Do not store the plaintext password. Apply the schema migration first:

```bash
alembic upgrade head
```

## Prototype limitations

This is deliberately a lightweight prototype, not the production authentication design. Logout clears the browser cookie; a copied token remains valid until expiry. There is no server-side revocation, refresh-token rotation, password reset, public registration, or dedicated CSRF token mechanism. SameSite=Lax is a baseline browser mitigation, not a complete CSRF design. Keep this implementation isolated and replace it when integrating with the main website's established authentication system.
