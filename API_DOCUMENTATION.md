# API Documentation

OpenAPI and interactive Swagger documentation are exposed at:

- `http://127.0.0.1:8000/api/docs`
- `http://127.0.0.1:8000/api/openapi.json`

Main route groups:

- `/api/auth` - CSRF, registration, login, logout, sessions, password reset, password change
- `/api/users` - current account and profile
- `/api/dashboard` - database-backed statistics and recommendations
- `/api/lessons`, `/api/progress` - lessons and completion
- `/api/quizzes` - quizzes, submissions, history
- `/api/training` - training scenarios and attempt history
- `/api/achievements`, `/api/certificates` - achievements and verified certificates
- `/api/admin` - role-protected administration
- `/api/ai/analyze-email` - transparent local email rules
- `/api/ai/assistant` - safe local cybersecurity fallback
- `/api/leaderboard` - aggregate rankings without private emails

All session-changing endpoints require `X-CSRF-Token` and the matching CSRF cookie.
