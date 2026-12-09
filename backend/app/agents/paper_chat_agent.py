"""論文について話す AI エージェント。画像を見る道具の中身は、呼ぶ側が渡す。"""

from dataclasses import dataclass

from pydantic_ai import Agent, BinaryContent, RunContext, ToolReturn
from pydantic_ai.models import Model
from pydantic_ai.usage import UsageLimits

from app.agents.prompts import PAPER_CHAT_INSTRUCTIONS, PAPER_CHAT_TEMPLATE
from app.config import PAPER_CHAT_MAX_ROUNDS
from app.services.answer_engine import PaperChatJob, ViewFunction

NO_IMAGES = "渡せる画像がありません。ここまでに分かったことで答えてください。"


@dataclass
class PaperChatDeps:
    view: ViewFunction


_agent = Agent(output_type=str, deps_type=PaperChatDeps, instructions=PAPER_CHAT_INSTRUCTIONS)


@_agent.tool
async def view_figures(
    ctx: RunContext[PaperChatDeps], labels: list[str] | None = None, pages: list[int] | None = None
) -> ToolReturn | str:
    """論文の図・表の画像を見る。図やグラフの形、表のマスの中身を確かめるときに使う。

    Args:
        labels: 見たい図・表・数式の名前（例: 図1, 表2, 数式1）。一覧にあるもの。
        pages: ページ全体を見たいときの、ページの番号（1 から）。
    """
    viewed = await ctx.deps.view(labels or [], pages or [])
    lost = f"（見つからなかったもの: {'、'.join(viewed.missing)}）" if viewed.missing else ""
    if not viewed.images:
        return NO_IMAGES + lost
    images = [BinaryContent(data, media_type=kind) for data, kind in viewed.images]
    return ToolReturn(
        return_value=f"画像を渡します: {'、'.join(viewed.names)}{lost}",
        content=["頼まれた画像です。これを見て、質問に答えてください。", *images],
    )


async def run_paper_chat(model: Model, job: PaperChatJob) -> tuple[str, int]:
    prompt = PAPER_CHAT_TEMPLATE.format(
        material=job.material, history=job.history or "（まだありません）", question=job.question
    )
    # 画像を頼める回数は道具の側で止める。ここの上限は、止まらなくなったときの備え
    limits = UsageLimits(request_limit=PAPER_CHAT_MAX_ROUNDS + 3)
    result = await _agent.run(
        prompt, model=model, deps=PaperChatDeps(job.view), usage_limits=limits
    )
    usage = result.usage
    return result.output, usage.input_tokens + usage.output_tokens
