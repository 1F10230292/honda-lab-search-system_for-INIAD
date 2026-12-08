"""AnswerEngine の実装。Pydantic AI を使うのは、この agents/ の中だけ。"""

from collections.abc import Callable

from pydantic_ai.models import Model

from app.agents.field_grouping import group_into_fields
from app.agents.model_factory import build_model
from app.agents.search_agent import run_search_agent
from app.schemas.answer import Grouping
from app.schemas.thesis import PublicThesis
from app.services.answer_engine import AgentResult, SearchFunction

ModelBuilder = Callable[[str, str], Model]


class PydanticAiEngine:
    def __init__(self, model_builder: ModelBuilder = build_model) -> None:
        # テストでは、本物の AI を呼ばないモデルを返す関数に差し替える
        self._build = model_builder

    async def answer(
        self, api_key: str, model_name: str, question: str, history: str, search: SearchFunction
    ) -> AgentResult:
        return await run_search_agent(self._build(api_key, model_name), question, history, search)

    async def group(
        self, api_key: str, model_name: str, question: str, theses: list[PublicThesis]
    ) -> tuple[Grouping, int]:
        return await group_into_fields(self._build(api_key, model_name), question, theses)
