# cipherscope-bench

Benchmark engine for CipherScope. Uses `cryptography` (OpenSSL backend) to compare
classical and post-quantum algorithms.

Supported:

- KEM: X25519 (classical baseline), ML-KEM-768, ML-KEM-1024
- Signatures: RSA-2048, ECDSA P-256, ML-DSA-44, ML-DSA-65, ML-DSA-87

## Usage

```bash
cipherscope-bench --iterations 20 --pretty
cipherscope-bench --iterations 20 --json-out bench.json
```

## Notes

liboqs is not required.

ML-KEM and ML-DSA require a cryptography version and OpenSSL backend that
exposes the mlkem and mldsa modules.

Private-key sizes for ML-KEM and ML-DSA are seed-form raw bytes, not the
expanded secret key.
