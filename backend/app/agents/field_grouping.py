"""該当した卒論を、分野に分けさせる。返ってきた分け方は、呼ぶ側が確かめてから使う。"""

from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.usage import UsageLimits

from app.agents.model_factory import QUICK
from app.agents.prompts import GROUPING_INSTRUCTIONS
from app.schemas.answer import Grouping
from app.schemas.thesis import PublicThesis

_agent = Agent(output_type=Grouping, instructions=GROUPING_INSTRUCTIONS, model_settings=QUICK)


async def group_into_fields(
    model: Model, question: str, theses: list[PublicThesis]
) -> tuple[Grouping, int]:
    lines = [f"- {thesis.id}: {thesis.title}（{thesis.summary or ''}）" for thesis in theses]
    prompt = f"質問: {question}\n\n卒論:\n" + "\n".join(lines)
    result = await _agent.run(prompt, model=model, usage_limits=UsageLimits(request_limit=3))
    usage = result.usage
    return result.output, usage.input_tokens + usage.output_tokens
