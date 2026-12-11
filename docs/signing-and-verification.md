# Signing and verification

RobotLedger canonicalizes manifests using RFC 8785 JSON Canonicalization Scheme and signs the canonical bytes with Ed25519. The detached signature bundle contains a raw public key and signature encoded in base64. Verify with `robotledger verify-manifest`. The top-50 signature is generated locally; its embedded public key proves byte integrity but does not establish an independently trusted signer. RobotLedger does not currently provide a trusted-key store or key-rotation workflow, so signatures do not establish organizational identity.
