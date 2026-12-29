<p align="center">
  <img width="150" height="150" src="frontend/assets/logo_white_bg.png" alt="Threecal logo">
</p>

<h1 align="center">Threecal</h1>

<p align="center">Paid appointment booking for people whose time and expertise carry value.</p>

<p align="center">
  <a href="https://threecal.com" align="center">
    <img src="https://img.shields.io/badge/Visit%20ThreeCal.com-8A2BE2" alt="Threecal.com Website Link">
  </a>
  <a href="https://opensource.org/license/agpl-v3" align="center">
    <img src="https://img.shields.io/badge/License-AGPL%203.0-blue.svg" alt="AGPL 3.0 License">
  </a>
  <a href="https://loops.so" align="center">
    <img src="https://img.shields.io/badge/Powered%20by-Loops-FC5200?logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA5OCA4NSIgd2lkdGg9Ijk4IiBoZWlnaHQ9Ijg1IiBmaWxsPSJub25lIj48dGl0bGU%2BTG9vcHM8L3RpdGxlPjxwYXRoIGZpbGw9IiNGQzUyMDAiIGQ9Ik01NS40MiAwSDQyLjI2QTQyLjMxIDQyLjMxIDAgMCAwIDAgNDIuMjdhNDIuMzEgNDIuMzEgMCAwIDAgNDIuMjYgNDIuMjZoMTMuMjFhNDIuMzEgNDIuMzEgMCAwIDAgNDIuMjctNDIuMjZBNDIuMzEgNDIuMzEgMCAwIDAgNTUuNDIgMFpNNS4yMyA0Mi4yN2EzNyAzNyAwIDAgMSAzNy0zN2MyLjA2NyAwIDQuMTMxLjE3IDYuMTcuNTFhMzYuODMgMzYuODMgMCAwIDEgMzAuODIgMzYuNDcgMjMuODE5IDIzLjgxOSAwIDAgMS0xOS44MyAyMy40NCAyOSAyOSAwIDAgMCAxMS45LTIzLjQ0QTI5IDI5IDAgMCAwIDQ5LjUgMTQuMTFhMjguOTIxIDI4LjkyMSAwIDAgMC03LjI3LS45MiAyOS4wOSAyOS4wOSAwIDAgMC0yOSAyOS4wNkE0Mi4xNDggNDIuMTQ4IDAgMCAwIDMyLjkgNzguMDIgMzcuMDUgMzcuMDUgMCAwIDEgNS4yNiA0Mi4yN2gtLjAzWm00My41OS0yMi44M2EyMy43NCAyMy43NCAwIDAgMSAxNy4xNyAyMi44MyAyMy43NCAyMy43NCAwIDAgMS0xNy4xNyAyMi44MiAyMy43NCAyMy43NCAwIDAgMS0xNy4xNy0yMi44MiAyMy43NCAyMy43NCAwIDAgMSAxNy4xNy0yMi44M1ptNi42IDU5LjgxaC0uMTVhMzcuOTkzIDM3Ljk5MyAwIDAgMS02LS41MSAzNi44MiAzNi44MiAwIDAgMS0zMC43OC0zNS4yM3YtMS4yNGEyMy44IDIzLjggMCAwIDEgMTkuODMtMjMuNDQgMjkgMjkgMCAwIDAtMTEuOTEgMjMuNDRBMjguOTk5IDI4Ljk5OSAwIDAgMCA0OC4yIDcwLjRjMi4zNzMuNjE4IDQuODE3LjkyOCA3LjI3LjkyYTI5LjA5IDI5LjA5IDAgMCAwIDI5LjA2LTI5LjA1QTQyLjEyIDQyLjEyIDAgMCAwIDY0Ljg2IDYuNWEzNyAzNyAwIDAgMSAyNy41OSAzNS43NyAzNy4wMDEgMzcuMDAxIDAgMCAxLTM3LjAzIDM2Ljk4WiIvPjwvc3ZnPgo%3D" alt="Powered by Loops">
  </a>
</p>

Threecal lets a professional publish event-specific booking links, define weekly availability, collect invitee details, and collect payment through Razorpay with an automatic Route split between the platform commission and the host's bank account.

## Project Status

The repository contains working authentication (with email verification and password reset), profiles, weekly availability with date overrides, event types with booking rules and meeting locations, public booking, Razorpay Route payments with refunds, host and invitee booking management, email notifications with calendar invites and reminders, Google/Outlook calendar sync, and Google Meet/Zoom links.

The backend is the source of truth for available capabilities. The complete implementation state is recorded in [`MEMORY.md`](./MEMORY.md).

## Architecture

```text
threecal/
├── frontend/     Next.js App Router client and public booking experience (Vercel)
├── backend/      FastAPI API, domain services, SQLAlchemy models, migrations
├── infra/aws/    CloudFormation stack and deploy scripts for the production API
└── MEMORY.md     Current feature inventory and missing-feature record
```

### Frontend

- Next.js 16 App Router and React 19
- TypeScript with strict checking
- TanStack Query for server state and mutations
- React Hook Form and Zod for form state and validation
- Framer Motion for marketing-page motion
- Feature-oriented modules under `frontend/features`
- Fetch API client with cookie credentials and structured API errors

### Backend

