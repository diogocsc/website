# diogocordeiro.pt

A Flask-based diogocordeiro.pt that updates automatically when you upload a `.docx` or `.pdf` file. The admin panel parses the document with the **Cursor SDK** (`composer-2.5` by default) and saves structured data; the public site renders it with a clean, responsive layout. Admin login is protected with **Google reCAPTCHA v2**.

## Project structure

```
website/
├── app.py                 # Flask app and routes
├── cv_parser.py            # .docx / .pdf → JSON via Cursor SDK
├── requirements.txt
├── Dockerfile              # For Docker / docker-compose
├── .env.example            # Copy to .env and fill in
├── data/
│   └── cv.json             # Generated CV data (create via admin upload)
├── uploads/                # Temporary CV uploads
├── templates/
│   ├── index.html          # Public CV + contact form
│   ├── admin.html          # Admin dashboard (upload, preview)
│   └── admin_login.html    # Admin login (password + reCAPTCHA v2)
└── static/
    ├── css/                # style.css, admin.css
    └── js/                 # main.js, admin.js
```

## Setup

### 1. Dependencies

```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### 2. Environment variables

Copy the example file and set your values:

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Flask session secret (long random string) |
| `ADMIN_PASSWORD` | Password for `/admin` login |
| `CURSOR_API_KEY` | Cursor API key for CV parsing ([Dashboard → Integrations](https://cursor.com/dashboard/integrations)) |
| `CURSOR_MODEL` | Model id (default: `composer-2.5`) |
| `RECAPTCHA_SITE_KEY` | Google reCAPTCHA v2 site key |
| `RECAPTCHA_SECRET_KEY` | Google reCAPTCHA v2 secret key |

Optional:

- `HOST` — Bind host (default: `127.0.0.1`; use `0.0.0.0` in Docker)
- `PORT` — Port (default: `5000`)

### 3. Run locally

```bash
python app.py
```

- **http://localhost:5000** — public CV and contact form  
- **http://localhost:5000/admin** — redirects to login, then upload/preview

Admin login requires the password from `.env` and a completed reCAPTCHA v2 challenge. If reCAPTCHA keys are missing, the app shows “reCAPTCHA is not configured.”

## Docker

Build and run with Docker:

```bash
docker build -t website .
docker run -p 5000:5000 --env-file .env portfolio
```

Or add this service to an existing `docker-compose.yml`:

```yaml
services:
  website:
    build: ./website
    ports:
      - "5000:5000"
    env_file:
      - ./website/.env
```

The Dockerfile sets `HOST=0.0.0.0` and `PORT=5000` so the app is reachable from the host.

## How it works

1. **Public site** — Renders `data/cv.json` (about, experience, projects, skills, contact). If no CV is uploaded, it shows an empty state with a link to the admin panel.
2. **Admin** — Log in at `/admin/login` (password + reCAPTCHA v2). Then upload a `.docx` or `.pdf` CV; the app sends the text to the Cursor SDK, gets structured JSON, and writes it to `data/cv.json`. The public site updates on the next request.
3. **Contact form** — POSTs to `/contact` (endpoint is ready; plug in your own mail or API).

## Updating your CV

Go to `/admin`, sign in, and upload a new `.docx` or `.pdf`. The site updates immediately; no redeploy needed (unless you run in a fresh container without a volume for `data/`).

## Deployment notes

- Use a production WSGI server (e.g. **gunicorn**): `gunicorn app:app`
- Set a strong `SECRET_KEY` and `ADMIN_PASSWORD`
- Keep `.env` (and reCAPTCHA keys) out of version control; rely on `.env.example` for documentation
- If you persist CV data in Docker, mount a volume for `data/` (and optionally `uploads/`)
