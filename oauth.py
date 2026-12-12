"""Slack users sign in to Pulse with AuthKit (OAuth 2.1 + PKCE). Their tokens live in the vault."""
import asyncio, base64, hashlib, os, secrets, time
from urllib.parse import urlencode
import httpx
import token_vault

AUTHKIT = os.environ["AUTHKIT_DOMAIN"].rstrip("/")
CLIENT_ID = os.environ["SLACK_OAUTH_CLIENT_ID"]
REDIRECT_URI = os.getenv("SLACK_OAUTH_REDIRECT", "http://localhost:3000/oauth/callback")
RESOURCE = os.environ["BASE_URL"].rstrip("/") + "/mcp"  # Pulse only accepts tokens made for this audience
PENDING: dict[str, dict] = {}  # state -> who asked, PKCE verifier, expiry. In memory: one process only.
LOCKS: dict[str, asyncio.Lock] = {}

class NotConnected(Exception):
    """This Slack user has no usable Pulse sign-in. The message is safe to show."""

def start_link(slack_user_id: str) -> str:
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    PENDING[state] = {"slack_user_id": slack_user_id, "verifier": verifier, "expires": time.time() + 600}
    return f"{AUTHKIT}/oauth2/authorize?" + urlencode({
        "response_type": "code", "client_id": CLIENT_ID, "redirect_uri": REDIRECT_URI,
        "scope": "openid profile email offline_access", "state": state, "resource": RESOURCE,
        "code_challenge": challenge, "code_challenge_method": "S256"})

async def _token_request(data: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as http:
        reply = await http.post(f"{AUTHKIT}/oauth2/token", data={"client_id": CLIENT_ID, "resource": RESOURCE, **data})
    reply.raise_for_status()
    tokens = reply.json()
    return {"access_token": tokens["access_token"], "refresh_token": tokens.get("refresh_token"),
            "expires_at": time.time() + tokens.get("expires_in", 300)}



async def finish(state: str, code: str) -> str:
    pending = PENDING.pop(state, None)  # a state works once
    if not pending or pending["expires"] < time.time():
        raise NotConnected("This sign-in link is old or was already used. Ask Pulse again for a new one.")
    tokens = await _token_request({"grant_type": "authorization_code", "code": code,
                                   "redirect_uri": REDIRECT_URI, "code_verifier": pending["verifier"]})
    await asyncio.to_thread(token_vault.save, pending["slack_user_id"], tokens)
    return pending["slack_user_id"]

async def user_token(slack_user_id: str) -> str:
    """A fresh access token for this Slack user. Refreshes it when it is about to expire."""
    async with LOCKS.setdefault(slack_user_id, asyncio.Lock()):  # one refresh at a time for each user
        tokens = await asyncio.to_thread(token_vault.load, slack_user_id)
        if tokens is None:
            raise NotConnected("You have not connected Pulse yet.")
        if tokens["expires_at"] - time.time() < 60:
            try:
                new = await _token_request({"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"]})
            except httpx.HTTPStatusError as error:
                raise NotConnected("Your Pulse sign-in has expired.") from error
            tokens = {**new, "refresh_token": new["refresh_token"] or tokens["refresh_token"]}
            await asyncio.to_thread(token_vault.save, slack_user_id, tokens)  # the old refresh token is now dead
        return tokens["access_token"]