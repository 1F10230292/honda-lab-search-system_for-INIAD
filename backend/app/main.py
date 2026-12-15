"""サーバーの組み立て。起動: uvicorn app.main:app --port 8600"""

import asyncio
from collections.abc import AsyncIterator, Callable
from concurrent.futures import Executor
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.agents.engine import PydanticAiEngine
from app.api import (
    account,
    admin_auth,
    admin_build,
    admin_data,
    admin_intake,
    admin_models,
    admin_review,
    admin_settings,
    admin_usage,
    admin_users,
    history,
    paper_chat,
    papers,
    student,
)
from app.api.response_headers import add_response_headers
from app.api.security import SavedKeyPolicy
from app.api.static_files import mount_frontend
from app.config import DataPaths, default_paths, shared_mode
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.database import Database
from app.repositories.embedding_client import embed_texts
from app.repositories.model_catalog import list_models
from app.repositories.paper_chat_repository import PaperChatRepository
from app.repositories.paper_files import PaperFiles
from app.repositories.saved_key import load_saved_key
from app.repositories.settings_repository import SettingsRepository
from app.repositories.thesis_repository import ThesisRepository
from app.repositories.turn_log import TurnLog
from app.repositories.user_repository import UserRepository
from app.repositories.vector_index import VectorIndexStore
from app.services.admin_auth import AdminAuth
from app.services.admin_theses import AdminTheses
from app.services.answer_engine import AnswerEngine
from app.services.ask_context import AskContext
from app.services.build_service import BuildService
from app.services.history_service import HistoryService
from app.services.intake_service import IntakeService
from app.services.page_renderer import PageRenderer
from app.services.paper_batch import PaperBatchService
from app.services.paper_chat_service import PaperChatContext
from app.services.paper_reader import PaperReader
from app.services.paper_registry import PaperRegistry
from app.services.review_service import ReviewService
from app.services.search_session import Embedder
from app.services.student_auth import StudentAuth
from app.services.usage_service import UsageService

EXPIRE_EVERY_SECONDS = 3600


async def _expire_history_forever(history: HistoryService) -> None:
    """起動したときと、そのあと 1 時間ごとに、古い履歴を消す（動かし続けても消えるように）。"""
    while True:
        await asyncio.to_thread(history.expire)
        await asyncio.sleep(EXPIRE_EVERY_SECONDS)


def create_app(
    paths: DataPaths | None = None,
    engine: AnswerEngine | None = None,
    embedder: Embedder | None = None,
    render_executor: Executor | None = None,
    saved_key: Callable[[], str] = load_saved_key,
    shared: bool | None = None,
) -> FastAPI:
    """engine と embedder は、テストで本物の AI を呼ばないものに差し替えるための引数。"""
    paths = paths or default_paths()
    database = Database(paths.database)
    renderer = PageRenderer(render_executor)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        renderer.warm_up()
        cleaner = asyncio.create_task(_expire_history_forever(app.state.history))
        yield
        cleaner.cancel()
        renderer.close()

    app = FastAPI(
        title="卒論検索チャットボット",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    theses = ThesisRepository(database)
    settings = SettingsRepository(database)
    registry = PaperRegistry(PaperFiles(paths.papers), theses, settings)
    app.state.papers = registry
    app.state.saved_key_policy = SavedKeyPolicy(
        shared=shared_mode() if shared is None else shared, load=saved_key
    )
    app.state.page_renderer = renderer
    app.state.ask_context = ask_context = AskContext(
        theses=theses,
        index_store=VectorIndexStore(paths.index),
        settings=settings,
        turn_log=TurnLog(paths.logs),
        engine=engine or PydanticAiEngine(),
        embedder=embedder or embed_texts,
        has_paper=lambda thesis: registry.servable(thesis.id) is not None,
    )
    app.state.paper_chat = PaperChatContext(ask_context, registry, PaperReader(renderer))
    app.state.admin_auth = AdminAuth(settings)
    app.state.student_auth = StudentAuth(UserRepository(database))
    app.state.history = HistoryService(
        ConversationRepository(database), PaperChatRepository(database), theses, registry
    )
    app.state.admin_theses = AdminTheses(theses, registry)
    app.state.intake = IntakeService(theses, registry)
    app.state.paper_batch = PaperBatchService(theses, registry)
    app.state.build = build = BuildService(ask_context)
    app.state.review = ReviewService(theses)
    app.state.data_paths = paths
    app.state.model_lister = list_models
    app.state.usage = UsageService(ask_context.turn_log, settings)
    # 公開と同時に、要点と索引まで作るとき（F-A29）に、公開の処理から呼ばれる
    app.state.build_finisher = lambda api_key: lambda: build.run_after_publish(api_key)
    add_response_headers(app)
    app.include_router(student.router)
    app.include_router(account.router)
    app.include_router(history.router)
    app.include_router(admin_users.router)
    app.include_router(admin_auth.router)
    app.include_router(admin_settings.router)
    app.include_router(admin_data.router)
    app.include_router(admin_intake.router)
    app.include_router(admin_build.router)
    app.include_router(admin_review.router)
    app.include_router(admin_usage.router)
    app.include_router(admin_models.router)
    app.include_router(paper_chat.router)
    app.include_router(papers.router)
    mount_frontend(app)
    return app


app = create_app()
