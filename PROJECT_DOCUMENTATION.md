# Twin Domain Encryption: A Dual-Layer Cryptographic System for Secure File Storage and Data Protection

## 1. Abstract
Twin Domain Encryption is a modular Flask-based cryptographic backend system designed to protect sensitive text messages and binary files at rest and in transit. Extending the open-source `secure-file-share` baseline, the system implements a sequential dual-domain authenticated encryption architecture combining **AES-256-GCM (Domain A)** and **ChaCha20-Poly1305 (Domain B)** with independent 256-bit keys, Associated Authenticated Data (AAD) metadata binding, a versioned binary container (`.tdenc`), and Scrypt-protected key packages (`.tdkey`).

## 2. Introduction
Modern digital storage requires both confidentiality and integrity verification. Single-layer unauthenticated encryption leaves systems vulnerable to silent ciphertext tampering, while storing encryption keys alongside encrypted files in a database creates a single point of failure. This project addresses those gaps with an end-to-end dual-layer authenticated pipeline and strict key-separation principles.

## 3. Problem Statement
Existing lightweight file-sharing prototypes (including the inspected `Ahminsavage/secure-file-share` baseline) suffer from hardcoded fallback secrets, deterministic `AES-ECB` key wrapping, storage of wrapped keys inside SQLite, filename-collision overwrites, missing AAD metadata binding, and unhandled decryption exceptions.

## 4. Project Objectives
1. Provide stronger defense-in-depth data protection through a sequential two-domain authenticated encryption pipeline.
2. Protect sensitive files and text messages against unauthorized access and silent tampering.
3. Maintain confidentiality and integrity during storage and transfer using `.tdenc` containers.
4. Support secure key sharing between trusted parties via password-protected `.tdkey` packages.
5. Provide a clean REST API, SQLite audit history, empirical benchmarking, and automated security tests.

## 5. Existing System
The baseline repository (`Ahminsavage/secure-file-share`) is a 76-line monolithic Flask app using `pycryptodome` single-layer `AES-GCM`, `AES-ECB` key wrapping with a hardcoded fallback KEK in `config.py`, and an SQLite `File` table storing `enc_key`, `nonce`, and `tag`.

## 6. Existing System Limitations
- Hardcoded fallback `SECRET_KEY` and `FILE_KMS_KEK` in `config.py`.
- Insecure `AES-ECB` key wrapping (deterministic, unauthenticated).
- Encryption keys stored in the same SQLite database as file metadata.
- No AAD binding, no ChaCha20-Poly1305 domain, no REST API, no automated tests, and `debug=True` enabled.

## 7. Proposed System
A layered Python 3 / Flask backend separating HTTP routes, business services, cryptographic engines, and SQLite persistence. Plaintext is encrypted sequentially by `AES-256-GCM` and `ChaCha20-Poly1305` using two independent 256-bit keys, packed into a strict binary `.tdenc` container, while keys are managed externally via Scrypt-encrypted `.tdkey` files.

## 8. Proposed System Advantages
- Zero raw keys or passwords stored in SQLite.
- Both algorithms are NIST/IETF-standardized AEAD ciphers (`cryptography.hazmat`).
- Tampering with any header byte, nonce, algorithm ID, metadata, or ciphertext is immediately rejected (`HTTP 409`).
- Modular, testable architecture suitable for local execution or Gunicorn + HTTPS deployment.

## 9. System Requirements
- **Software**: Python 3.12+, Flask 3.1.0, `cryptography` 44.0.0, SQLAlchemy 2.0.36, `psutil` 6.1.0, `pytest` 8.3.4, SQLite 3.
- **Hardware**: Standard x86_64/ARM64 CPU, 512 MB+ RAM, 100 MB+ disk space.

## 10. System Architecture
```text
Client -> Flask REST API (/api/*) -> Services (File, Storage, Integrity, Benchmark)
                                        |
                                        +-> Crypto (TwinEngine -> AES-256-GCM + ChaCha20-Poly1305)
                                        +-> KeyManager (Scrypt + AES-256-GCM .tdkey)
                                        +-> ContainerFormat (.tdenc binary)
                                        +-> SQLite (files, operations, benchmarks)
```

