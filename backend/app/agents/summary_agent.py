"""アブストラクトから、カードに出す要点（1〜2 文）を書かせる。"""

from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.usage import UsageLimits

from app.agents.prompts import SUMMARY_INSTRUCTIONS

MAX_SUMMARY_CHARS = 300
_agent = Agent(output_type=str, instructions=SUMMARY_INSTRUCTIONS)


async def write_summary(model: Model, abstract: str) -> tuple[str, int]:
    result = await _agent.run(abstract, model=model, usage_limits=UsageLimits(request_limit=2))
    usage = result.usage
    text = " ".join(result.output.split())[:MAX_SUMMARY_CHARS]
    return text, usage.input_tokens + usage.output_tokens
