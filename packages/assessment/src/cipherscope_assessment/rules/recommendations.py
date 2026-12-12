"""NIST recommendation mapping — spec §9.

Given (classification, family, algorithm, operation), return a list of
Recommendation objects. Enforces the KEM/signature boundary at generation
time, in addition to the structural check on Recommendation itself.
"""

from __future__ import annotations

from cipherscope_assessment.models import (
    Classification,
    Priority,
    Recommendation,
    RecommendedAlgorithm,
    ReferenceId,
)
from cipherscope_assessment.rules.registry import normalize_algorithm
from cipherscope_scanner.models import AlgorithmFamily, Operation

# Operations that a signature scheme must serve.
_SIG_OPS: frozenset[Operation] = frozenset(
    {
        Operation.digital_signature,
        Operation.verification,
        Operation.token_signing,
    }
)

# Operations that a KEM must serve.
_KEX_OPS: frozenset[Operation] = frozenset(
    {
        Operation.key_establishment,
        Operation.key_generation,
    }
)

# Operations whose crypto is encryption-at-rest or in transit — the KEM
# recommendation is "use ML-KEM as a hybrid key-establishment" when we
# cannot distinguish signature from KEM, we do NOT guess.
_ENCRYPTION_OPS: frozenset[Operation] = frozenset(
    {
        Operation.encryption,
        Operation.decryption,
    }
)


def _rec(
    *,
    title: str,
    description: str,
    algorithm: RecommendedAlgorithm | None,
    operation: Operation,
    priority: Priority,
    references: list[str] | None = None,
    engineering_considerations: list[str] | None = None,
) -> Recommendation:
    return Recommendation(
        title=title,
        description=description,
        recommended_algorithm=algorithm,
        recommended_operation=operation,
        priority=priority.value,
        references=references or [],
        engineering_considerations=engineering_considerations or [],
    )


def _sig_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Migrate to ML-DSA (primary) or SLH-DSA (hash-based alternative)",
        description=(
            "Signatures produced with RSA, ECC, or EdDSA are vulnerable to "
            "Shor's algorithm. NIST-standardized replacements are ML-DSA "
            "(FIPS 204) and SLH-DSA (FIPS 205). Both are digital-signature "
            "schemes; neither is a key-encapsulation mechanism."
        ),
        algorithm=RecommendedAlgorithm.ML_DSA,
        operation=Operation.digital_signature,
        priority=priority,
        references=[
            ReferenceId.FIPS_204.value,
            ReferenceId.FIPS_205.value,
            ReferenceId.NIST_IR_8547.value,
        ],
        engineering_considerations=[
            "Signature sizes are larger than RSA; update protocol and storage limits.",
            "Hybrid classical + PQ deployment is common during migration.",
            "Both signer and verifier must support the new algorithm.",
        ],
    )


def _kex_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Migrate key establishment to ML-KEM (typically as a hybrid)",
        description=(
            "Key establishment using RSA, ECDH, or X25519 is vulnerable to "
            "Shor's algorithm. NIST-standardized ML-KEM (FIPS 203) is a "
            "key-encapsulation mechanism. Production deployment is usually "
            "as a hybrid with a classical KEX during transition."
        ),
        algorithm=RecommendedAlgorithm.ML_KEM,
        operation=Operation.key_establishment,
        priority=priority,
        references=[ReferenceId.FIPS_203.value, ReferenceId.NIST_IR_8547.value],
        engineering_considerations=[
            "ML-KEM is a KEM, not a signature scheme — do not substitute for RSA/ECDSA signing.",
            "Hybrid deployment (e.g. X25519 + ML-KEM) preserves classical "
            "security during transition.",
            "Ciphertext and key sizes are larger; update protocol limits and wire formats.",
            "Both peers must agree on the hybrid group or the PQ-only group.",
        ],
    )