- Python and FastAPI
- SQLAlchemy with PostgreSQL 17 (AWS RDS) in production and SQLite for local development and tests
- Alembic migrations
- Pydantic v2 request and response validation
- HTTP-only cookie authentication using JWT
- Domain modules for auth, users, availability, event types, bookings, payments, webhooks, email, notifications, calendars, conferencing, and backups
- Provider abstractions for email, the platform payment gateway (Razorpay Route), calendars, and conferencing
- In-process domain event bus (`app/core/events.py`) for booking notifications and integration sync
- In-process scheduler for expiring unpaid bookings and reminders (plus daily R2 backups when running on SQLite)
- Transactional email through [Loops](https://loops.so), behind a pluggable provider interface (SMTP/Brevo and console remain available)
- Sentry error monitoring, structured JSON logs with optional Grafana Loki shipping, and per-route rate limiting

## Local Development

### Backend

```bash
cd backend
cp .env.example .env
uv sync
alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

The default API is available at `http://localhost:8000`, with versioned routes under `http://localhost:8000/api/v1`.

### Frontend

```bash
cd frontend
pnpm install
cp .env.example .env.local
pnpm dev
```

The frontend is available at `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` for local API access.

Invitee checkout uses Razorpay Checkout with the key returned by the backend, so the frontend needs no payment keys. The backend needs `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` (for the platform webhook at `/api/v1/webhooks/razorpay`) and `PLATFORM_COMMISSION_BPS`.

The backend must allow the frontend origin through `CORS_ORIGINS`, and cookie settings must be compatible with the deployed frontend and API domains.

## Main Frontend Routes

- `/` marketing landing page with role ticker and sign-up links
- `/register` account creation
- `/login` password login
- `/onboarding` required profile setup for accounts without a username
- `/forgot-password`, `/reset-password`, `/verify-email` account recovery and verification
- `/dashboard` workspace overview, public links, statistics, payout status, and next bookings
- `/dashboard/profile` public name, username, timezone, bio, and avatar URL editor
- `/dashboard/event-types` event type creation and full update editor
- `/dashboard/availability` weekly working hours, breaks, and date overrides
- `/dashboard/payments` host bank account and Razorpay Route payout onboarding
- `/dashboard/bookings` upcoming, past, and cancelled bookings with cancel and reschedule
- `/dashboard/integrations` Google Calendar, Outlook, and Zoom connections
- `/dashboard/settings` email verification, password change, and account deletion
- `/bookings/manage/:bookingId` invitee self-service cancel and reschedule (token link from email)
- `/:username/:eventSlug` public event page, slot picker, invitee form, and checkout

## Verification

```bash
cd frontend
pnpm exec tsc --noEmit
pnpm lint
pnpm test
pnpm build
```

```bash
cd backend
uv run pytest -q
uv run ruff check app tests alembic
uv run mypy app
```

CI runs the same checks in `.github/workflows/ci.yml`.

The backend suite runs on SQLite by default. Set `TEST_DATABASE_URL=postgresql+psycopg://...` to run it against Postgres; CI runs it on both and also applies every migration to Postgres and checks the models for drift.

## Deployment

| Part | Where | How it ships |
| --- | --- | --- |
| Frontend | Vercel (`threecal.com`) | Vercel's Git integration on pushes to `main` |
| API | AWS EC2 in `ap-south-1` (`api.threecal.com`) | `.github/workflows/deploy-backend.yml` after CI passes on `main` |
| Database | AWS RDS PostgreSQL 17 (private) | Alembic migrations run before each API release |
| Email | [Loops](https://loops.so) transactional API | Templates in the Loops dashboard |
| Files | Cloudflare R2 | Avatars and uploads |

```text
Internet ─▶ Elastic IP ─▶ EC2 t4g.small (Docker)
                            ├─ Caddy   :80/:443  automatic Let's Encrypt TLS
                            └─ FastAPI :8000     image from ECR, not exposed directly
                                   │
                                   ▼
                            RDS Postgres 17 (private subnets, encrypted, 7-day point-in-time recovery)
```

- **Infrastructure as code:** one CloudFormation stack, [`infra/aws/threecal.yaml`](infra/aws/threecal.yaml) (VPC, EC2, RDS, ECR, IAM). Roughly $25/month.
- **Configuration:** app settings are SecureStrings in SSM Parameter Store under `/threecal/production/`, loaded with `infra/aws/scripts/put-params.sh`. The database password lives in Secrets Manager. Production refuses to start with development or weak secrets.
- **Releases:** the deploy workflow builds an arm64 image, pushes it to ECR and runs `threecal-deploy` on the instance through SSM Run Command: migrate, swap the container, wait for `/health`. Manual equivalent: `infra/aws/scripts/deploy.sh`.
- **Access and security:** GitHub Actions authenticates to AWS with OIDC (no stored keys). The deploy role only trusts the `aws-production` GitHub environment, and fork pull requests can't trigger deploys. Only ports 80/443 are open; there is no SSH (use SSM Session Manager). The database is not reachable from the internet.
- **Single instance:** the in-process scheduler (`SCHEDULER_ENABLED=true`) must run exactly once, so the API runs on one instance. Each release has a few seconds of downtime.

Full runbook (settings, logs, shell access, infrastructure changes, restores): [`infra/aws/README.md`](infra/aws/README.md).

## Operations

- Keep `CREDENTIALS_ENCRYPTION_KEY` stable and secret because host bank account numbers and PANs are encrypted at rest.
- Email templates and keys are described in [`backend/README.md`](backend/README.md#email-via-loops). Switching providers is a config change (`EMAIL_PROVIDER`).
- Errors go to Sentry and logs to Grafana Loki when `SENTRY_DSN` and `LOKI_*` are set.

## Powered by Loops

<p>
  <a href="https://loops.so"><img src="frontend/public/loops-icon.svg" width="20" height="17" alt="Loops logo"></a>
  threecal's transactional email (verification, password resets, booking confirmations and reminders) is sent with <a href="https://loops.so">Loops</a>. Thanks to Loops for supporting the project.
</p>

## License

Threecal is licensed under AGPL-3.0.
