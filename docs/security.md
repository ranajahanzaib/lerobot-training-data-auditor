# Security and privacy

Hub discovery reads repository metadata and file-tree metadata. It does not run repository scripts, load pickle files, or download training payloads. `HF_TOKEN` is optional and should only be used for metadata access authorized by the account holder. RobotLedger does not accept dataset agreements or bypass access controls.

Signing keys are generated locally with owner-only file permissions. Keep private keys outside the repository and do not include them in reports or issues. The checked-in top-50 signature includes its public key and verifies report integrity; it does not identify a trusted publisher.

The API currently has no authentication, rate limiting, or database authorization. Docker Compose binds its database and API ports to localhost and requires an explicitly configured database password. The API is intended for local development and should not be exposed as a public service in its current form.
