"""Given: register the Slack bot once as an OAuth client of AuthKit (dynamic client registration)."""
import os
import httpx

reply = httpx.post(f"{os.environ['AUTHKIT_DOMAIN'].rstrip('/')}/oauth2/register", json={
    "client_name": "Pulse for Slack",
    "redirect_uris": ["http://localhost:3000/oauth/callback"],
    "grant_types": ["authorization_code", "refresh_token"],
    "response_types": ["code"],
    "token_endpoint_auth_method": "none",  # a public client: it proves itself with PKCE, not a secret
})
print(reply.status_code, reply.text if reply.status_code >= 400 else "")
if reply.is_success:
    print("SLACK_OAUTH_CLIENT_ID=" + reply.json()["client_id"])