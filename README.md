# Student Mentoring and Career Support Platform

A web platform that pairs current IITM BS students with IITM BS alumni for one-to-one career, skill and course guidance, with programme administrators overseeing verification, matching and disputes.

Software Engineering project, problem statement PS2. Team Neural_Space (SE-SEP2026-Team-012).

## Project status Details

| Part | Status |
| --- | --- |
| Frontend UI | Built for all three roles |
| Backend and API | Not started |
| Database | Designed (ER diagram), not implemented |
| Authentication, email and file storage | Simulated in the UI |
| Automated tests | None in this repository yet |

The frontend runs entirely on dummy data held in browser memory. Nothing is saved, and refreshing the page logs you out and restores the original data.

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

## Tech stack

| Area | Technology |
| --- | --- |
| Framework | Vue 3 (JavaScript) |
| Routing | Vue Router |
| State | Pinia |
| Styling | Bootstrap 5 (CSS only), Bootstrap Icons |
| Build tool | Vite |

## Getting started

**Requires:** Node.js 20.19+ or 22.12+.

```sh
cd frontend
npm install
npm run dev
```

Open the local URL Vite prints. To create a production build, run `npm run build`.

## Demo accounts

Open **Try a demo account** on the login page to log in with one click, or enter one of these emails with any password. During registration, any 6-digit OTP is accepted.

| Role | Email | What it shows |
| --- | --- | --- |
| Mentee | `21f1000123@ds.study.iitm.ac.in` | Matched with a mentor |
| Mentee | `22f1000311@ds.study.iitm.ac.in` | No mentor, 2 open requests |
| Mentee | `21f1000245@ds.study.iitm.ac.in` | Has asked to end the mentorship |
| Mentee | `24f1000111@ds.study.iitm.ac.in` | Account under review |
| Mentee | `24f1000555@ds.study.iitm.ac.in` | Registration rejected |
| Mentor | `rahul.v@alumni.iitm.ac.in` | Active mentee, extra-capacity prompt |
| Mentor | `meera.j@alumni.iitm.ac.in` | No mentee, 1 incoming request |
| Mentor | `anil.r@alumni.iitm.ac.in` | Mentee has asked to end |
| Admin | `admin@study.iitm.ac.in` | Admin console |

To see an action reach another role, log out and log in as that person using the app's own links. Don't refresh, because that resets the data.

## Project structure

```
frontend/
├── public/
└── src/
    ├── assets/       Bootstrap theme overrides
    ├── components/   Shared UI, plus admin, chat, mentee and mentor components
    ├── composables/  Reusable Vue logic
    ├── constants/    Enums from the ER and class diagrams
    ├── data/         Dummy data
    ├── layouts/      Public and dashboard page frames
    ├── router/       Routes and role-based access rules
    ├── stores/       Application state and actions
    ├── utils/        Formatting helpers
    └── views/        Pages by role: public, mentee, mentor, admin, shared
```

## Connecting a backend

Pages read and change data only through [`frontend/src/stores/platform.js`](frontend/src/stores/platform.js). To connect a backend, replace its actions with API calls and remove [`frontend/src/data/seed.js`](frontend/src/data/seed.js). Field names and enums largely follow the ER and class diagrams.

The UI currently needs some things the diagrams don't include, so these should be reviewed before building the database:

- Chat messages and notifications have no tables
- Mentorships need a request message and request date
- A session has both mentee feedback and a mentor's meeting log, but only the feedback is modelled
- Mentors have extra profile fields: industry, topic tags, bio, availability and proof documents
- The class diagram includes `loginWithOtp()`, but login is now password only

## Known limitations

- Passwords and OTPs aren't checked
- Emails aren't sent, and notifications appear only inside the app
- Uploaded files and proofs aren't stored or viewable
- Chat isn't live: a message appears when you log in as the other person
- The forgot-password link only points to the help page, as there's no reset flow
- Mentors can log a session before its scheduled time, so the demo doesn't have to wait for real dates

## Open questions

These still need confirming with programme stakeholders. "Current UI" describes the demo, not a final decision.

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
