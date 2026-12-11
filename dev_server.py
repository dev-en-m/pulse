"""Pulse for local front-door work: the same server, but it checks tokens signed with our own test key."""
from pathlib import Path
from fastmcp.server.auth.providers.jwt import JWTVerifier
from issue_token import AUDIENCE, ISSUER
from server import build

if __name__ == "__main__":
    auth = JWTVerifier(public_key=Path("public.pem").read_text(), issuer=ISSUER, audience=AUDIENCE)
    build(auth).run(transport="http", port=8002)