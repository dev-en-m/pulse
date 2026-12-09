import asyncio, os
from fastmcp import Client
from fastmcp.client.auth import OAuth

URL = os.environ["BASE_URL"] + "/mcp"

async def main():
    auth = OAuth(
        client_name="Pulse test client",
        # AuthKit gives DCR clients a client secret by default. A script cannot keep
        # a secret, so we register as a public client that uses PKCE only.
        additional_client_metadata={"token_endpoint_auth_method": "none"},
    )
    async with Client(URL, auth=auth) as client:
        print((await client.call_tool("whoami", {})).data)
        result = await client.call_tool("ask_data", {"question": "Who worked the most hours last week?"})
        print(result.data["answer"])

asyncio.run(main())