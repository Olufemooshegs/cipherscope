"""Priority matrix — spec §8.

Priority is a policy lookup, not a score. No weights, no arithmetic.
"""

from __future__ import annotations

from cipherscope_assessment.models import Classification, Priority
from cipherscope_scanner.models import Confidence, Operation

# Operations that name a concrete cryptographic action. When the operation is
# ``other`` or unknown, we cannot establish what the algorithm is used for,
# so priority is downgraded from high to medium even at high finding
# confidence. The assessor adds ``runtime_operation_not_established`` as a
# limitation in that case.
_CONCRETE_OPERATIONS: frozenset[Operation] = frozenset(
    {
        Operation.digital_signature,
        Operation.verification,
        Operation.key_establishment,
        Operation.key_generation,
        Operation.encryption,
        Operation.decryption,
        Operation.token_signing,
        Operation.tls_config,
        Operation.ssh_config,
        Operation.hashing,
        Operation.keyed_hash,
    }
)


def priority_for(
    *,
    classification: Classification,
    operation: Operation,
    finding_confidence: Confidence,
) -> Priority:
    if classification == Classification.classically_broken:
        # Classically broken TLS/SSH config is immediately exploitable.
        if operation in {Operation.tls_config, Operation.ssh_config}:
            return Priority.critical
        return Priority.high

    if classification == Classification.quantum_vulnerable:
        if finding_confidence == Confidence.high:
            if operation in _CONCRETE_OPERATIONS:
                return Priority.high
            return Priority.medium
        if finding_confidence == Confidence.medium:
            return Priority.medium
        return Priority.low

    if classification == Classification.quantum_weakened:
        if finding_confidence != Confidence.high:
            return Priority.informational
        if operation == Operation.encryption:
            # Scanner doesn't distinguish AES-128 from AES-256; medium is
            # conservative. The coarse-granularity limitation is added by
            # the registry.
            return Priority.medium
        if operation in {Operation.hashing, Operation.keyed_hash}:
            return Priority.low
        return Priority.informational

    # quantum_resistant and unknown
    return Priority.informational
