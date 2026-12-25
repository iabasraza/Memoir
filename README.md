<div align="center">

# The Memoir Project

**Every family has one story they never wrote down.**

*A full-stack collaborative memoir platform for gathering written stories, voice recordings, and photographs into one lasting digital book.*

<p>
  <img src="https://img.shields.io/badge/Next.js-16.3-000000?style=flat-square&logo=next.js&logoColor=white" alt="Next.js 16" />
  <img src="https://img.shields.io/badge/React-19-149ECA?style=flat-square&logo=react&logoColor=white" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-5.8-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS v4" />
  <img src="https://img.shields.io/badge/FastAPI-0.116-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy 2" />
  <img src="https://img.shields.io/badge/Pytest-8.4-0A9EDC?style=flat-square&logo=pytest&logoColor=white" alt="Pytest" />
</p>

</div>

---

## Overview

**The Memoir Project** turns the emotional, often fragmented process of preserving a loved one's legacy into a calm, guided experience. Owners begin by shaping a real book cover in five unhurried steps—before ever being asked to create an account—and then step into an owner dashboard where they can capture memories through **text**, **browser voice recordings**, and **photographs**.

This repository contains the complete, integrated full-stack application:

- **Frontend (`src/`)** — Next.js App Router, React 19, Tailwind CSS v4, Server Actions with HttpOnly session cookies, and a same-origin `/api/backend` media/API proxy.
- **Backend (`backend/`)** — FastAPI REST API, SQLAlchemy 2.0 ORM, Alembic migrations, PBKDF2-SHA256 authentication, and a presigned-style local media upload/streaming service.
- **Database Design (`db/`)** — Full production PostgreSQL DDL (`schema.sql`) and curated prompt seed data (`seed.sql`), plus SQLite zero-config persistence for local runs.

---

## Key Features

### 1. Frictionless 5-Step Onboarding & Live Cover Preview
- **Value before sign-up**: Owners answer five gentle questions (`about → name → life → line → cover`) while watching a live book cover take shape in real time.
- **Deferred single-transaction persistence**: Draft state stays in `localStorage` until the account is created, then persists `profiles`, `memoirs`, `contributors`, and `analytics_events` atomically via `POST /auth/signup`.
- **One-time invitation token**: Share links are hashed with SHA-256 on the server and surfaced once on the `/welcome` handover screen.

### 2. Owner Dashboard & 3-Way Memory Capture
- **Written stories**: Title/prompt + narrative body with clean editorial typography.
- **In-browser voice recording**: Built-in Web Audio / `MediaRecorder` hook (`use-audio-recorder.ts`) with live audio-level indicator, pause/resume, preview playback, and direct upload.
- **Photograph attachments**: Client-side image validation (JPEG/PNG/WebP up to 25 MB), optional captions, and grid rendering in the memory feed.
- **Dual-tier draft autosave**: Keystrokes sync immediately to `localStorage` (surviving closed tabs or network drops) and debounce-sync to the backend (`PATCH /memoirs/{memoir_id}/memories/{memory_id}`).
- **Soft deletion & media preservation**: Deleting a memory marks `deleted_at` and unlinks `memory_media` without destroying shared media assets.

### 3. Integrated Full-Stack Architecture

```mermaid
flowchart LR
    Browser["Browser (Next.js UI)"]
    Next["Next.js 16 App Router\nServer Actions + /api/backend Proxy"]
    API["FastAPI Backend\nAuth · Memoirs · Memories · Storage"]
    DB[("SQLite / PostgreSQL\nSQLAlchemy 2.0")]
    Files[("Object Storage\nbackend/uploads/")]

    Browser <-->|"SSR / Server Actions\n(HttpOnly Cookies)"| Next
    Browser <-->|"PUT Media Upload &\nGET Media Playback"| Next
    Next <-->|"REST JSON + X-Owner-Id"| API
    API <--> DB
    API <--> Files
```

---

## Project Structure

```text
Memoir/
├── src/
│   ├── app/
│   │   ├── page.tsx                  # Landing page with live book cover preview
│   │   ├── onboarding/               # 5-step flow: about → name → life → line → cover
│   │   ├── account/                  # Owner sign-up (persists onboarding transaction)
│   │   ├── sign-in/                  # Returning owner authentication
│   │   ├── welcome/                  # Post-onboarding handover & one-time share link
│   │   ├── dashboard/                # Owner dashboard, memory feed & 3-way composer
│   │   ├── actions.ts                # Next.js Server Actions wired to FastAPI
│   │   ├── globals.css               # Design tokens & editorial typography
│   │   └── privacy/ & terms/         # Legal pages
│   ├── components/
│   │   ├── BookCover.tsx             # Interactive book cover preview
│   │   ├── StepFrame.tsx             # Onboarding step chrome & progress
│   │   ├── Wordmark.tsx              # Brand mark & icons
│   │   └── dashboard/
│   │       ├── MemoryComposer.tsx    # 3-way capture modal (text, voice, photo)
│   │       ├── MemoryFeed.tsx        # Memory cards with audio/photo & edit/delete
│   │       ├── AudioPlayer.tsx       # Custom voice recording player
│   │       └── EmptyMemoryState.tsx  # Curated starter prompts
│   └── lib/
│       ├── backend.ts                # Typed FastAPI HTTP client & shared models
│       ├── draft.ts                  # Onboarding draft model, pronouns & year parsing
│       ├── draft-context.tsx         # Onboarding draft React context
│       ├── use-memory-draft.ts       # Dual-tier (localStorage + API) autosave hook
│       ├── use-audio-recorder.ts     # Browser microphone recording hook
│       └── db/map-draft.ts           # Pure onboarding draft → DB payload mapper
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI app, lifespan, CORS, demo seeding
│   │   ├── database.py               # SQLAlchemy engine & session dependency
│   │   ├── models.py                 # Profile, Memoir, Memory, MediaAsset, MemoryMedia
│   │   ├── schemas.py                # Pydantic v2 request/response schemas
│   │   ├── auth.py                   # Owner context dependency (X-Owner-Id)
│   │   └── routers/
│   │       ├── auth.py               # /auth/signup, /auth/signin, /auth/demo, /memoirs/{id}
│   │       ├── memories.py           # Full memory CRUD, submit, media presign/complete/attach
│   │       └── storage.py            # PUT /storage/upload/{id} & GET /storage/files/{id}
│   ├── alembic/                      # Database migrations
│   ├── tests/                        # Pytest integration suite
│   └── requirements.txt
├── db/
│   ├── schema.sql                    # Production PostgreSQL schema (tables, indexes, RLS)
│   ├── seed.sql                      # Curated prompt library seed
│   └── README.md
├── docs/
│   └── SPEC_FR2.md                   # Feature specification for memory capture
├── FLOW.md                           # Onboarding UX & flow specification
├── next.config.ts                    # Next.js config + /api/backend proxy rewrite
└── package.json
```

