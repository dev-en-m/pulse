"""One place to call the LLM. Uses your Claude Code login, not an API key."""
import os
from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, query
from langfuse import get_client

MODEL = os.getenv("PULSE_MODEL", "sonnet")
langfuse = get_client()

async def ask_llm(system: str, user: str, name: str = "llm") -> str:
    options = ClaudeAgentOptions(
        system_prompt=system,
        model=MODEL,
        tools=[],              # a plain text answer: no file or shell tools
        max_turns=1,           # one answer, no agent loop
        setting_sources=[],    # do not load your CLAUDE.md or settings
    )
    with langfuse.start_as_current_observation(
            name=name, as_type="generation", model=MODEL,
            input={"system": system, "user": user}) as generation:
        parts, result = [], None
        async for message in query(prompt=user, options=options):
            if isinstance(message, AssistantMessage):
                parts.extend(block.text for block in message.content if isinstance(block, TextBlock))
            elif isinstance(message, ResultMessage):
                result = message          # the summary: tokens, time and cost of this call
        text = "".join(parts)
        usage = (result.usage or {}) if result else {}
        generation.update(
            output=text,
            usage_details={"input": usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
                                    + usage.get("cache_creation_input_tokens", 0),
                           "output": usage.get("output_tokens", 0)},
            cost_details={"total": result.total_cost_usd or 0.0} if result else None,
        )
    return text