"""Find the caller's company on the server, from their verified user id."""
from fastmcp.server.dependencies import get_access_token

# WorkOS user id (the token's "sub") → company. In production this is a database table.
MEMBERS = {
    "user_01M9CC69631V79FPFM25SRXCEK": "acme",
}

class NotAMember(PermissionError):
    pass

def current_tenant() -> str:
    token = get_access_token()  # already checked by FastMCP: signature, issuer, audience, expiry
    user_id = token.claims.get("sub") if token else None
    tenant = MEMBERS.get(user_id) if user_id else None
    if tenant is None:
        raise NotAMember("You are signed in, but you are not a member of a company in Pulse")
    return tenant