---

## Quick Start

### Prerequisites
- **Node.js** `20+` and **npm**
- **Python** `3.11+`

### 1. Set Up the Backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 2. Set Up the Frontend

```bash
# From the project root
npm install
```

### 3. Run in Development Mode

Start both the FastAPI backend (`http://127.0.0.1:8000`) and the Next.js frontend (`http://localhost:3000`) with a single command:

```bash
npm run dev:all
```

Or run them in separate terminals:

```bash
# Terminal 1 — FastAPI backend
npm run dev:backend

# Terminal 2 — Next.js frontend
npm run dev
```

### 4. Run in Production Mode

```bash
# Terminal 1 — FastAPI backend
cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Next.js production build & server
npm run build && npm run start
```

### Demo Credentials

On first startup, the backend automatically seeds a demo owner and memoir (**Nadia**) so you can explore the dashboard immediately:

| Field | Value |
| --- | --- |
| **App URL** | `http://localhost:3000` |
| **Dashboard URL** | `http://localhost:3000/dashboard` |
| **Email** | `demo@memoir.com` |
| **Password** | `password123` |
| **API Docs (Swagger)** | `http://127.0.0.1:8000/docs` |

---

## API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Service health check |
| `POST` | `/auth/signup` | Create owner profile, memoir, contributor, and analytics event |
| `POST` | `/auth/signin` | Authenticate owner and resolve active memoir |
| `GET` | `/auth/demo` | Return seeded demo owner and memoir IDs |
| `GET` | `/memoirs/{memoir_id}` | Fetch owned memoir metadata |
| `POST` | `/memoirs/{memoir_id}/memories` | Create a new draft memory |
| `GET` | `/memoirs/{memoir_id}/memories` | List non-deleted memories with attached media |
| `GET` | `/memoirs/{memoir_id}/memories/{memory_id}` | Fetch a single memory |
| `PATCH` | `/memoirs/{memoir_id}/memories/{memory_id}` | Autosave title, body text, or prompt ID |
| `POST` | `/memoirs/{memoir_id}/memories/{memory_id}/submit` | Finalize a draft into a submitted memory |
| `DELETE` | `/memoirs/{memoir_id}/memories/{memory_id}` | Soft-delete memory and unlink media |
| `POST` | `/memoirs/{memoir_id}/media/presign` | Reserve a media asset and obtain upload/playback URLs |
| `PUT` | `/storage/upload/{asset_id}` | Upload raw photo or audio binary |
| `POST` | `/memoirs/{memoir_id}/media/complete` | Finalize media metadata (caption, duration) |
| `POST` | `/memoirs/{memoir_id}/memories/{memory_id}/media` | Attach a media asset to a memory |
| `DELETE` | `/memoirs/{memoir_id}/memories/{memory_id}/media/{asset_id}` | Detach media from a memory |
| `GET` | `/storage/files/{asset_id}` | Stream uploaded photo or audio file |

---

## Environment Variables

Copy `.env.example` to `.env.local` if you need to override defaults:

| Variable | Default | Scope | Description |
| --- | --- | --- | --- |
| `BACKEND_URL` | `http://127.0.0.1:8000` | Frontend | Base URL used by Server Actions and `/api/backend` rewrites |
| `DATABASE_URL` | `sqlite:///./memoir.db` | Backend | SQLAlchemy connection string (SQLite or PostgreSQL) |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Backend | Comma-separated allowed CORS origins |
| `MEMOIR_UPLOAD_DIR` | `backend/uploads` | Backend | Directory for uploaded photo and audio files |
| `MEMOIR_SEED_DEMO` | `1` | Backend | Set to `0` to disable automatic demo account seeding |

---

## Testing & Verification

```bash
# Backend integration & API tests (Pytest)
cd backend && MEMOIR_SEED_DEMO=0 .venv/bin/python -m pytest -v

# Frontend TypeScript check
npm run typecheck

# Frontend production build check
npm run build
```

---

## Documentation

- [`FLOW.md`](FLOW.md) — Screen-by-screen onboarding UX specification
- [`docs/SPEC_FR2.md`](docs/SPEC_FR2.md) — Memory model, 3-way capture flows, and failure modes
- [`db/README.md`](db/README.md) — PostgreSQL schema invariants, indexes, and RLS policies
- [`backend/README.md`](backend/README.md) — Backend service details and Alembic migration commands