def _aes_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Prefer AES-256 and verify key size",
        description=(
            "AES is not broken by Shor's algorithm. Grover's algorithm reduces "
            "the effective security of an n-bit key to roughly n/2 bits of "
            "classical-equivalent work. AES-256 retains a comfortable margin; "
            "AES-128 does not for long-lived high-value keys."
        ),
        algorithm=RecommendedAlgorithm.AES_256,
        operation=Operation.encryption,
        priority=priority,
        references=[ReferenceId.GROVERS_1996.value],
        engineering_considerations=[
            "The scanner reports AES without key size; verify the actual key "
            "length in code or config.",
            "Switching key size affects stored ciphertexts; plan migration of encrypted data.",
        ],
    )


def _chacha_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="ChaCha20 remains acceptable at 256-bit key",
        description=(
            "ChaCha20 uses a 256-bit key and retains a comfortable margin "
            "under Grover's algorithm. No migration is required for quantum "
            "security reasons."
        ),
        algorithm=RecommendedAlgorithm.CHACHA20,
        operation=Operation.encryption,
        priority=priority,
        references=[ReferenceId.GROVERS_1996.value],
        engineering_considerations=[
            "Nonce reuse is catastrophic for ChaCha20; verify nonce uniqueness.",
        ],
    )


def _hash_fix_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Move to SHA-384 or SHA-512",
        description=(
            "SHA-2 is not broken by Shor's. Grover's algorithm reduces the "
            "preimage resistance of SHA-256 to roughly 128 bits. For "
            "long-lived integrity or signature-hash usage, SHA-384 or SHA-512 "
            "provide a stronger post-quantum margin."
        ),
        algorithm=RecommendedAlgorithm.SHA_384,
        operation=Operation.hashing,
        priority=priority,
        references=[ReferenceId.GROVERS_1996.value],
        engineering_considerations=[
            "The scanner reports SHA-2 as a coarse family; identify the exact "
            "function before changing.",
            "Changing the hash changes digests — plan storage and signature compatibility.",
        ],
    )


def _classically_broken_hash_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Replace MD5/SHA-1 with SHA-256 or stronger immediately",
        description=(
            "MD5 and SHA-1 have practical collision attacks today. Replace "
            "with SHA-256 or SHA-384 as a classical fix before considering "
            "quantum-migration concerns."
        ),
        algorithm=RecommendedAlgorithm.SHA_384,
        operation=Operation.hashing,
        priority=priority,
        references=[],
        engineering_considerations=[
            "This is a classical correctness and integrity issue, not only a "
            "future quantum concern.",
            "Some legacy protocols pin specific digest lengths; check "
            "compatibility before changing.",
        ],
    )


def _hmac_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Move HMAC to HMAC-SHA-384 or HMAC-SHA-512",
        description=(
            "HMAC inherits the underlying hash function's quantum posture. "
            "HMAC is a shared-secret mechanism; it is not a substitute for a "
            "public-key signature. NIST PQ standards ML-DSA and SLH-DSA do "
            "not apply to HMAC."
        ),
        algorithm=RecommendedAlgorithm.HMAC_SHA_384,
        operation=Operation.keyed_hash,
        priority=priority,
        references=[ReferenceId.GROVERS_1996.value],
        engineering_considerations=[
            "Do not recommend ML-DSA or SLH-DSA for HMAC findings — HMAC is not a signature.",
            "Verify HMAC key length; rotate keys if the underlying hash changes.",
        ],
    )


def _tls_weak_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Move to TLS 1.3",
        description=(
            "TLS 1.0/1.1 and SSLv2/3 are classically broken and deprecated. "
            "Move to TLS 1.3, which removes legacy cipher suites and mandates "
            "forward-secret key exchange."
        ),
        algorithm=RecommendedAlgorithm.TLS_1_3,
        operation=Operation.tls_config,
        priority=priority,
        references=[ReferenceId.RFC_8446.value],
        engineering_considerations=[
            "Some older clients may not support TLS 1.3; confirm client compatibility first.",
            "Update both server and any load balancers or reverse proxies in front of it.",
        ],
    )


def _tls_pq_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Plan for hybrid PQ key exchange in TLS",
        description=(
            "The TLS cipher suite uses RSA or ECDHE key exchange, which is "
            "vulnerable to Shor's algorithm. Prepare for TLS 1.3 with hybrid "
            "X25519 + ML-KEM groups as standardized deployments become "
            "available. AES-256-GCM is preferred over AES-128-GCM for the "
            "symmetric layer."
        ),
        algorithm=RecommendedAlgorithm.ML_KEM,
        operation=Operation.key_establishment,
        priority=priority,
        references=[ReferenceId.FIPS_203.value, ReferenceId.NIST_IR_8547.value],
        engineering_considerations=[
            "Requires client and server to negotiate a PQ or hybrid group.",
            "Several IETF drafts standardize ML-KEM hybrid groups; track finalization.",
        ],
    )


