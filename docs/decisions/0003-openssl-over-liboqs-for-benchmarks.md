# ADR 0003 — Use OpenSSL (via `cryptography`) for Benchmarks Instead of liboqs

**Status:** Accepted
**Date:** 2026-12-14
**Context:** M4 (Benchmark Engine)

## Context

M4 benchmarks conventional (RSA, ECDSA, X25519) and post-quantum
(ML-KEM, ML-DSA) algorithms. Master spec §5.7 says:

> OpenSSL 3.5+ should be evaluated as a primary implementation option,
> including provider and algorithm availability. liboqs may be evaluated as
> an additional implementation option where appropriate.

The initial plan in `specs/004-benchmark-engine/spec.md` named `liboqs` as
the PQC backend. We tried that path first and learned two things:

1. **`liboqs-python` builds the C library from source on first import.**
   The full build compiles dozens of algorithms for multiple architectures
   (Falcon, Mayo, UOV, SPHINCS+, Kyber, Dilithium, and many more). On this
   developer's WSL2 machine it ran for hours and never finished.
2. **Even a minimal build hits upstream CMake friction.** Attempting to
   restrict the build to only ML-KEM-768 and ML-DSA-65 with
   `-DOQS_MINIMAL_BUILD` still required disabling OpenSSL detection
   (`-DOQS_USE_OPENSSL=OFF`) because `liboqs 0.10.0`'s CMake could not find
   `libcrypto` under CMake 4.2. Then the ninja build stalled under memory
   pressure.

While that was failing, two facts were discovered:

- **System OpenSSL 3.5.5** ships ML-KEM-512, ML-KEM-768, ML-KEM-1024,
  ML-DSA-44, ML-DSA-65, and ML-DSA-87 in the default provider. Verified
  with:
  ```bash
  openssl list -kem-algorithms | grep -i ml-kem
  openssl list -signature-algorithms | grep -i ml-dsa
  ```

cryptography 51.x (the Python package already in the venv for
conventional crypto) bundles OpenSSL 4.1.1 and exposes the PQC APIs
directly:

```python
from cryptography.hazmat.primitives.asymmetric import mlkem, mldsa
```

## Decision

Use cryptography (OpenSSL) as the sole benchmark backend. Do not depend
on liboqs.

packages/crypto_bench/pyproject.toml depends on
cryptography>=47.0.0 only.

Classical baselines use cryptography's RSA, ECDSA, and X25519.

Post-quantum algorithms use cryptography.hazmat.primitives.asymmetric.mlkem
and .mldsa, which dispatch to the OpenSSL bundled in the wheel.

Benchmark results record the runtime environment, including the exact
OpenSSL version reported by
cryptography.hazmat.backends.openssl.backend.openssl_version_text().

This matches master spec §5.7's preference for OpenSSL 3.5+ as the primary
implementation. liboqs is not required.

## Consequences

### Positive

No C build. pip install cryptography gives you the algorithms. The
full M4 test suite runs in seconds, not hours.

One dependency covers both classical and post-quantum algorithms.

Versioned environment metadata comes from the same library. No
question of "which OpenSSL did it link against?" — cryptography's wheel
ships its own.

Master spec alignment. OpenSSL is a primary implementation option
per §5.7, so the choice is not a compromise.

Verified against system OpenSSL. Both openssl list (system, 3.5.5)
and cryptography's bundled OpenSSL (4.1.1) expose the expected ML-KEM
and ML-DSA variants, so the benchmark output is not relying on an
unverified library claim.

### Negative

Limited to what OpenSSL exposes. Current cryptography exposes
ML-KEM-768/1024 and ML-DSA-44/65/87, plus X25519/RSA/ECDSA. It does not
currently expose SLH-DSA, ML-KEM-512, or many non-NIST algorithms that
liboqs would offer. The M4 spec listed SLH-DSA as a target in §3.2;
that target is not implemented in benchmark.py. This is documented as a
known limitation in the code.

Bundled OpenSSL version lags the system. cryptography 51.x ships
OpenSSL 4.1.1 while the system is on 3.5.5. In future, if a PQC API is
only available in one but not the other, results reflect whichever the
wheel bundles. The environment metadata records this so a reader can
reproduce or compare.

Not directly comparable to liboqs benchmarks from literature.
Algorithms may be compiled with different optimizations, different
AVX2 gates, different random sources. Any external comparison must
account for that.

## Alternatives considered

### liboqs via prebuilt wheels

There are no maintained cp314 manylinux wheels for liboqs-python at time
of writing. Building from source on the developer machine stalled. Rejected.

### liboqs via apt / distro package

Ubuntu's universe repo has liboqs in some releases. Could work, but the
Python wrapper still needs to find the shared library and the wheel
versioning has to line up with the distro package. Adds packaging risk and
does not address the "which algorithms are enabled?" question. Not worth
the complexity when OpenSSL already has what we need.

### Both backends (OpenSSL for classical, liboqs for PQC)

Doubles the dependency surface and the failure modes. Also compares
numbers across two different C libraries, which makes the timing data
harder to interpret. Rejected.

## How to re-open this decision

If the project later needs to benchmark algorithms OpenSSL does not expose
(SLH-DSA, FrodoKEM, Classic McEliece, etc.), revisit by:

Confirming a cp314 manylinux wheel exists for the current liboqs-python
release, or

Adding a second benchmark backend (oqs) that is opt-in only — its
module import wrapped in try/except ImportError, with the benchmark
CLI clearly reporting "note": "liboqs backend not installed" when
absent.

The current packages/crypto_bench code is structured so that adding an
alternative backend is a contained change to benchmark.py.

## References

- `specs/000-master-spec/spec.md` §5.7
- `specs/004-benchmark-engine/spec.md` §3, §9
- `packages/crypto_bench/src/cipherscope_bench/benchmark.py`
- `specs/004-benchmark-engine/acceptance.md`
