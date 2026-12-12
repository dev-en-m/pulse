"""Pulse for Slack: one FastAPI server holds the Slack connection and the sign-in callback."""
import html, os
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler
import oauth
from slack_app import app as slack

@asynccontextmanager
async def lifespan(_: FastAPI):
    handler = AsyncSocketModeHandler(slack, os.environ["SLACK_APP_TOKEN"])
    await handler.connect_async()  # Slack events arrive in this same process
    yield
    await handler.close_async()

api = FastAPI(lifespan=lifespan)

def page(title: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(f"<h1>{html.escape(title)}</h1><p>You can close this tab and go back to Slack.</p>", status)

@api.get("/oauth/callback")
async def callback(state: str = "", code: str = "", error: str = "") -> HTMLResponse:
    if error or not code:
        return page("Sign-in was cancelled.", 400)
    try:
        slack_user_id = await oauth.finish(state, code)
    except oauth.NotConnected as problem:
        return page(str(problem), 400)
    except httpx.HTTPError:
        return page("Sign-in failed. Ask Pulse again for a new link.", 400)
    await slack.client.chat_postMessage(channel=slack_user_id, text="✅ Pulse is connected. Ask your question again.")
    return page("Pulse is connected.")