import asyncio, base64, json
from fastmcp import Client
from fastmcp.server.auth.providers.jwt import RSAKeyPair
from issue_token import AUDIENCE, ISSUER, issue

URL = "http://localhost:8001/mcp"

def changed(token: str) -> str:
    """Change the tenant in the payload, but keep the old signature."""
    header, payload, signature = token.split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims["tenant"] = "globex"
    new = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return f"{header}.{new}.{signature}"

stranger = RSAKeyPair.generate()  # someone else's key pair
TOKENS = {
    "dina @ acme":    issue("dina", "acme"),
    "farid @ globex": issue("farid", "globex"),
    "expired":        issue("dina", "acme", minutes=-5),
    "changed tenant": changed(issue("dina", "acme")),
    "wrong key":      stranger.create_token(subject="dina", issuer=ISSUER, audience=AUDIENCE,
                                            additional_claims={"tenant": "globex"}),
    "no token":       None,
}

async def ask(token):
    try:
        async with Client(URL, auth=token) as client:
            result = await client.call_tool("ask_data", {"question": "Who worked the most hours last week?"})
            return result.data["rows"][:1]
    except Exception as error:
        return f"REFUSED: {str(error)[:60]}"

async def main():
    for name, token in TOKENS.items():
        print(f"{name:16} → {await ask(token)}")

asyncio.run(main())