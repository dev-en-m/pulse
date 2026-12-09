import os
from fastmcp import FastMCP
from fastmcp.server.auth import AuthProvider
from fastmcp.server.dependencies import get_access_token
from pipeline import answer
from tenancy import current_tenant

def build(auth: AuthProvider) -> FastMCP:
    """Make the Pulse server with any sign-in check. Tests pass a local one."""
    mcp = FastMCP("Pulse", auth=auth)

    @mcp.tool
    def whoami() -> dict:
        """Show who you are signed in as, from your verified token."""
        token = get_access_token()
        claims = token.claims if token else {}
        return {key: claims.get(key) for key in ("sub", "org_id", "iss", "aud", "exp")}

    @mcp.tool
    async def ask_data(question: str) -> dict:
        """Answer a question about your company's work data.
        question: a question in plain English."""
        return await answer(current_tenant(), question)

    return mcp

if __name__ == "__main__":
    from fastmcp.server.auth.providers.workos import AuthKitProvider
    auth = AuthKitProvider(authkit_domain=os.environ["AUTHKIT_DOMAIN"], base_url=os.environ["BASE_URL"])
    build(auth).run(transport="http", port=8001)