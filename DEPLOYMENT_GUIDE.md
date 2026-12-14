# Deployment Guide

## Database

Provision PostgreSQL, set `DATABASE_URL`, and run `alembic upgrade head`. Back up existing data before deployment.

## Backend

Set:

- `APP_ENV=production`
- `SECRET_KEY` to a random value of at least 32 characters
- `DATABASE_URL`
- `FRONTEND_ORIGINS` to exact HTTPS origins
- `COOKIE_SECURE=true`

Serve FastAPI behind HTTPS with uvicorn or a production process manager.

## Frontend

Run `npm ci`, then `npm run build`. Deploy `frontend/dist` on a static host configured to rewrite unknown SPA routes to `index.html`. Set `VITE_API_BASE_URL` to the deployed API origin plus `/api` if needed.

## Static awareness website

Deploy `index.html`, `css`, `js`, and `images` through a static host. No backend is required.

Do not deploy or publish a network capture log containing data from an unapproved network.