## 11. Module Descriptions
- `backend/crypto/aes_engine.py`: Domain A (`AES-256-GCM`) keygen, 96-bit nonce, AAD encrypt/decrypt.
- `backend/crypto/chacha_engine.py`: Domain B (`ChaCha20-Poly1305`) keygen, 96-bit nonce, AAD encrypt/decrypt.
- `backend/crypto/twin_engine.py`: Coordinates sequential `A -> B` encryption and reverse `B -> A` decryption.
- `backend/crypto/key_manager.py`: 256-bit key pair generation and Scrypt `.tdkey` export/import.
- `backend/crypto/container_format.py`: Versioned `.tdenc` binary packing/unpacking with strict bounds validation.
- `backend/services/file_service.py` & `storage_service.py`: 20 MB limit enforcement, UUID storage, `0600` temp cleanup.
- `backend/services/integrity.py` & `benchmark.py`: Tamper rejection and empirical performance measurement.

## 12. Algorithm Descriptions
- **AES-256-GCM**: 256-bit AES in Galois/Counter Mode with 96-bit random nonce and 128-bit GHASH authentication tag.
- **ChaCha20-Poly1305**: 256-bit ChaCha20 stream cipher with 96-bit random nonce and 128-bit Poly1305 MAC tag.
- **Scrypt KDF**: Memory-hard password-based KDF (`N=32768`, `r=8`, `p=1`, `length=32`) used to wrap `.tdkey` packages.
- *Note*: Two sequential AEAD layers represent a dual-layer experimental architecture; security still depends on key secrecy, unique nonces, and proper implementation. Chaotic-map encryption is not part of this implementation.

## 13. Encryption Workflow
`Input -> Validate (<= 20 MB) -> Generate/Import Keys -> Domain A (AES-256-GCM + AAD_A) -> Intermediate Ciphertext -> Domain B (ChaCha20-Poly1305 + AAD_B) -> Final Ciphertext -> Pack .tdenc -> Store/Return`

## 14. Decryption Workflow
`.tdenc Container -> Validate Magic/Version/Bounds -> Unlock .tdkey (if used) -> Domain B Decrypt (verify tag & AAD_B) -> Domain A Decrypt (verify tag & AAD_A) -> Verify & Return Original Bytes`

## 15. Key Management
Keys are generated independently using CSPRNG (`AESGCM.generate_key(256)` and `ChaCha20Poly1305.generate_key()`). Exported `.tdkey` packages derive a 256-bit wrapping key via Scrypt and encrypt the 64-byte concatenated key pair using `AES-256-GCM`. Keys are never persisted in SQLite; losing the `.tdkey` or its password results in permanent inability to decrypt.

## 16. Database Design
SQLite (`instance/twin_domain.db`, WAL mode, foreign keys enabled) with three tables:
- `files`: `id` (UUID PK), `original_filename`, `stored_filename`, `file_extension`, `original_size`, `encrypted_size`, `created_at`, `storage_status`.
- `operations`: `id`, `file_id` (FK), `operation_type`, `algorithm_configuration`, `processing_duration`, `operation_status`, `timestamp`.
- `benchmarks`: `id`, `algorithm_mode`, `file_size`, `encryption_time`, `decryption_time`, `throughput`, `memory_usage`, `test_timestamp`.

## 17. Input Design
- Text encryption: JSON `{"text": "...", "aes_key_b64": "...", "chacha_key_b64": "..."}`.
- File encryption: `multipart/form-data` with `file` (max 20 MB) and keys or `.tdkey` + `password`.

## 18. Output Design
- Consistent JSON envelope: `{"status": "success"|"error", "data"|"error": ...}`.
- Binary downloads for `.tdenc` encrypted containers, `.tdkey` key packages, and decrypted original files.

