"""Benchmark conventional and post-quantum cryptography via cryptography/OpenSSL."""

from __future__ import annotations

import math
import os
import platform
import statistics
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from cryptography import __version__ as cryptography_version
from cryptography.hazmat.backends.openssl.backend import backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa, x25519

try:
    from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem

    _HAS_PQ_MODULES = True
except ImportError:
    mlkem = None  # type: ignore[assignment]
    mldsa = None  # type: ignore[assignment]
    _HAS_PQ_MODULES = False


@dataclass(frozen=True)
class LatencyStats:
    mean_ms: float
    median_ms: float
    p95_ms: float


@dataclass
class BenchmarkResult:
    algorithm: str
    category: str
    keygen: LatencyStats | None = None
    encaps: LatencyStats | None = None
    decaps: LatencyStats | None = None
    sign: LatencyStats | None = None
    verify: LatencyStats | None = None
    public_key_bytes: int = 0
    private_key_bytes: int = 0
    signature_bytes: int = 0
    ciphertext_bytes: int = 0
    notes: list[str] = field(default_factory=list)


def _calc_stats(times: list[float]) -> LatencyStats:
    """Mean, median, and 95th percentile (milliseconds).

    Uses the nearest-rank percentile convention: sort the samples, then take
    the element at index ``ceil(0.95 * n) - 1``. This is the standard
    definition used by most stats libraries and avoids returning the maximum
    observation for common sample sizes (for n=20, int(20*0.95)=19 would
    return the max; ceil(20*0.95)-1=18 returns the 19th value).
    """
    ordered = sorted(times)
    idx = math.ceil(len(ordered) * 0.95) - 1
    idx = max(idx, 0)
    if idx >= len(ordered):
        idx = len(ordered) - 1
    return LatencyStats(
        mean_ms=statistics.mean(ordered),
        median_ms=statistics.median(ordered),
        p95_ms=ordered[idx],
    )


def _raw_public_bytes(key: Any) -> bytes:
    if hasattr(key, "public_bytes_raw"):
        return bytes(key.public_bytes_raw())
    return bytes(
        key.public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw
        )
    )


def _raw_private_bytes(key: Any) -> bytes:
    if hasattr(key, "private_bytes_raw"):
        return bytes(key.private_bytes_raw())
    return bytes(
        key.private_bytes(
            serialization.Encoding.Raw,
            serialization.PrivateFormat.Raw,
            serialization.NoEncryption(),
        )
    )


def pq_available() -> bool:
    if not _HAS_PQ_MODULES:
        return False
    try:
        mlkem.MLKEM768PrivateKey.generate()
        mldsa.MLDSA65PrivateKey.generate()
        return True
    except Exception:  # noqa: BLE001
        return False


def benchmark_x25519(iterations: int) -> BenchmarkResult:
    keygen_times: list[float] = []
    exchange_times: list[float] = []
    reverse_times: list[float] = []

    recipient = x25519.X25519PrivateKey.generate()
    recipient_public = recipient.public_key()

    for _ in range(iterations):
        start = time.perf_counter()
        ephemeral = x25519.X25519PrivateKey.generate()
        keygen_times.append((time.perf_counter() - start) * 1000)

        ephemeral_public = ephemeral.public_key()

        start = time.perf_counter()
        shared_a = ephemeral.exchange(recipient_public)
        exchange_times.append((time.perf_counter() - start) * 1000)

        start = time.perf_counter()
        shared_b = recipient.exchange(ephemeral_public)
        reverse_times.append((time.perf_counter() - start) * 1000)

        assert shared_a == shared_b

    return BenchmarkResult(
        algorithm="X25519",
        category="key_agreement",
        keygen=_calc_stats(keygen_times),
        encaps=_calc_stats(exchange_times),
        decaps=_calc_stats(reverse_times),
        public_key_bytes=len(recipient_public.public_bytes_raw()),
        private_key_bytes=len(recipient.private_bytes_raw()),
        ciphertext_bytes=len(ephemeral_public.public_bytes_raw()),
        notes=[
            (
                "X25519 is Diffie-Hellman key agreement, not a KEM. "
                "'encaps' timing is one side of the exchange (ephemeral "
                "private x recipient public); 'decaps' is the other side "
                "(recipient private x ephemeral public). Both produce the "
                "same shared secret. ML-KEM 'encaps'/'decaps' are not "
                "equivalent — compare timings only within the same category."
            )
        ],
    )


def benchmark_mlkem(algorithm: str, private_key_cls: Any, iterations: int) -> BenchmarkResult:
    keygen_times: list[float] = []
    encaps_times: list[float] = []
    decaps_times: list[float] = []

    public_bytes = b""
    private_bytes = b""
    ciphertext = b""

    for _ in range(iterations):
        start = time.perf_counter()
        private_key = private_key_cls.generate()
        keygen_times.append((time.perf_counter() - start) * 1000)

        public_key = private_key.public_key()

        start = time.perf_counter()
        shared_a, ciphertext = public_key.encapsulate()
        encaps_times.append((time.perf_counter() - start) * 1000)

        start = time.perf_counter()
        shared_b = private_key.decapsulate(ciphertext)
        decaps_times.append((time.perf_counter() - start) * 1000)

        assert shared_a == shared_b

        public_bytes = _raw_public_bytes(public_key)
        private_bytes = _raw_private_bytes(private_key)

    return BenchmarkResult(
        algorithm=algorithm,
        category="kem",
        keygen=_calc_stats(keygen_times),
        encaps=_calc_stats(encaps_times),
        decaps=_calc_stats(decaps_times),
        public_key_bytes=len(public_bytes),
        private_key_bytes=len(private_bytes),
        ciphertext_bytes=len(ciphertext),
        notes=["private key size is seed-form raw bytes, not expanded secret key"],
    )


