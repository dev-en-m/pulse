"""Pulse in Slack: each direct message goes to the same ask_data tool as the web page and Claude."""
import asyncio, os
from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler
from slack_bolt.async_app import AsyncApp
from pulse_client import PulseError, ask_pulse

app = AsyncApp(token=os.environ["SLACK_BOT_TOKEN"])
DEV_TOKEN = os.environ["PULSE_DEV_TOKEN"]  # FAKE: one token for every Slack user. Replaced by per-user sign-in next.

def format_reply(result: dict) -> str:
    """The answer first. A small table only when there is more than one row."""
    text, rows = result["answer"], result.get("rows") or []
    if len(rows) > 1:
        lines = [" | ".join(result["columns"])] + [" | ".join(str(v) for v in row) for row in rows[:10]]
        more = f"\n…and {len(rows) - 10} more rows" if len(rows) > 10 else ""
        text += "\n```" + "\n".join(lines) + "```" + more
    return text

@app.event("app_home_opened")
async def show_prompts(event, client):
    if event.get("tab") == "messages":
        await client.assistant_threads_setSuggestedPrompts(
            channel_id=event["channel"], title="Ask about your team",
            prompts=[{"title": "Top worker", "message": "Who worked the most hours last week?"},
                     {"title": "Apps", "message": "Hours per app last week"}])

@app.event("message")
async def answer(event, say, client):
    if event.get("subtype") or event.get("bot_id") or event.get("channel_type") != "im":
        return
    thread = event.get("thread_ts") or event["ts"]
    placeholder = await say(text="Looking that up…", thread_ts=thread)  # Pulse takes ~9 s: show life at once
    try:
        text = format_reply(await ask_pulse(event.get("text", ""), DEV_TOKEN))
    except PulseError as error:
        text = f":warning: Pulse could not answer: {error}"
    await client.chat_update(channel=event["channel"], ts=placeholder["ts"], text=text)

async def main() -> None:
    await AsyncSocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start_async()

if __name__ == "__main__":
    asyncio.run(main())