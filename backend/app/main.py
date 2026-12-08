"""サーバーの組み立て。起動: uvicorn app.main:app --port 8600"""

from fastapi import FastAPI

from app.agents.engine import PydanticAiEngine
from app.api import student
from app.api.static_files import mount_frontend
from app.config import DataPaths, default_paths
from app.repositories.database import Database
from app.repositories.embedding_client import embed_texts
from app.repositories.settings_repository import SettingsRepository
from app.repositories.thesis_repository import ThesisRepository
from app.repositories.turn_log import TurnLog
from app.repositories.vector_index import VectorIndexStore
from app.services.answer_engine import AnswerEngine
from app.services.ask_context import AskContext
from app.services.search_session import Embedder


def create_app(
    paths: DataPaths | None = None,
    engine: AnswerEngine | None = None,
    embedder: Embedder | None = None,
) -> FastAPI:
    """engine と embedder は、テストで本物の AI を呼ばないものに差し替えるための引数。"""
    paths = paths or default_paths()
    database = Database(paths.database)
    app = FastAPI(title="卒論検索チャットボット", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.ask_context = AskContext(
        theses=ThesisRepository(database),
        index_store=VectorIndexStore(paths.index),
        settings=SettingsRepository(database),
        turn_log=TurnLog(paths.logs),
        engine=engine or PydanticAiEngine(),
        embedder=embedder or embed_texts,
    )
    app.include_router(student.router)
    mount_frontend(app)
    return app


app = create_app()
