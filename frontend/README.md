# Student Mentoring & Career Support: Frontend

Vue 3, Vue Router, Pinia and Bootstrap 5 (CSS only), connected to the FastAPI backend in `../backend`.

## Run it

Requires Node.js 20.19+ or 22.12+, and the backend running (see `../backend/README.md`).

```sh
cd frontend
npm install
npm run dev
```

Open the URL Vite prints. In development, Vite forwards every `/api` request to the backend at `http://localhost:8000`. Set `VITE_API_PROXY` if the backend runs elsewhere.

## Production build

```sh
npm run build
```

This writes static files to `dist/`. The app calls the API at `/api` on the same domain by default, so serve `dist/` and the backend behind one domain (for example, a reverse proxy sending `/api` to the backend). To call an API on another domain, build with `VITE_API_URL=https://api.example.com/api` and add the frontend's address to the backend's `CORS_ORIGINS`. Serve `index.html` for every unknown path, because the app uses browser history routes. See `.env.example`.

## How it talks to the API

- `src/api/client.js` sends the requests, adds the login token, and turns the backend's error replies into `ApiError` with `code` and `message`.
- `src/stores/platform.js` loads each role's data from the API and exposes it to the pages. Every change calls the API, then reloads what changed. Data refreshes every 15 seconds, and an open chat every 4 seconds.
- The login token lives in `sessionStorage`, or in `localStorage` with "Remember me". An expired or revoked login sends the user back to the login page.

## Development logins

The backend starts with one admin from its `.env` (`ADMIN_EMAIL` / `ADMIN_PASSWORD`). Everyone else signs up through the app; in development, verification codes and temporary passwords are saved in `backend/outbox/` instead of being emailed.

The login page shows a "Try a demo account" panel in development builds only. It fills in an email from the backend's test data (`backend/tests/demo_data.py`), which works only if that data was loaded into your local database.

## Project layout

```
src/
  api/client.js        API requests, login token and error handling
  constants/enums.js   Enums from the ER and class diagrams
  stores/platform.js   Data from the API and the actions that change it
  router/index.js      Routes and role/status guards
  layouts/             Public and dashboard page frames
  components/          Shared pieces, plus admin/, chat/, mentee/ and mentor/ components
  views/               Pages: public/, mentee/, mentor/, admin/, shared/
  assets/theme.css     Bootstrap theme overrides
```
