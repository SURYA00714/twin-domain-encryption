# Deployment Plan — Split Stack (Vercel Frontend + Render Backend + Neon Postgres)

## 1. Architecture Overview

- **Frontend (Vercel Static CDN)**: Serves the AMOLED Black & Green multi-page UI (`/`, `/encrypt`, `/architecture`, `/benchmarks`, `/study-guide`) globally with zero cold-start latency.
- **Backend (Render Web Service)**: Runs Flask + Gunicorn (`app:app`) for AES-256-GCM, ChaCha20-Poly1305, Scrypt `.tdkey`, `.tdenc` container validation, and 20 MB vault storage.
- **Database (Neon PostgreSQL)**: Serverless cloud PostgreSQL storing file metadata, operation audit logs, and benchmarks.

### Security Guarantee for Cloud Database (Neon PostgreSQL)
Neither SQLite nor Neon PostgreSQL **ever** stores raw encryption keys (`aes_key`, `chacha_key`), `.tdkey` passphrases, or plaintext data. Even if the database were compromised, attackers only see UUIDs, sanitized filenames, sizes, and timestamps—decryption remains mathematically impossible without the user's `.tdkey` + passphrase.

---

## 2. Step 1 — Set Up Neon PostgreSQL (Cloud Database)

1. Create a free project at **neon.tech** (e.g. `twin-domain-db`).
2. Copy the **Connection String** (`postgresql://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require`).
3. No manual SQL migrations needed: `backend/app.py` runs `db.create_all()` on startup to create `files`, `operations`, and `benchmarks` tables automatically.

---

## 3. Step 2 — Deploy Backend on Render (Web Service Path)

1. Go to **Render Dashboard** -> **New +** -> **Web Service** (do **not** use Blueprint).
2. Connect your GitHub repository (`SURYA00714/twin-domain-encryption`).
3. Configure the Web Service settings:
   - **Runtime**: `Python 3`
   - **Branch**: `main`
   - **Build Command**: `pip install -r backend/requirements.txt`
   - **Start Command**: `gunicorn --workers 2 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT app:app`
   - **Health Check Path**: `/api/health`
4. Add **Environment Variables**:
   - `FLASK_ENV` = `production`
   - `FLASK_DEBUG` = `0`
   - `FLASK_SECRET_KEY` = *(generate a 64-char random hex string)*
   - `DATABASE_URL` = *(paste your Neon PostgreSQL connection string)*
   - `MAX_UPLOAD_MB` = `20`
   - `CORS_ALLOWED_ORIGINS` = `https://your-frontend.vercel.app` *(update after Step 3)*
5. *(Optional for durable `.tdenc` file vault)*: Attach a **Persistent Disk** (e.g. `/var/data`) and set `STORAGE_DIR=/var/data/storage`.
6. Deploy and copy your Render URL (e.g. `https://twin-domain-api.onrender.com`).

---

## 4. Step 3 — Deploy Frontend Only on Vercel (Website Dashboard)

`vercel.json` automatically runs `scripts/build_vercel_frontend.py` to export the static multi-page UI into `dist/` and inject your Render backend URL.

1. Go to **vercel.com/new** -> **Import Git Repository** -> select `SURYA00714/twin-domain-encryption`.
2. Leave **Framework Preset** as `Other` (Vercel reads `vercel.json` automatically: Build Command + Output Directory `dist`).
3. Open **Environment Variables** and add:
   - **Name**: `RENDER_BACKEND_URL`
   - **Value**: `https://twin-domain-api.onrender.com` *(your exact Render Web Service URL, no trailing slash)*
4. Click **Deploy**.
5. Copy your Vercel URL (e.g. `https://twin-domain-encryption.vercel.app`) and add it to `CORS_ALLOWED_ORIGINS` on Render!

---

## 5. Production Security Checklist

- [ ] `FLASK_DEBUG=0` and `FLASK_ENV=production` on Render.
- [ ] `DATABASE_URL` uses `sslmode=require` (Neon default).
- [ ] `CORS_ALLOWED_ORIGINS` strictly lists your Vercel URL (no `*` wildcard).
- [ ] Both Vercel and Render enforce HTTPS/TLS.
- [ ] Never commit `.env`, `*.db`, `*.tdkey`, or `*.tdenc` to GitHub.
