"""Empirical performance benchmarking service for AES-256-GCM, ChaCha20-Poly1305, and Twin-Domain."""

from dataclasses import dataclass
import os
import time
import tracemalloc
import psutil

from backend.crypto import aes_engine, chacha_engine
from backend.crypto.key_manager import generate_twin_keys
from backend.crypto.twin_engine import decrypt_container, encrypt_data

DEFAULT_BENCHMARK_SIZES = [
    10 * 1024,          # 10 KB
    100 * 1024,         # 100 KB
    1024 * 1024,        # 1 MB
    5 * 1024 * 1024,    # 5 MB
    10 * 1024 * 1024,   # 10 MB
    20 * 1024 * 1024,   # 20 MB
]


@dataclass(frozen=True)
class BenchmarkEntry:
    algorithm_mode: str
    file_size: int
    encrypted_size: int
    overhead_bytes: int
    encryption_time: float
    decryption_time: float
    throughput_mb_s: float
    memory_usage_mb: float


def _measure_mode(mode: str, payload: bytes) -> BenchmarkEntry:
    keys = generate_twin_keys()
    size_mb = len(payload) / (1024 * 1024)
    process = psutil.Process(os.getpid())

    tracemalloc.start()
    try:
        if mode == "AES-256-GCM":
            t0 = time.perf_counter()
            nonce, ct = aes_engine.encrypt(payload, keys.aes_key)
            t1 = time.perf_counter()
            pt = aes_engine.decrypt(ct, keys.aes_key, nonce)
            t2 = time.perf_counter()
            assert pt == payload
            encrypted_size = len(nonce) + len(ct)

        elif mode == "ChaCha20-Poly1305":
            t0 = time.perf_counter()
            nonce, ct = chacha_engine.encrypt(payload, keys.chacha_key)
            t1 = time.perf_counter()
            pt = chacha_engine.decrypt(ct, keys.chacha_key, nonce)
            t2 = time.perf_counter()
            assert pt == payload
            encrypted_size = len(nonce) + len(ct)

        elif mode == "Twin-Domain":
            t0 = time.perf_counter()
            enc = encrypt_data(payload, keys, original_filename="bench.bin")
            t1 = time.perf_counter()
            dec = decrypt_container(enc.container_bytes, keys)
            t2 = time.perf_counter()
            assert dec.plaintext == payload
            encrypted_size = enc.encrypted_size
        else:
            raise ValueError(f"Unsupported benchmark mode: {mode}")

        _, peak_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    enc_time = max(t1 - t0, 1e-9)
    dec_time = max(t2 - t1, 1e-9)
    total_time = enc_time + dec_time
    # Combined round-trip throughput (2 * size_mb / total_time)
    throughput = (2.0 * size_mb) / total_time
    # Report peak traced allocation in MB (fallback to RSS if 0)
    mem_mb = peak_bytes / (1024 * 1024)
    if mem_mb <= 0:
        mem_mb = process.memory_info().rss / (1024 * 1024)

    return BenchmarkEntry(
        algorithm_mode=mode,
        file_size=len(payload),
        encrypted_size=encrypted_size,
        overhead_bytes=encrypted_size - len(payload),
        encryption_time=enc_time,
        decryption_time=dec_time,
        throughput_mb_s=throughput,
        memory_usage_mb=mem_mb,
    )


def run_benchmark_suite(sizes: list[int] | None = None) -> list[BenchmarkEntry]:
    """Run all three encryption modes against identical deterministic random payloads."""
    target_sizes = sizes or DEFAULT_BENCHMARK_SIZES
    modes = ["AES-256-GCM", "ChaCha20-Poly1305", "Twin-Domain"]
    results: list[BenchmarkEntry] = []

    for size in target_sizes:
        payload = os.urandom(size)
        for mode in modes:
            results.append(_measure_mode(mode, payload))

    return results
