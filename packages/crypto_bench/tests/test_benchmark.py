"""Tests for the benchmark engine."""

from __future__ import annotations

import json

import pytest

from cipherscope_bench.benchmark import (
    LatencyStats,
    _calc_stats,
    benchmark_all,
    benchmark_mldsa,
    benchmark_mlkem,
    benchmark_x25519,
    pq_available,
    results_to_payload,
)


def test_calc_stats() -> None:
    stats = _calc_stats([1.0, 2.0, 3.0, 4.0, 5.0])
    assert isinstance(stats, LatencyStats)
    assert stats.mean_ms == 3.0
    assert stats.median_ms == 3.0
    assert stats.p95_ms == 5.0


def test_x25519_benchmark() -> None:
    result = benchmark_x25519(iterations=2)
    assert result.algorithm == "X25519"
    assert result.keygen is not None
    assert result.encaps is not None
    assert result.decaps is not None
    assert result.public_key_bytes == 32


def test_benchmark_all_and_serialization() -> None:
    results = benchmark_all(iterations=2)
    assert len(results) >= 3
    names = {r.algorithm for r in results}
    assert "RSA-2048" in names
    assert "ECDSA-P256" in names
    assert "X25519" in names

    payload = results_to_payload(results)
    json.dumps(payload)
    assert "environment" in payload
    assert "results" in payload
    assert len(payload["results"]) == len(results)


@pytest.mark.skipif(not pq_available(), reason="PQ backend not available")
def test_mlkem_roundtrip() -> None:
    from cryptography.hazmat.primitives.asymmetric import mlkem

    result = benchmark_mlkem("ML-KEM-768", mlkem.MLKEM768PrivateKey, iterations=1)
    assert result.algorithm == "ML-KEM-768"
    assert result.public_key_bytes == 1184
    assert result.ciphertext_bytes == 1088
    assert result.encaps is not None
    assert result.decaps is not None


@pytest.mark.skipif(not pq_available(), reason="PQ backend not available")
def test_mldsa_roundtrip() -> None:
    from cryptography.hazmat.primitives.asymmetric import mldsa

    result = benchmark_mldsa("ML-DSA-65", mldsa.MLDSA65PrivateKey, iterations=1)
    assert result.algorithm == "ML-DSA-65"
    assert result.signature_bytes == 3309
    assert result.sign is not None
    assert result.verify is not None


def test_p95_uses_nearest_rank_not_max() -> None:
    """CSP-05 regression: P95 for n=20 must not be the maximum."""
    samples = [float(i) for i in range(1, 21)]  # 1.0 .. 20.0
    stats = _calc_stats(samples)
    # nearest-rank: ceil(20 * 0.95) - 1 = 18 -> value 19.0
    assert stats.p95_ms == 19.0
    assert stats.p95_ms != 20.0


def test_p95_single_sample() -> None:
    stats = _calc_stats([42.0])
    assert stats.p95_ms == 42.0


def test_p95_small_sample() -> None:
    # n=5: ceil(5 * 0.95) - 1 = 4 -> 5th element
    stats = _calc_stats([1.0, 2.0, 3.0, 4.0, 5.0])
    assert stats.p95_ms == 5.0


def test_x25519_category_is_key_agreement() -> None:
    """CSP-05: X25519 is key agreement, not a KEM."""
    result = benchmark_x25519(iterations=1)
    assert result.category == "key_agreement"
    assert result.category != "kem"


def test_mlkem_category_is_kem() -> None:
    """ML-KEM stays in the KEM category."""
    if not pq_available():
        pytest.skip("PQ backend not available")
    from cryptography.hazmat.primitives.asymmetric import mlkem

    result = benchmark_mlkem(
        "ML-KEM-768", mlkem.MLKEM768PrivateKey, iterations=1
    )
    assert result.category == "kem"