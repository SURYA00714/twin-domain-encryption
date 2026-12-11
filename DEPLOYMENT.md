# Deployment Plan & Guide — Twin Domain Encryption

## 1. Platform Comparison & Best Deployment Stack

| Feature | **Render (Recommended)** | **Vercel (Serverless)** |
|---|---|---|
| **Runtime** | Persistent **Gunicorn** WSGI (`2 workers, 4 threads`) | Serverless Python Function (`api/index.py`) |
| **Database** | **SQLite (WAL)** on Persistent Disk *or* **Render PostgreSQL** | **External PostgreSQL required** (e.g., **Neon Postgres**) |
| **File Vault (`.tdenc`)** | Persistent Disk (`0700` dirs, durable across restarts) | Ephemeral `/tmp` only (resets between cold starts) |
| **Max Payload** | Up to **20 MB** (configured in `Config`) | **4.5 MB** Vercel Serverless body limit |
| **Best Use Case** | Full-featured production/viva demo with durable File Vault | Fast stateless showcase, Message Cipher, Key Vault & Study Guide |

> **Recommendation**: Use **Render** (`render.yaml`) for the complete 20 MB File Vault + SQLite/Postgres persistence. Use **Vercel** (`vercel.json` + Neon Postgres) for instant global preview URLs and stateless cryptographic operations.

---

## 2. Database Integration Plan (SQLite -> PostgreSQL)

`backend/config.py` automatically supports both local **SQLite (WAL mode)** and cloud **PostgreSQL**:
- When `DATABASE_URL` is unset, it uses `sqlite:///instance/twin_domain.db` (or `/tmp/instance/twin_domain.db` on Vercel).
- When `DATABASE_URL` is set (`postgres://...` or `postgresql://...`), `_normalize_database_url()` rewrites it to `postgresql+psycopg://...` for **SQLAlchemy 2.0 + `psycopg[binary]`**.
- `db.create_all()` initializes `files`, `operations`, and `benchmarks` tables automatically on startup.
- **Security Guarantee**: Neither SQLite nor PostgreSQL ever stores raw encryption keys, `.tdkey` passphrases, or plaintext.

---

## 3. Deploying to Render (Step-by-Step)

1. Push repository to GitHub (`SURYA00714/twin-domain-encryption`).
2. In Render Dashboard: **New + -> Blueprint** -> select the repository (`render.yaml` is pre-configured).
3. Render provisions:
   - Build: `pip install -r backend/requirements.txt`
   - Start: `gunicorn --workers 2 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT app:app`
   - Health Check: `/api/health`
   - Auto-generated `FLASK_SECRET_KEY` & `FLASK_DEBUG=0`
   - 1 GB Persistent Disk at `/opt/render/project/src/instance`
4. *(Optional Postgres Upgrade)*: Create a Render PostgreSQL instance and set `DATABASE_URL` in Render Environment Variables. Set `STORAGE_DIR=/opt/render/project/src/instance/storage` so encrypted `.tdenc` files persist on the attached disk.

---

## 4. Deploying to Vercel (Step-by-Step with `vercel` CLI)

1. **Install & Authenticate Vercel CLI**:
   ```bash
   npm i -g vercel
   vercel login
   ```
2. **Link Project**:
   ```bash
   vercel link
   ```
3. **Attach Neon Postgres (Database Integration)**:
   - Add **Neon Postgres** from the Vercel Marketplace (or copy your Neon `DATABASE_URL`).
   - Pull or set required environment variables:
     ```bash
     vercel env add FLASK_SECRET_KEY production
     vercel env add FLASK_DEBUG production       # enter: 0
     vercel env add FLASK_ENV production         # enter: production
     vercel env add DATABASE_URL production      # paste postgresql://... Neon URL
     ```
4. **Deploy to Production**:
   ```bash
   vercel --prod
   ```
5. **Verify**:
   - Check `/api/health` -> confirms `"database": "connected"`.
   - Note: On Vercel, `STORAGE_DIR` automatically falls back to `/tmp/twin_domain_storage` because `/var/task` is read-only. For durable `.tdenc` file storage on serverless, pair with Vercel Blob or host on Render.

---

## 5. Production Security Checklist

- [ ] `FLASK_DEBUG=0` and `FLASK_ENV=production`
- [ ] `FLASK_SECRET_KEY` set to a 64-char random hex string
- [ ] HTTPS/TLS enforced at platform edge
- [ ] `CORS_ALLOWED_ORIGINS` set to your deployed domain(s)
- [ ] Never commit `.env`, `*.db`, `*.tdkey`, or `*.tdenc`
