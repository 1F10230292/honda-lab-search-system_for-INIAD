"""利用者のキーから、AI-MOP につなぐモデルを作る。キーはこの関数の中でしか持たない。"""

import os

from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIResponsesModel, OpenAIResponsesModelSettings
from pydantic_ai.providers.openai import OpenAIProvider

from app.config import AI_BASE_URL

# 起動のたびに出る案内（外部の計測サービスの宣伝）を出さない。計測の機能は使わない
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")


# 検索と分野分けは、考える量を少なくして速くする（旧システムと同じ設定）
QUICK = OpenAIResponsesModelSettings(openai_reasoning_effort="low")


def build_model(api_key: str, model_name: str) -> Model:
    provider = OpenAIProvider(base_url=AI_BASE_URL, api_key=api_key)
    return OpenAIResponsesModel(model_name, provider=provider)
