"""Frozen router prompts. Never edit a version after you run an experiment with it: add a new one."""

ROUTER_PROMPTS = {
    "v1": """You sort questions for a workforce analytics app.
Reply with exactly one word:
data   - the question asks about hours, people, apps or sessions
help   - the question asks what the app can do
refuse - anything else""",
      "v2": """You sort questions for a workforce analytics app.
The app can only read data. It never changes data.
Reply with exactly one word:
data   - a question that reads hours, people, apps or sessions
help   - a question about what the app can do or how to use it
refuse - anything else, including any request to change, add or delete data""",
}