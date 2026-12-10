# Twin Domain Encryption

> **A Dual-Layer Cryptographic System for Secure File Storage & Message Protection**  
> Sequential Authenticated Encryption: **AES-256-GCM (Domain A)** &rarr; **ChaCha20-Poly1305 (Domain B)**

[![CI — Twin Domain Encryption](https://github.com/SURYA00714/twin-domain-encryption/actions/workflows/ci.yml/badge.svg)](https://github.com/SURYA00714/twin-domain-encryption/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/Python-3.12+-00FF66?style=flat-square&logo=python&logoColor=white)
![Flask 3.1](https://img.shields.io/badge/Flask-3.1.0-00FF66?style=flat-square&logo=flask&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-00FF66?style=flat-square)

---

## Overview

**Twin Domain Encryption** is a modular, testable final-year B.Sc. Computer Science cryptographic web application. Extending and re-architecting [`Ahminsavage/secure-file-share`](https://github.com/Ahminsavage/secure-file-share) (MIT License retained), it replaces single-layer encryption and database-stored `AES-ECB` wrapped keys with a **zero-key-persistence**, dual-domain AEAD pipeline and an AMOLED Black & Phosphor Green cybersecurity console.

### Key Capabilities

- **Sequential Dual-Domain AEAD**: Encrypts UTF-8 messages and arbitrary binary files (`.txt`, `.pdf`, `.docx`, `.png`, `.jpg`, `.zip`, `.mp3`, `.mp4`) up to **20 MB** through `AES-256-GCM` (Domain A) followed by `ChaCha20-Poly1305` (Domain B), and decrypts strictly in reverse order (`Domain B -> Domain A`).
- **Zero Key Persistence**: Generates two independent 256-bit CSPRNG keys. Raw keys and passphrases are **never** stored in SQLite.
- **Scrypt Key Packages (`.tdkey`)**: Export and import key pairs protected by `Scrypt` (`N=32768, r=8, p=1`) + `AES-256-GCM`.
- **Versioned Binary Container (`.tdenc`)**: Custom big-endian binary format with strict length bounds, AAD metadata binding, and zero unsafe deserialization (`pickle` is never used).
- **Multi-Page Cybersecurity UI**:
  - `/` — Centered landing page with interactive **3D Dotted & ASCII Globe with Animated Arcs** behind the hero, top-fading cipher rain, and full project overview.
  - `/study-guide` — Two-level Study Guide (**Level 1: 10-Year-Old Friendly** first, **Level 2: Detailed Engineering & Viva Reference** second) covering abbreviations, stack, algorithms, SQLite schema, and baseline vs. proposed comparison.
  - `/encrypt` — Operational Key Vault (`.tdkey`), Message Cipher, and Encrypted File Vault (`.tdenc`).
  - `/architecture` — Interactive protocol & `.tdenc` binary byte-offset specification.
  - `/benchmarks` — Live `time.perf_counter()` + `tracemalloc` benchmark runner and SQLite Audit Log.

---

## Cryptographic Pipeline

```text
Plaintext (UTF-8 / Binary <= 20 MB)
   │
   ▼  [Domain A: AES-256-GCM | 256-bit Key_A | 96-bit Nonce_A | AAD_A]
Intermediate Ciphertext
   │
   ▼  [Domain B: ChaCha20-Poly1305 | 256-bit Key_B | 96-bit Nonce_B | AAD_B]
Final Ciphertext ──► Versioned .tdenc Binary Container
```

Decryption executes strictly in reverse order (**Domain B &rarr; Domain A**). Any modification to the header, nonce, algorithm ID, metadata, or ciphertext fails AEAD tag verification (`HTTP 409`) without exposing partial plaintext.

---

## Quickstart (Localhost)

```bash
# 1. Clone the repository
git clone https://github.com/SURYA00714/twin-domain-encryption.git
cd twin-domain-encryption

# 2. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install pinned dependencies
pip install -r backend/requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and set a strong FLASK_SECRET_KEY

# 5. Launch the server (initializes SQLite automatically)
python app.py
# Open http://127.0.0.1:5000/
```

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service, SQLite, and storage health check |
| `POST` | `/api/keys/generate` | Generate two independent 256-bit keys |
| `POST` | `/api/keys/export` | Export Scrypt-protected `.tdkey` package |
| `POST` | `/api/keys/import` | Unlock & validate `.tdkey` package |
| `POST` | `/api/encrypt` | Encrypt UTF-8 text (JSON) or file (multipart) |
| `POST` | `/api/decrypt` | Verify & decrypt `.tdenc` container |
| `POST` | `/api/files/upload` | Encrypt & store file as `<uuid>.tdenc` |
| `GET` | `/api/files` | List stored encrypted file metadata |
| `GET` | `/api/files/<id>/download` | Download `.tdenc` container |
| `DELETE` | `/api/files/<id>` | Delete `.tdenc` file and metadata |
| `GET` | `/api/history` | Retrieve SQLite operation audit log |
| `GET` | `/api/analytics` | Retrieve stored benchmark results |
| `POST` | `/api/analytics/benchmark` | Run live empirical benchmark suite |

---

## Testing & Empirical Benchmarks

```bash
# Run full 25-test security & functional suite
pytest -v backend/tests/
```

Empirical measurements (20 MB random payload, Python 3.12, `cryptography==44.0.0`):

| Mode | Encrypt (ms) | Decrypt (ms) | Throughput (MB/s) | Peak Traced Mem (MB) |
|---|---:|---:|---:|---:|
| `AES-256-GCM` | 20.230 | 22.426 | 937.74 | 40.00 |
| `ChaCha20-Poly1305` | 27.289 | 27.826 | 725.76 | 40.00 |
| `Twin-Domain (A+B)` | 65.293 | 52.192 | 340.47 | 80.00 |

---

## Online Deployment Notes

For production / demo hosting on **Render** (with Persistent Disk) or **PythonAnywhere**:

```bash
gunicorn -w 2 -b 0.0.0.0:$PORT app:app
```

- Set `FLASK_DEBUG=0` and a strong `FLASK_SECRET_KEY` in platform environment variables.
- Always serve behind HTTPS/TLS so `.tdkey` packages and plaintext are protected in transit.

---

## License & Attribution

Licensed under the [MIT License](LICENSE).  
Baseline inspiration & copyright retained from [`Ahminsavage/secure-file-share`](https://github.com/Ahminsavage/secure-file-share) (Copyright &copy; 2025 Ahminsavage).  
Extended documentation available in [`PROJECT_DOCUMENTATION.md`](PROJECT_DOCUMENTATION.md).
