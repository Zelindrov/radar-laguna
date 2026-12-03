# Radar Laguna

> **Real-time city utility portal, beach wind-shelter recommender, traffic & ferry crowdsourcing, events calendar, and local guide for Laguna, SC (Brazil).**

Built as an independent public-utility platform for residents and visitors of Laguna, Santa Catarina, **Radar Laguna** brings together live coastal weather & marine data, crowdsourced traffic and ferry crossing monitoring, local news highlights, municipal notices, events, and a community-curated city guide in a single responsive interface.

---

## Production Architecture

Radar Laguna is deployed as a decoupled cloud-native web application:

```text
+-----------------------------------+        HTTPS + CORS         +-----------------------------------+
|     Frontend (Vercel Static)      | --------------------------> |     FastAPI Backend (Render)      |
|  HTML5 / CSS3 / Vanilla JS / PWA  |                             |  Uvicorn / Pydantic / SQLAlchemy  |
+-----------------------------------+                             +-----------------+-----------------+
                                                                                    |
                                                    +-------------------------------+-------------------------------+
                                                    |                                                               |
                                                    v                                                               v
                                   +---------------------------------+                            +---------------------------------+
                                   |    PostgreSQL on Neon (Cloud)   |                            |   Open-Meteo Forecast & Marine  |
                                   |     psycopg 3 (?sslmode=require)|                            |      Live Weather & Swell       |
                                   +---------------------------------+                            +---------------------------------+
```

- **Frontend (Vercel):** Serves the static public portal (`frontend/index.html`) and multi-role admin panel (`frontend/admin.html`) over HTTPS, routing API calls to `PRODUCTION_API_URL` when hosted remotely (or `http://127.0.0.1:8000` on `localhost` / `127.0.0.1`).
- **Backend API (Render):** FastAPI service handling REST endpoints, rate limiting, JWT authentication, weather aggregation, and automated database bootstrapping/seeding.
- **Database (Neon PostgreSQL):** Serverless PostgreSQL connected over TLS (`?sslmode=require`), automatically normalized to the `postgresql+psycopg://` SQLAlchemy 2.0 driver dialect.
- **External Weather & Marine APIs (Open-Meteo):** Real-time atmospheric and ocean swell telemetry fetched asynchronously via `httpx` with resilient timeout handling.

---

## Key Features

### Public Portal (`frontend/index.html`)
- **Weather, Marine Conditions & Beach Wind-Shelter Recommender:** Integrates live atmospheric and marine forecasts from Open-Meteo APIs, cross-referencing current wind direction and speed against 14 Laguna beaches' shelter profiles to rank the best beaches for the day.
- **Real-Time Routes, Traffic & Ferry Crossing (*Travessia da Barra*):** Live crowdsourced status thermometer across dynamically managed routes (prioritizing the ferry crossing and key city corridors) with 1-click user reporting (`Livre`, `Moderada`, `Longa`) and a full ferry tariff calculator covering regular and local-resident rates across 14 vehicle/passenger categories.
- **City Events Calendar:** Chronological schedule of upcoming events with quick filters (all, weekend, free entry, music, culture, gastronomy, sports) and a public submission modal routed to admin moderation.
- **Local Guide ("Onde Ir"):** Searchable directory of Laguna landmarks, restaurants, beaches, accommodations, and local spots with neighborhood/category filters, IP-throttled community likes, map deep links, and public place suggestions.
- **Public Notices & City News Highlights:** Filterable municipal utility and traffic advisories (`Trânsito`, `Utilidade Pública`) alongside curated local headlines in *Últimas da Cidade*.
- **Cold-Start Resilience & Progressive Loading UX:** Dispatches a lightweight, non-blocking `GET /ping` wake-up call on page load while immediately fetching dashboard data in parallel. `GET` requests run with `cache: "no-store"`, a `20s` production request timeout (`8s` locally), and up to `5` automatic retries across a `38s` window for transient network or gateway (`502`/`503`/`504`) cold-start errors; if loading takes longer than `2.5s`, a discreet connection banner informs the user that the server is waking up.
- **Progressive Web App (PWA):** Installable mobile/desktop web app with a custom vector crest inspired by Laguna's historical landmarks.

### Multi-Role Admin Dashboard (`frontend/admin.html`)
- **Role-Based Access Control (RBAC):**
  - `owner`: Full operational control, moderation, content publishing, city configuration, analytics, and team account management (`POST /auth/admins`, `DELETE /auth/admins/{id}` with protection against self-deletion or removing `owner` accounts).
  - `partner_editor`: Collaborator/editor accounts with access to moderation queues, public notices, news highlights, route/ferry/beach management, and audience analytics.
- **Moderation Queue:** Review community-submitted events and places (including private submitter contact details hidden from public endpoints), and approve, reject, or delete items.
- **Routes, Ferry Tariffs & Beaches Management:** Create, update, reorder, activate/pause, or delete monitored routes, ferry tariff categories, and beach shelter profiles.
- **Real-Time Audience & Access Analytics:** Privacy-friendly anonymous session telemetry displaying online users (last 5 minutes), daily/monthly/yearly page views & unique visitors, peak hour in `America/Sao_Paulo` (UTC-3), and interactive **Chart.js** visualizations (daily/monthly trends and 24-hour distribution).

