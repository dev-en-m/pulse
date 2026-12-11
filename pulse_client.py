"""One way for any front door to ask Pulse: call the ask_data tool on the MCP server."""
import os
from fastmcp import Client

PULSE_MCP_URL = os.getenv("PULSE_MCP_URL", "http://localhost:8002/mcp")

class PulseError(Exception):
    """Pulse refused or failed. The message is safe to show to the user."""

async def ask_pulse(question: str, token: str) -> dict:
    try:
        async with Client(PULSE_MCP_URL, auth=token) as client:
            result = await client.call_tool("ask_data", {"question": question})
    except Exception as error:  # a refused token, a tool error, or the server is down
        raise PulseError(str(error) or type(error).__name__) from error
    return result.data