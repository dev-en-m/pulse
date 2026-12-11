"""The web chat. It forwards the user's token to the Pulse MCP server."""
import os
from pathlib import Path
from fastapi import FastAPI, Header
from fastapi.responses import HTMLResponse
from fastmcp import Client
from fastapi import FastAPI, Header, HTTPException
from mcp.shared.exceptions import MCPError
from pydantic import BaseModel

MCP_URL = os.getenv("PULSE_MCP_URL", "http://localhost:8001/mcp")
app = FastAPI()

class Question(BaseModel):
    question: str

@app.get("/", response_class=HTMLResponse)
def page() -> str:
    return Path("index.html").read_text()

@app.post("/ask")
async def ask(body: Question, authorization: str = Header(default="")) -> dict:
    token = authorization.removeprefix("Bearer ").strip() or None
    try:
        async with Client(MCP_URL, auth=token) as client:  # the same server that Claude calls
            result = await client.call_tool("ask_data", body.model_dump(), raise_on_error=False)
    except MCPError:  # the server refused the connection, for example HTTP 401
        raise HTTPException(status_code=401, detail="Sign in again: your token was refused")
    if result.is_error:
        return {"answer": getattr(result.content[0], "text", ""), "chart": None}
    return result.data