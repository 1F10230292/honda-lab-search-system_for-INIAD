"""ビルド済みの画面のファイルを配る。API と同じポートで配るので、利用者が開く場所は 1 つで済む。"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"
PAGES = ("/", "/admin")


def mount_frontend(app: FastAPI, dist: Path = FRONTEND_DIST) -> None:
    index = dist / "index.html"
    if not index.exists():
        # まだビルドしていないとき。API だけで動かす（開発中は Vite が画面を配る）
        return
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    async def page() -> FileResponse:
        # 画面を作り直したあと、古い画面が残らないようにする
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    for path in PAGES:
        app.add_api_route(path, page, methods=["GET"], include_in_schema=False)
