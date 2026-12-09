import os
from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, TextBlock, query

MODEL = os.getenv("PULSE_MODEL", "sonnet")

async def ask_llm(system: str, user: str) -> str:
    options = ClaudeAgentOptions(
        system_prompt=system,
        model=MODEL,
        tools=[],              # a plain text answer: no file or shell tools
        max_turns=1,           # one answer, no agent loop
        setting_sources=[],    # do not load your CLAUDE.md or settings
    )
    parts = []
    async for message in query(prompt=user, options=options):
        # print("LLM:", message)
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    parts.append(block.text)
    return "".join(parts)