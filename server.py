import os
from fastmcp import FastMCP
from fastmcp.server.auth import AuthProvider
from fastmcp.server.dependencies import get_access_token
from langfuse import get_client, propagate_attributes
import billing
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
        token = get_access_token()
        user_id = token.claims.get("sub") if token else None
        langfuse = get_client()
        with langfuse.start_as_current_observation(name="ask_data", input={"question": question}) as root, \
                propagate_attributes(trace_name="ask_data", user_id=user_id):
            try:
                tenant = current_tenant()                 # NotAMember is now inside the trace
                with propagate_attributes(tags=[tenant]):
                    result = await billing.answer_and_charge(tenant, question)
            except Exception as error:
                root.update(level="ERROR", status_message=f"{type(error).__name__}: {error}")
                raise                                     # the caller still gets the error
            root.update(output={"route": result["route"], "answer": result["answer"], "calls": result["calls"]})
            return result
        
    return mcp

if __name__ == "__main__":
    from fastmcp.server.auth.providers.workos import AuthKitProvider
    auth = AuthKitProvider(authkit_domain=os.environ["AUTHKIT_DOMAIN"], base_url=os.environ["BASE_URL"])
    build(auth).run(transport="http", port=8001)