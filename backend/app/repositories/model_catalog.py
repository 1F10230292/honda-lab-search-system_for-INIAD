"""AI-MOP で使えるモデルの一覧。キーは引数で受け取り、どこにも置かない。"""

from openai import AsyncOpenAI

from app.config import AI_BASE_URL

MAX_MODELS = 300


async def list_models(api_key: str) -> list[str]:
    client = AsyncOpenAI(api_key=api_key, base_url=AI_BASE_URL)
    try:
        page = await client.models.list()
        return sorted({model.id for model in page.data})[:MAX_MODELS]
    finally:
        await client.close()
