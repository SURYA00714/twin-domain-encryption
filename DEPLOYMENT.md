# Deployment Guide — Twin Domain Encryption

## 1. Recommended Production Stack

| Layer | Technology | Purpose |
|---|---|---|
| **WSGI Server** | **Gunicorn** (`2 workers`, `4 threads`, `120s` timeout) | Production multi-worker HTTP serving for Flask |
| **Reverse Proxy / TLS** | Platform Edge Proxy (Render / PythonAnywhere / Caddy / Nginx) | Mandatory **HTTPS/TLS** termination in transit |
| **Persistence** | **SQLite (WAL mode)** on Persistent Disk (or PostgreSQL via `DATABASE_URL`) | Stores file metadata, operation logs, and benchmarks |
| **Local Vault** | Protected disk (`0700` dirs, `0600` `.tdenc` files) | Stores UUID-named encrypted containers only |
| **Key Security** | Client-held `.tdkey` packages (Scrypt + AES-256-GCM) | Zero raw keys or passwords stored on server |

---

## 2. Option A: Render (Recommended for Final-Year Demo)

1. Push your repository to GitHub (`SURYA00714/twin-domain-encryption`).
2. In Render Dashboard, choose **New + -> Blueprint** and select this repository (`render.yaml` is already included).
3. Render automatically configures:
   - **Build**: `pip install -r backend/requirements.txt`
   - **Start**: `gunicorn --workers 2 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT app:app`
   - **Health Check**: `/api/health`
   - **Auto-generated `FLASK_SECRET_KEY`** and `FLASK_DEBUG=0`
   - **Persistent Disk** mounted at `/opt/render/project/src/instance` for `twin_domain.db`.
4. Set `CORS_ALLOWED_ORIGINS` to your Render URL (e.g. `https://twin-domain-encryption.onrender.com`).

> **Important Note on Free Ephemeral Tiers**: Free tiers without a persistent disk wipe local SQLite and `backend/storage/encrypted/` on container restart. Attach a persistent disk (or set `STORAGE_DIR=/opt/render/project/src/instance/storage`) for durable file storage.

---

## 3. Option B: PythonAnywhere (Free Persistent Filesystem)

1. Open a Bash console on PythonAnywhere and clone the repo:
   ```bash
   git clone https://github.com/SURYA00714/twin-domain-encryption.git
   cd twin-domain-encryption
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   ```
2. Create `.env` from `.env.example` and set a 64-char random `FLASK_SECRET_KEY` and `FLASK_DEBUG=0`.
3. In the **Web** tab, set **WSGI configuration file** to import `app` from `/home/<username>/twin-domain-encryption/app.py`.
4. Enable **Force HTTPS**.

---

## 4. Option C: Docker (Self-Hosted VPS + Reverse Proxy)

```bash
# Build production image
docker build -t twin-domain-encryption .

# Run with persistent volumes and strict env
docker run -d \
  --name twin-domain \
  -p 127.0.0.1:5000:5000 \
  -e FLASK_ENV=production \
  -e FLASK_DEBUG=0 \
  -e FLASK_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')" \
  -v twin_instance:/app/instance \
  -v twin_storage:/app/backend/storage \
  twin-domain-encryption
```

Place **Caddy** or **Nginx** in front of `127.0.0.1:5000` with `client_max_body_size 21M;` and automatic Let's Encrypt HTTPS.

---

## 5. Production Security Checklist

- [ ] `FLASK_DEBUG=0` in production environment.
- [ ] `FLASK_SECRET_KEY` set to a cryptographically random 32-byte hex string.
- [ ] HTTPS/TLS enabled (`.tdkey` packages and plaintext uploads must never traverse plain HTTP).
- [ ] `CORS_ALLOWED_ORIGINS` restricted to the deployed origin.
- [ ] `instance/` and `backend/storage/` permissions set to `0700` (handled automatically on startup).
- [ ] Never commit `.env`, `*.db`, `*.tdkey`, or `*.tdenc` to GitHub.
