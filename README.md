# Radar Laguna

> **Real-time city utility portal, beach wind-shelter recommender, traffic & ferry crowdsourcing, events calendar, and local guide for Laguna, SC (Brazil).**

Built as an independent public-utility platform for residents and visitors of Laguna, Santa Catarina, **Radar Laguna** brings together live coastal weather & marine data, crowdsourced traffic/ferry monitoring, local news highlights, municipal notices, events, and a community-curated city guide in a single interface.

---

## Key Features

### Public Portal (`frontend/index.html`)
- **Weather, Marine Conditions & Beach Wind-Shelter Recommender:** Integrates live atmospheric and marine forecasts from the Open-Meteo API, cross-referencing current wind direction/speed against each beach's natural shelter profile to rank the best beaches in Laguna for the day.
- **Real-Time Routes, Traffic & Ferry Crossing (Travessia da Barra):** Live crowdsourced status thermometer across dynamically managed routes (ferry crossing and urban traffic corridors) with 1-click user reporting (`Livre`, `Moderada`, `Longa`) and an instant ferry fare calculator by vehicle modality.
- **City Events Calendar:** Chronological schedule of upcoming events with quick filters (all, weekend, free entry, music, culture, gastronomy, sports) and a public submission modal routed to moderation.
- **Local Guide ("Onde Ir"):** Searchable directory of local restaurants, tourist landmarks, accommodations, culture, and shops with neighborhood/category filters, IP-throttled community likes, map deep links, and public place suggestions.
- **Public Notices & City News Highlights:** Filterable utility and traffic advisories (`Trânsito`, `Utilidade Pública`) alongside curated local headlines in *Últimas da Cidade*.
- **Cold-Start Wake-Up & Progressive Loading UX:** Dispatches a non-blocking `GET /ping` request on page load to wake free-tier cloud instances (such as Render) without holding up initial rendering, showing a discreet connection notice only if primary API requests take longer than 2.5 seconds.
- **Progressive Web App (PWA):** Installable mobile/desktop web app with a custom vector crest inspired by Laguna's historical symbols.

### Multi-Role Admin Dashboard (`frontend/admin.html`)
- **Role-Based Access Control (RBAC):**
  - `owner`: Full operational control, moderation, content publishing, city configuration, analytics, and team account management (`POST /auth/admins`, `DELETE /auth/admins/{id}` with protection against self-deletion or removing `owner` accounts).
  - `partner_editor`: Guest/partner editors with shared access to moderation queues, public notices, news highlights, route/ferry/beach management, and audience analytics.
- **Moderation Queue:** Review community-submitted events and places (including private submitter contact details hidden from public endpoints), approve, reject, or delete items.
- **Routes, Ferry Tariffs & Beaches Management:** Create, update, reorder, activate/pause, or delete monitored routes, ferry tariff categories, and beach shelter profiles.
- **Real-Time Audience & Access Analytics:** Privacy-friendly anonymous session telemetry displaying online users (last 5 minutes), daily/monthly/yearly page views & unique visitors, peak hour in `America/Sao_Paulo` (UTC-3), and interactive **Chart.js** visualizations (daily/monthly trends and 24h distribution).

---

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`)
- **ORM & Databases:** SQLAlchemy 2.0 (`SQLite` for local development, `PostgreSQL` via `psycopg` 3 in production)
- **Authentication:** `pwdlib[argon2]` password hashing + `PyJWT` (`HTTPBearer` JWT)
- **External Data:** Open-Meteo Forecast & Marine APIs via `httpx`
- **Frontend:** Vanilla JavaScript (ES6+), HTML5, Tailwind CSS (CDN), Lucide Icons, Chart.js, Web App Manifest (PWA)

---

## Security & Hardening

- **Brute-Force Protection:** In-memory sliding-window IP rate limiter on `POST /auth/login` (blocks after 5 attempts in 60 seconds with HTTP `429` and resets on successful authentication).
- **Public Submission & Like Throttling:** Per-IP sliding-window limiters on `POST /events` and `POST /places` (maximum 3 submissions every 5 minutes) plus a 5-minute cooldown per `(IP, place_id)` on `POST /places/{id}/like`.
- **Anti-XSS & Safe Links:** Strict HTML escaping (`escapeHtml`) across all dynamic `innerHTML` templates and strict `http:` / `https:` protocol validation (`new URL(...)`) blocking `javascript:` / `data:` URIs.
- **HTTP Security Headers:** Middleware attaching `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin` to every response.
- **Production Surface Reduction:** Interactive API documentation (`/docs`, `/redoc`, `/openapi.json`) is automatically disabled when `ENVIRONMENT=production`.
- **Public/Private Schema Separation:** Sensitive fields such as `password_hash`, `submitter_contact`, and internal review metadata are excluded from public Pydantic response schemas.

---

## Running Locally

### Prerequisites
- Python 3.11+ (tested on Python 3.14)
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

On startup, the backend initializes database tables automatically (`Base.metadata.create_all`) and runs idempotent initial seeding (beaches, tariffs, routes, sample content, and the initial admin account). Local API docs will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup

Serve the `frontend/` directory over HTTP (for example, on port `5500` matching the default `FRONTEND_ORIGINS` CORS setting):

```bash
cd frontend
python -m http.server 5500
```

Open:
- **Public Portal:** `http://127.0.0.1:5500/index.html`
- **Admin Dashboard:** `http://127.0.0.1:5500/admin.html`

> Localhost (`127.0.0.1` / `localhost`) automatically points the frontend to `http://127.0.0.1:8000`. Before deploying to Vercel + Render, update `PRODUCTION_API_URL` in `frontend/js/api.js` (and the standalone fallback in `frontend/js/admin.js`).

---

## Environment Variables

Configure these in `backend/.env` locally or in your cloud provider (e.g., Render + managed PostgreSQL):

| Variable | Description | Example / Default |
| --- | --- | --- |
| `APP_NAME` | Service display name | `Radar Laguna API` |
| `ENVIRONMENT` | `development` or `production` (hides `/docs` in production) | `development` |
| `DATABASE_URL` | SQLite path locally or PostgreSQL URI in cloud | `sqlite:///./radar_laguna_dev.db` |
| `SECRET_KEY` | Strong random secret used to sign JWT tokens | `change-me-in-production` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT session lifetime in minutes | `480` |
| `FRONTEND_ORIGINS` | Comma-separated allowed CORS origins | `http://localhost:5500,http://127.0.0.1:5500` |
| `INITIAL_ADMIN_EMAIL` | Seeded `owner` admin email on first boot | `admin@radarlaguna.local` |
| `INITIAL_ADMIN_PASSWORD` | Seeded `owner` admin password on first boot | *(set strong password)* |

*(See [`backend/.env.example`](backend/.env.example) for a ready-to-copy template.)*