def _ssh_pq_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Track SSH hybrid PQ KEX support",
        description=(
            "SSH host-key or KEX algorithms based on RSA, ECDSA, Ed25519, or "
            "X25519 are vulnerable to Shor's algorithm. Hybrid PQ KEX for SSH "
            "is under active standardization; deployments should plan for it "
            "rather than migrating immediately."
        ),
        algorithm=None,
        operation=Operation.ssh_config,
        priority=priority,
        references=[ReferenceId.NIST_IR_8547.value],
        engineering_considerations=[
            "Not all SSH implementations support PQ KEX yet; track upstream roadmaps.",
            "Host key algorithms and KEX algorithms are separate; both will need PQ support.",
        ],
    )


def _investigate_rec(priority: Priority) -> Recommendation:
    return _rec(
        title="Investigate further — algorithm or operation unclear",
        description=(
            "The scanner reported a cryptographic mechanism but the assessment "
            "could not resolve the algorithm or the operation with enough "
            "confidence to recommend a specific replacement. Review the "
            "finding evidence and confirm the actual API usage."
        ),
        algorithm=None,
        operation=Operation.other,
        priority=priority,
        engineering_considerations=[
            "No automated migration can be recommended until the mechanism is confirmed.",
        ],
    )


def recommendations_for(
    *,
    classification: Classification,
    family: AlgorithmFamily,
    algorithm: str,
    operation: Operation,
    priority: Priority,
) -> list[Recommendation]:
    """Return zero or more migration recommendations for a classified finding.

    Boundary enforcement:
      - Signature operations only ever produce ML-DSA / SLH-DSA.
      - Key-establishment operations only ever produce ML-KEM.
      - Symmetric / hash / MAC operations never produce PQ asymmetric
        algorithms.
    """
    algo = normalize_algorithm(algorithm)

    # --- Classically broken ---
    if classification == Classification.classically_broken:
        if family == AlgorithmFamily.hash:
            return [_classically_broken_hash_rec(priority)]
        if family == AlgorithmFamily.transport:
            return [_tls_weak_rec(priority)]
        # Defense in depth: any other classically_broken mechanism gets the
        # investigate-further recommendation rather than a guess.
        return [_investigate_rec(priority)]

    # --- Quantum vulnerable ---
    if classification == Classification.quantum_vulnerable:
        if family == AlgorithmFamily.transport:
            return [_ssh_pq_rec(priority)]
        if operation in _SIG_OPS:
            return [_sig_rec(priority)]
        if operation in _KEX_OPS or operation in _ENCRYPTION_OPS:
            return [_kex_rec(priority)]
        # Vulnerable mechanism without a resolved operation → investigate.
        return [_investigate_rec(priority)]

    # --- Quantum weakened ---
    if classification == Classification.quantum_weakened:
        if family == AlgorithmFamily.symmetric:
            if algo == "CHACHA20":
                return [_chacha_rec(priority)]
            return [_aes_rec(priority)]
        if family == AlgorithmFamily.hash:
            return [_hash_fix_rec(priority)]
        if family == AlgorithmFamily.mac:
            return [_hmac_rec(priority)]
        if family == AlgorithmFamily.token:
            return [_hmac_rec(priority)]
        return [_investigate_rec(priority)]

    # --- Quantum resistant ---
    if classification == Classification.quantum_resistant:
        return [
            _rec(
                title="Already quantum-resistant",
                description=(
                    "This mechanism is already based on a NIST-standardized "
                    "post-quantum primitive. No migration is required."
                ),
                algorithm=None,
                operation=operation,
                priority=priority,
                engineering_considerations=[
                    "Verify that the deployment matches the standardized parameters.",
                ],
            )
        ]

    # --- Unknown ---
    return [_investigate_rec(priority)]
