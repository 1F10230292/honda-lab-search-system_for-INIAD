"""モデルにつながるかを確かめる（設定の「接続テスト」）。いちばん短いやり取りを 1 回だけ行う。"""

from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.usage import UsageLimits

_agent = Agent(output_type=str, instructions="「OK」とだけ答えてください。")


async def check_model(model: Model) -> None:
    """つながらなければ、例外が出る。"""
    await _agent.run("接続テスト", model=model, usage_limits=UsageLimits(request_limit=1))
