# Security

## Controls

- Argon2 password hashing
- Signed session and CSRF tokens
- HttpOnly session cookies and configurable Secure cookies
- Exact-origin CORS configuration
- Pydantic input validation
- SQLAlchemy parameterized queries
- Role-based authorization
- Login and password-reset rate limiting
- Security headers for application and Swagger responses
- No packet payload capture or storage

## Secret handling

Never commit `.env`, database credentials, API keys, or reset tokens. Use `.env.example` as the configuration template.

Production requires a strong `SECRET_KEY`, HTTPS frontend origins, and `COOKIE_SECURE=true`.

## Incident and analysis limitations

The email analyzer is rule-based and intentionally does not open links or execute files. The assistant is a safe local fallback unless a separately reviewed provider integration is configured.
