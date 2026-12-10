"""Given: send one trace to Langfuse, to check the keys."""
from langfuse import get_client

langfuse = get_client()
print("Keys OK:", langfuse.auth_check())
with langfuse.start_as_current_observation(name="hello pulse", input="ping") as span:
    span.update(output="pong")
langfuse.flush()  # a short script must send its traces before it exits
print("Sent. Open Langfuse → Tracing.") 