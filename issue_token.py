"""A tiny sign-in service for testing: it signs a token for one person."""
import sys
from pathlib import Path
from pydantic import SecretStr
from fastmcp.server.auth.providers.jwt import RSAKeyPair

ISSUER = "https://auth.pulse.local"
AUDIENCE = "pulse-mcp"

def issue(person: str, tenant: str, minutes: int = 60) -> str:
    keys = RSAKeyPair(private_key=SecretStr(Path("private.pem").read_text()),
                      public_key=Path("public.pem").read_text())
    return keys.create_token(subject=person, issuer=ISSUER, audience=AUDIENCE,
                             expires_in_seconds=minutes * 60,
                             additional_claims={"tenant": tenant})

if __name__ == "__main__":
    print(issue(sys.argv[1], sys.argv[2]))