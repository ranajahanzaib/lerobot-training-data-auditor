from robotledger.signing import generate_key, sign, verify


def test_signature_roundtrip_and_tamper_detection(tmp_path):
    key = tmp_path / "key.pem"
    generate_key(key)
    manifest = {"revision": "abc", "episodes": [1, 2]}
    sig = sign(manifest, key)
    assert verify(manifest, sig)
    assert not verify({"revision": "abc", "episodes": [1, 3]}, sig)
