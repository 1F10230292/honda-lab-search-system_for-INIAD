"""卒論を探す AI エージェント。進行は Pydantic AI に任せ、検索の中身は呼ぶ側が渡す。"""

from dataclasses import dataclass, field

from pydantic import TypeAdapter
from pydantic_ai import Agent, RunContext
from pydantic_ai.models import Model
from pydantic_ai.usage import UsageLimits

from app.agents.model_factory import QUICK
from app.agents.prompts import HISTORY_TEMPLATE, QUESTION_TEMPLATE, SEARCH_INSTRUCTIONS
from app.config import AGENT_MAX_TOOL_CALLS
from app.schemas.answer import AgentAnswer
from app.schemas.thesis import PublicThesis
from app.services.answer_engine import AgentResult, SearchFunction

NOTHING_FOUND = "（見つかりませんでした）"
NO_MORE_SEARCHES = "これ以上は検索できません。ここまでの結果で答えてください。"


@dataclass
class SearchDeps:
    search: SearchFunction
    calls: int = 0
    seen: dict[str, PublicThesis] = field(default_factory=dict)


_agent = Agent(
    output_type=AgentAnswer,
    deps_type=SearchDeps,
    instructions=SEARCH_INSTRUCTIONS,
    model_settings=QUICK,
)


@_agent.tool
async def search_theses(ctx: RunContext[SearchDeps], query: str) -> list[PublicThesis] | str:
    """研究室の卒論を、キーワードと意味の両方で探す。関係の強い順に返す。"""
    # 上限を超えたら例外にせず、言葉で伝える（そこまでの結果で答えを出させるため）
    if ctx.deps.calls >= AGENT_MAX_TOOL_CALLS:
        return NO_MORE_SEARCHES
    ctx.deps.calls += 1
    found = await ctx.deps.search(query)
    ctx.deps.seen.update({thesis.id: thesis for thesis in found})
    return found


async def run_search_agent(
    model: Model, question: str, history: str, search: SearchFunction
) -> AgentResult:
    # 1 回目の検索は、AI に頼まずに先に済ませる（AI の呼び出しを 1 往復減らして、速くする）
    first = await search(question)
    deps = SearchDeps(search=search, calls=1, seen={thesis.id: thesis for thesis in first})
    found = TypeAdapter(list[PublicThesis]).dump_json(first).decode() if first else NOTHING_FOUND
    template = HISTORY_TEMPLATE if history else QUESTION_TEMPLATE
    prompt = template.format(history=history, question=question, found=found)
    limits = UsageLimits(request_limit=AGENT_MAX_TOOL_CALLS + 2)
    result = await _agent.run(prompt, model=model, deps=deps, usage_limits=limits)
    usage = result.usage
    return AgentResult(result.output, deps.seen, usage.input_tokens + usage.output_tokens)