---

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`)
- **ORM & Databases:** SQLAlchemy 2.0 (`SQLite` for local development, `Neon PostgreSQL` via `psycopg` 3 in production)
- **Authentication:** `pwdlib[argon2]` password hashing + `PyJWT` (`HTTPBearer` JWT)
- **External Data:** Open-Meteo Forecast & Marine APIs via `httpx`
- **Frontend:** Vanilla JavaScript (ES6+), HTML5, Tailwind CSS (CDN), Lucide Icons, Chart.js, Web App Manifest (PWA)
- **Hosting:** Vercel (Static Frontend), Render (FastAPI Web Service), Neon (Managed PostgreSQL)

---

## Security & Hardening

- **Brute-Force Protection:** In-memory sliding-window IP rate limiter on `POST /auth/login` (blocks after 5 attempts in 60 seconds with HTTP `429` and resets on successful authentication).
- **Public Submission & Like Throttling:** Per-IP sliding-window limiters on `POST /events` and `POST /places` (maximum 3 submissions every 5 minutes) plus a 5-minute cooldown per `(IP, place_id)` on `POST /places/{id}/like`.
- **Strict Production Startup Validation:** Rejects weak or short `< 32`-character `SECRET_KEY` values automatically when `ENVIRONMENT=production`.
- **Anti-XSS & Safe Links:** Strict HTML escaping (`escapeHtml`) across all dynamic `innerHTML` templates and strict `http:` / `https:` protocol validation (`new URL(...)`) blocking `javascript:` and `data:` URIs.
- **HTTP Security Headers:** Middleware attaching `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin` to every response.
- **Production Surface Reduction:** Interactive API documentation (`/docs`, `/redoc`, `/openapi.json`) is automatically disabled when `ENVIRONMENT=production`.
- **Public/Private Schema Separation:** Sensitive fields such as `password_hash`, `submitter_contact`, and internal review metadata are excluded from public Pydantic response schemas.

---

## Running Locally

### Prerequisites
- Python 3.11+
- A static file server for the frontend (e.g., VS Code Live Server or `python -m http.server`)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **Linux / macOS:** `source .venv/bin/activate`

Install dependencies and configure environment variables:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

On startup, the backend initializes database tables automatically (`Base.metadata.create_all`) and runs idempotent initial seeding (beaches, official ferry tariffs, monitored routes, local guide places, sample notices/events/news, and the initial admin account). Local API docs will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup

Serve the `frontend/` directory over HTTP on port `5500` (matching the default `FRONTEND_ORIGINS` CORS setting):

```bash
cd frontend
python -m http.server 5500
```

Open:
- **Public Portal:** `http://127.0.0.1:5500/index.html`
- **Admin Dashboard:** `http://127.0.0.1:5500/admin.html`

> **Forking or self-hosting?** On `localhost` / `127.0.0.1`, the frontend automatically targets `http://127.0.0.1:8000`. If you fork or clone this repository to host your own instance, update `PRODUCTION_API_URL` in [`frontend/js/api.js`](frontend/js/api.js) (and the fallback constant in [`frontend/js/admin.js`](frontend/js/admin.js)) to point to your own Render backend URL, and set `FRONTEND_ORIGINS` on Render to include your Vercel domain(s) (for example, `https://your-project.vercel.app`).

---

## Environment Variables

Configure these in `backend/.env` locally or in your Render service environment variables:

| Variable | Description | Example / Default |
| --- | --- | --- |
| `APP_NAME` | Service display name | `Radar Laguna API` |
| `ENVIRONMENT` | `development` or `production` (disables `/docs`, enforces strong `SECRET_KEY`) | `development` |
| `DATABASE_URL` | SQLite path locally; in production use your **Neon PostgreSQL** URI with `?sslmode=require` (automatically normalized to `postgresql+psycopg://`) | `sqlite:///./radar_laguna_dev.db` / `postgresql://user:pass@ep-xxxx.us-east-2.aws.neon.tech/neondb?sslmode=require` |
| `SECRET_KEY` | Strong random secret used to sign JWT tokens (**minimum 32 characters required in `production`**) | `replace-with-a-32+-char-random-secret-key` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT session lifetime in minutes | `480` |
| `FRONTEND_ORIGINS` | Comma-separated (or JSON array) allowed CORS origins, normalized without trailing slashes | `http://localhost:5500,http://127.0.0.1:5500` |
| `INITIAL_ADMIN_EMAIL` | Email for the initial seeded `owner` admin account (**required on first startup when `ENVIRONMENT=production`**) | `admin@radarlaguna.local` |
| `INITIAL_ADMIN_PASSWORD` | Password for the initial seeded `owner` admin account (**required on first startup when `ENVIRONMENT=production`**; without both variables, no initial admin is created in production) | *(set strong initial password)* |

*(See [`backend/.env.example`](backend/.env.example) for a ready-to-copy local template.)*
