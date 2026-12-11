# Manifest and signing

The CLI signs RFC 8785 canonical JSON with Ed25519 and emits an adjacent detached signature containing the algorithm, raw public key and signature in base64. Verify with `robotledger verify-manifest`. The manifest must carry dataset revision, selection and evidence references to be reproducible. A valid signature demonstrates integrity under the corresponding key; it does not establish ownership, rights or legal certification.