def benchmark_mldsa(algorithm: str, private_key_cls: Any, iterations: int) -> BenchmarkResult:
    message = b"CipherScope benchmark message"
    keygen_times: list[float] = []
    sign_times: list[float] = []
    verify_times: list[float] = []

    public_bytes = b""
    private_bytes = b""
    signature = b""

    for _ in range(iterations):
        start = time.perf_counter()
        private_key = private_key_cls.generate()
        keygen_times.append((time.perf_counter() - start) * 1000)

        start = time.perf_counter()
        signature = private_key.sign(message)
        sign_times.append((time.perf_counter() - start) * 1000)

        public_key = private_key.public_key()

        start = time.perf_counter()
        public_key.verify(signature, message)
        verify_times.append((time.perf_counter() - start) * 1000)

        public_bytes = _raw_public_bytes(public_key)
        private_bytes = _raw_private_bytes(private_key)

    return BenchmarkResult(
        algorithm=algorithm,
        category="signature",
        keygen=_calc_stats(keygen_times),
        sign=_calc_stats(sign_times),
        verify=_calc_stats(verify_times),
        public_key_bytes=len(public_bytes),
        private_key_bytes=len(private_bytes),
        signature_bytes=len(signature),
        notes=["private key size is seed-form raw bytes, not expanded secret key"],
    )


def benchmark_rsa(iterations: int) -> BenchmarkResult:
    message = b"CipherScope benchmark message"
    keygen_times: list[float] = []
    sign_times: list[float] = []
    verify_times: list[float] = []

    signature = b""
    public_bytes = b""
    private_bytes = b""

    for _ in range(iterations):
        start = time.perf_counter()
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        keygen_times.append((time.perf_counter() - start) * 1000)

        start = time.perf_counter()
        signature = private_key.sign(
            message, padding.PKCS1v15(), hashes.SHA256()
        )
        sign_times.append((time.perf_counter() - start) * 1000)

        public_key = private_key.public_key()

        start = time.perf_counter()
        public_key.verify(
            signature, message, padding.PKCS1v15(), hashes.SHA256()
        )
        verify_times.append((time.perf_counter() - start) * 1000)

        public_bytes = public_key.public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        private_bytes = private_key.private_bytes(
            serialization.Encoding.DER,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )

    return BenchmarkResult(
        algorithm="RSA-2048",
        category="signature",
        keygen=_calc_stats(keygen_times),
        sign=_calc_stats(sign_times),
        verify=_calc_stats(verify_times),
        public_key_bytes=len(public_bytes),
        private_key_bytes=len(private_bytes),
        signature_bytes=len(signature),
        notes=["sizes are DER-encoded; RSA key generation is much slower than PQ"],
    )


def benchmark_ecdsa(iterations: int) -> BenchmarkResult:
    message = b"CipherScope benchmark message"
    keygen_times: list[float] = []
    sign_times: list[float] = []
    verify_times: list[float] = []

    signature = b""
    public_bytes = b""
    private_bytes = b""

    for _ in range(iterations):
        start = time.perf_counter()
        private_key = ec.generate_private_key(ec.SECP256R1())
        keygen_times.append((time.perf_counter() - start) * 1000)

        start = time.perf_counter()
        signature = private_key.sign(message, ec.ECDSA(hashes.SHA256()))
        sign_times.append((time.perf_counter() - start) * 1000)

        public_key = private_key.public_key()

        start = time.perf_counter()
        public_key.verify(signature, message, ec.ECDSA(hashes.SHA256()))
        verify_times.append((time.perf_counter() - start) * 1000)

        public_bytes = public_key.public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint,
        )
        private_bytes = private_key.private_bytes(
            serialization.Encoding.DER,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )

    return BenchmarkResult(
        algorithm="ECDSA-P256",
        category="signature",
        keygen=_calc_stats(keygen_times),
        sign=_calc_stats(sign_times),
        verify=_calc_stats(verify_times),
        public_key_bytes=len(public_bytes),
        private_key_bytes=len(private_bytes),
        signature_bytes=len(signature),
        notes=["ECDSA signature size varies because DER encoding is variable length"],
    )


def benchmark_all(iterations: int = 20) -> list[BenchmarkResult]:
    if iterations < 1:
        raise ValueError("iterations must be >= 1")

    results: list[BenchmarkResult] = [
        benchmark_x25519(iterations),
        benchmark_rsa(iterations),
        benchmark_ecdsa(iterations),
    ]

    if _HAS_PQ_MODULES and pq_available():
        results.extend(
            [
                benchmark_mlkem("ML-KEM-768", mlkem.MLKEM768PrivateKey, iterations),
                benchmark_mlkem("ML-KEM-1024", mlkem.MLKEM1024PrivateKey, iterations),
                benchmark_mldsa("ML-DSA-44", mldsa.MLDSA44PrivateKey, iterations),
                benchmark_mldsa("ML-DSA-65", mldsa.MLDSA65PrivateKey, iterations),
                benchmark_mldsa("ML-DSA-87", mldsa.MLDSA87PrivateKey, iterations),
            ]
        )

    return results


def environment_metadata() -> dict[str, Any]:
    return {
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "cpu_count": os.cpu_count() or 0,
        "cryptography_version": cryptography_version,
        "openssl_version": backend.openssl_version_text(),
    }


def results_to_payload(results: list[BenchmarkResult]) -> dict[str, Any]:
    notes: list[str] = []
    if not pq_available():
        notes.append(
            "Post-quantum algorithms were not available in the current backend."
        )
    return {
        "schema_version": "1.0",
        "environment": environment_metadata(),
        "results": [asdict(r) for r in results],
        "notes": notes,
    }
