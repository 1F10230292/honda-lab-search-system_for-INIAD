"""本物の AI を呼ばないための作り物。決めた答えを返すモデルと、決めたベクトルを返す関数。"""

import json

import numpy as np
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from app.agents.engine import PydanticAiEngine


class RecordingEngine(PydanticAiEngine):
    """AI に渡った文を覚えておく（学籍番号などが渡っていないかを、テストで確かめるため）。"""

    def __init__(self, model_builder, seen_prompts: list[str]) -> None:
        super().__init__(model_builder)
        self.seen_prompts = seen_prompts


def _searched(messages: list[ModelMessage]) -> bool:
    return any(isinstance(part, ToolReturnPart) for m in messages for part in m.parts)


def scripted_engine(
    answer: dict[str, object] | list[dict[str, object]],
    grouping: dict[str, object] | None = None,
    query: str = "画像認識",
) -> "RecordingEngine":
    """1 回目は検索の道具を呼び、2 回目に answer を返す。分野分けには grouping を返す。

    answer を並びで渡すと、質問のたびに順に返す（最後のものは、繰り返し返す）。
    """
    seen_prompts: list[str] = []
    answers = answer if isinstance(answer, list) else [answer]
    given = 0

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        seen_prompts.append(json.dumps([str(m) for m in messages], ensure_ascii=False))
        output_tool = info.output_tools[0].name
        if not info.function_tools:
            return ModelResponse(parts=[ToolCallPart(output_tool, grouping or {"fields": []})])
        if not _searched(messages):
            return ModelResponse(parts=[ToolCallPart("search_theses", {"query": query})])
        nonlocal given
        current = answers[min(given, len(answers) - 1)]
        given += 1
        return ModelResponse(parts=[ToolCallPart(output_tool, current)])

    return RecordingEngine(lambda api_key, model_name: FunctionModel(respond), seen_prompts)


async def fake_embedder(api_key: str, texts: list[str]):
    return np.ones((len(texts), 2), dtype=np.float32) / np.sqrt(2), 1
