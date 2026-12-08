"""卒論を探す AI エージェント。進行は Pydantic AI に任せ、検索の中身は呼ぶ側が渡す。"""

from dataclasses import dataclass, field

from pydantic_ai import Agent, RunContext
from pydantic_ai.models import Model
from pydantic_ai.usage import UsageLimits

from app.agents.prompts import HISTORY_TEMPLATE, QUESTION_TEMPLATE, SEARCH_INSTRUCTIONS
from app.config import AGENT_MAX_TOOL_CALLS
from app.schemas.answer import AgentAnswer
from app.schemas.thesis import PublicThesis
from app.services.answer_engine import AgentResult, SearchFunction

NO_MORE_SEARCHES = "これ以上は検索できません。ここまでの結果で答えてください。"


@dataclass
class SearchDeps:
    search: SearchFunction
    calls: int = 0
    seen: dict[str, PublicThesis] = field(default_factory=dict)


_agent = Agent(output_type=AgentAnswer, deps_type=SearchDeps, instructions=SEARCH_INSTRUCTIONS)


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
    deps = SearchDeps(search=search)
    if history:
        prompt = HISTORY_TEMPLATE.format(history=history, question=question)
    else:
        prompt = QUESTION_TEMPLATE.format(question=question)
    limits = UsageLimits(request_limit=AGENT_MAX_TOOL_CALLS + 2)
    result = await _agent.run(prompt, model=model, deps=deps, usage_limits=limits)
    usage = result.usage
    return AgentResult(result.output, deps.seen, usage.input_tokens + usage.output_tokens)
