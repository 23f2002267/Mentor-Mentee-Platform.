# Student Mentoring and Career Support Platform

A web platform that pairs current IITM BS students with IITM BS alumni for one-to-one career, skill and course guidance, with programme administrators overseeing verification, matching and disputes.

Software Engineering project, problem statement PS2. Team Neural_Space (SE-SEP2026-Team-012).

## Project status

| Part | Status |
| --- | --- |
| Frontend UI | Built for all three roles |
| Backend and API | Built (FastAPI and PostgreSQL), see [`backend/README.md`](backend/README.md) |
| Frontend and API | Connected: every screen reads and saves through the API |
| AI assistance | Built for mentees, mentors, administrators and the shared platform assistant |
| Email | Saved to `backend/outbox/` in development; SMTP in production |
| Automated tests | Backend: pytest suite in `backend/tests` |

## Who it's for

| User | Role in the system |
| --- | --- |
| **Mentee** | A current IITM BS student who registers, states their guidance needs and works with a mentor |
| **Mentor** | An IITM BS graduate who volunteers to guide a student |
| **Administrator** | Programme staff who verify accounts, handle pairing exceptions and review feedback |

## Current features

### Public pages
- Landing page, help page and privacy page
- Password login, where the email decides which dashboard opens
- Three-step mentee registration: account and Student ID upload, guidance needs, email OTP
- Mentor registration using pre-filled alumni details

### Mentee
- Locked "under review" and "rejected" screens until an admin approves the account
- Dashboard for both states: looking for a mentor, and matched
- Mentor search with filters, match percentages and mentor requests
- "Ask Admin for Mentor" when no suitable mentor is found
- Contact details that unlock after a match
- Upcoming and History session tabs, with written feedback
- Profile editing

### Mentor
- Dashboard with capacity, incoming requests, active mentees, upcoming sessions and feedback summary
- Accept or reject mentee requests, and opt in to take an extra mentee
- Upcoming and History session tabs, creating sessions, and logging meetings with qualitative notes
- Profile editing

### Administrator
- Overview with counts, a weekly signups and sessions chart, and a mentee status pie chart
- Review, approve or reject new mentor and mentee accounts, with required feedback on rejection
- Tables of mentors and mentees with search and filters, and restrict accounts
- User details showing written feedback from both the mentor and the mentee
- Escalation tables: assign a mentor to stalled requests, and resolve or reject conflicts
- Notifications, including when a mentor rejects a mentee's request

### Shared
- **Chat:** one-to-one messaging once a mentor and mentee are matched, on a full chat page and in a floating widget on every other mentor and mentee screen
- **Ending a mentorship:** either side can request it with written feedback, and the other side confirms or disputes. A mentee's request gives the mentor 5 days before it escalates to an admin. Disputes also go to an admin.
- **Feedback:** qualitative only, with no star or numeric ratings

### AI-assisted features
- **Shared assistant:** role-aware platform help with conversation history and suggested actions
- **Mentee:** draft a mentor-request introduction and generate preparation questions for an upcoming session
- **Mentor:** generate a time-boxed session agenda, draft qualitative meeting notes from chat, and use smart reply chips
- **Administrator:** generate a programme health digest, summarize conflict escalations, and recommend mentors for stalled requests
- **Safety:** AI actions use the existing authentication and role checks, apply per-user rate limiting, and return a non-blocking error when the provider is unavailable

## Tech stack

| Area | Technology |
| --- | --- |
| Framework | Vue 3 (JavaScript) |
| Routing | Vue Router |
| State | Pinia |
| Styling | Bootstrap 5 (CSS only), Bootstrap Icons |
| Build tool | Vite |
| AI provider | AI Pipe OpenAI-compatible chat completions |

## Getting started

For a first-time setup on Linux/WSL, run from the project root:

```sh
./setup.sh
```

The setup script creates `venv`, installs backend and frontend dependencies, copies
`backend/.env.example` to `backend/.env` when needed, and then runs [`startup.sh`](startup.sh).
Review `backend/.env` before using AI features and add your `AIPIPE_TOKEN`.

The AI Pipe settings in `backend/.env` are:

```env
AIPIPE_TOKEN=your-ai-pipe-token
AIPIPE_BASE_URL=https://aipipe.org/openai/v1
AIPIPE_MODEL=gpt-5.4-nano
AI_TIMEOUT_SECONDS=15
```

