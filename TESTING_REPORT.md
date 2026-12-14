# Testing Report

## Automated checks already verified

- `python -m pytest -q`: 15 passed.
- Frontend `npm run build`: passed.
- Python `compileall`: passed.
- Frontend npm audit: 0 vulnerabilities.
- Frontend Oxlint is available through `npm run lint`.
- Migration and application test database behavior is covered by pytest.

## Scope of the backend suite

The suite checks authentication, CSRF, authorization, lesson progress, quiz scoring, training feedback, migrations, certificates, AI fallback behavior, leaderboard privacy, and documentation security headers.
