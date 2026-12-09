"""Given: make a key pair. The private key signs tokens. The public key checks them."""
from pathlib import Path
from fastmcp.server.auth.providers.jwt import RSAKeyPair

keys = RSAKeyPair.generate()
Path("private.pem").write_text(keys.private_key.get_secret_value())
Path("public.pem").write_text(keys.public_key)
print("Wrote private.pem (keep secret) and public.pem (safe to share)")