Keep the real token only in `backend/.env`, which is ignored by Git. Never commit a token,
password, OTP, authentication token, or verification-document URL.

To start an already configured project without reinstalling dependencies:

```sh
./startup.sh
```

For manual setup, follow [`backend/README.md`](backend/README.md) (Python 3.12+, PostgreSQL), then start the frontend:

   ```sh
   cd frontend
   npm install
   npm run dev
   ```

   Open the local URL Vite prints. Vite forwards `/api` to the backend. See [`frontend/README.md`](frontend/README.md) for production builds.

## Accounts

The backend creates the first admin from `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `backend/.env`. Students and alumni register through the app. In development, verification codes and temporary passwords are saved in `backend/outbox/` instead of being emailed.

Mentors who sign up get a temporary password by email, and the app asks them to replace it after logging in.

## Project structure

```
frontend/
├── public/
└── src/
    ├── api/          API client: requests, login token, errors
    ├── assets/       Bootstrap theme overrides
    ├── components/   Shared UI, plus admin, chat, mentee and mentor components
    ├── composables/  Reusable Vue logic
    ├── constants/    Enums from the ER and class diagrams
    ├── layouts/      Public and dashboard page frames
    ├── router/       Routes and role-based access rules
    ├── stores/       Application state and actions
    ├── utils/        Formatting helpers
    └── views/        Pages by role: public, mentee, mentor, admin, shared
```

## How the frontend uses the API

Pages read and change data only through [`frontend/src/stores/platform.js`](frontend/src/stores/platform.js), which calls the API through [`frontend/src/api/client.js`](frontend/src/api/client.js). The full list of endpoints is at `/api/docs` while the backend runs.

## AI implementation

The backend exposes role-protected endpoints under `/api/ai`:

| Area | Endpoints |
| --- | --- |
| Shared | `POST /api/ai/chat-assistant` |
| Mentee | `POST /api/ai/mentee/draft-request`, `POST /api/ai/mentee/session-prep/{session_id}` |
| Mentor | `POST /api/ai/mentor/draft-agenda`, `POST /api/ai/mentor/draft-session-log/{session_id}`, `POST /api/ai/mentor/smart-replies/{mentorship_id}` |
| Admin | `GET /api/ai/admin/escalations/{escalation_id}/brief`, `GET /api/ai/admin/escalations/{escalation_id}/recommend-mentors`, `GET /api/ai/admin/insights` |

The backend sends only approved profile text, topics, agendas, chat messages, feedback notes,
and escalation details to AI Pipe. It does not send passwords, OTPs, authentication tokens,
verification-document contents, signed file URLs, or uploaded-file data.

AI responses are validated against Pydantic schemas. Provider failures are returned as
`503 AI_SERVICE_UNAVAILABLE`, and the frontend shows a non-blocking warning while leaving
the normal platform actions usable.

## Known limitations

- Chat and notifications update by polling (every 4 and 15 seconds), not instantly
- The forgot-password link only points to the help page, as there's no reset flow
- The backend doesn't tell a mentee that their "Ask Admin" request is still waiting, so the dashboard only knows it after they send one in the current visit
- There's no screen for admins to send the extra-capacity prompt or compliance reports; the backend supports both
- Mentors can log a session before its scheduled time; mentees can give feedback only once it has taken place

## Open questions

These still need confirming with programme stakeholders. "Current UI" describes how the app works today, not a final decision.

| Question | Current UI |
| --- | --- |
| Which pairings need administrator approval? | A mentor's acceptance activates the match. Admins assign only stalled requests. |
| Does an extra-capacity assignment need approval? | The mentor's opt-in applies immediately. |
| How exactly should matching work? | Mentors are ranked by overlap with the mentee's needs and interests. |
| What counts as "proof of mentorship"? | Meeting logs and qualitative feedback from both sides. |
| How should mentor unavailability and sensitive feedback be handled? | Handled through the end-mentorship and conflict flows, with no special handling for sensitive feedback. |

## Team

| Name | Role |
| --- | --- |
| Prashant Ranjan | Scrum Master, Backend Developer |
| Shahil Arya | Code Tester, Frontend Developer |
| Abhi Jain | Product Manager, Frontend Developer |
| Achal | Backend Developer, Code Reviewer |
| Om Satyajyoti Pattanayak | Code Reviewer, Tester |
