# Student Mentoring & Career Support: Frontend

Vue 3, Vue Router, Pinia and Bootstrap 5 (CSS only). Everything runs on in-memory dummy data, with no backend or storage.

## Run it

Requires Node.js 20.19+ or 22.12+.

```sh
cd frontend
npm install
npm run dev
```

Open the URL Vite prints. To make a production build, run `npm run build`.

## Demo logins

The login page lists one-click demo accounts for every role and state. Any password works, and any 6-digit OTP works during registration.

| Role | Email | Shows |
| --- | --- | --- |
| Mentee | `21f1000123@ds.study.iitm.ac.in` | Matched with a mentor |
| Mentee | `22f1000311@ds.study.iitm.ac.in` | No mentor, 2 open requests |
| Mentee | `24f1000111@ds.study.iitm.ac.in` | Account under review |
| Mentee | `24f1000555@ds.study.iitm.ac.in` | Registration rejected |
| Mentor | `rahul.v@alumni.iitm.ac.in` | Active mentee, extra-capacity prompt |
| Mentor | `meera.j@alumni.iitm.ac.in` | No mentee, 1 incoming request |
| Mentor | `anil.r@alumni.iitm.ac.in` | Mentee has asked to end |
| Admin | `admin@study.iitm.ac.in` | Admin console |

This is UI only: there is no backend and nothing is saved. Changes stay in memory, so actions carry across roles while you click around (approve a registration as admin, then log in as that student). Refreshing the page logs you out and restores the original dummy data. Chat works the same way: messages appear for the other person when you log in as them, with no live delivery.

## Project layout

```
src/
  constants/enums.js   Enums from the ER and class diagrams
  data/seed.js         Dummy data, shaped like the ER tables
  stores/platform.js   Dummy data state and UI actions
  router/index.js      Routes and role/status guards
  layouts/             Public and dashboard page frames
  components/          Shared pieces, plus admin/, mentee/ and mentor/ modals
  views/               Pages: public/, mentee/, mentor/, admin/, shared/
  assets/theme.css     Bootstrap theme overrides
```

## Connecting the backend

Views only talk to `stores/platform.js`. Replace each store action with an API call and load the data from the server, then delete `data/seed.js`. Field names already match the ER diagram.