## 19. Testing Methodology
Automated `pytest` suite (`backend/tests/`, 25 test cases) covering unit tests (`test_aes.py`, `test_chacha.py`, `test_twin.py`, `test_keys.py`, `test_container.py`), service/storage tests (`test_files.py`, `test_integrity.py`), and end-to-end Flask API tests (`test_api.py`).

## 20. Benchmarking Methodology
Executed `backend/services/benchmark.py` using `time.perf_counter()` and `tracemalloc` across identical random payloads of 10 KB, 100 KB, 1 MB, 5 MB, 10 MB, and 20 MB for `AES-256-GCM`, `ChaCha20-Poly1305`, and `Twin-Domain`.

## 21. Results and Discussion
### Automated Test Summary
All **25 / 25** automated tests passed (`pytest -v backend/tests/` in 1.62s), verifying byte-for-byte recovery, wrong-key rejection, tamper detection, path-traversal defense, temp-file cleanup, and secret-free logging.

### Empirical Benchmark Results (Actual Measurements)
| Mode | Size | Encrypt (ms) | Decrypt (ms) | Throughput (MB/s) | Peak Traced Mem (MB) | Overhead (B) |
|---|---:|---:|---:|---:|---:|---:|
| AES-256-GCM | 10 KB | 1.215 | 0.040 | 15.56 | 0.02 | 28 |
| ChaCha20-Poly1305 | 10 KB | 0.043 | 0.039 | 238.66 | 0.02 | 28 |
| Twin-Domain | 10 KB | 0.286 | 0.186 | 41.35 | 0.04 | 197 |
| AES-256-GCM | 1 MB | 0.935 | 0.988 | 1040.17 | 2.00 | 28 |
| ChaCha20-Poly1305 | 1 MB | 1.425 | 2.033 | 578.34 | 2.00 | 28 |
| Twin-Domain | 1 MB | 2.989 | 1.966 | 403.67 | 4.00 | 199 |
| AES-256-GCM | 10 MB | 10.845 | 10.206 | 950.07 | 20.00 | 28 |
| ChaCha20-Poly1305 | 10 MB | 13.303 | 13.616 | 742.99 | 20.00 | 28 |
| Twin-Domain | 10 MB | 32.908 | 22.499 | 360.96 | 40.00 | 200 |
| AES-256-GCM | 20 MB | 20.230 | 22.426 | 937.74 | 40.00 | 28 |
| ChaCha20-Poly1305 | 20 MB | 27.289 | 27.826 | 725.76 | 40.00 | 28 |
| Twin-Domain | 20 MB | 65.293 | 52.192 | 340.47 | 80.00 | 200 |

As expected, sequential dual-domain encryption incurs roughly 2.2x–2.8x latency and 2x peak memory compared to a single cipher pass, while keeping 20 MB round-trip processing under ~120 ms.

## 22. Limitations
- Uploads are capped at 20 MB because the current AEAD implementation processes payloads in memory rather than chunked streaming.
- Single-user local workspace (no multi-user authentication).
- Lost `.tdkey` packages or passwords cannot be recovered.

## 23. Future Enhancements
- Authenticated chunked streaming for files > 20 MB.
- Optional HTML5/CSS3/JS presentation layer consuming `/api/*`.
- Multi-user authentication with per-user access control.
- Experimental chaotic-map research module (explicitly separated from production AEAD).

## 24. Conclusion
The Twin Domain Encryption backend delivers a complete, verified, and well-documented dual-layer cryptographic system that resolves the security flaws of the baseline repository and meets all functional, security, and benchmarking requirements.

## 25. References
1. Ahminsavage, *secure-file-share* (MIT): https://github.com/Ahminsavage/secure-file-share
2. Python `cryptography` AEAD Documentation: https://cryptography.io/en/latest/hazmat/primitives/aead/
3. NIST SP 800-38D (AES-GCM) & RFC 8439 (ChaCha20-Poly1305).
4. Flask Documentation: https://flask.palletsprojects.com/
