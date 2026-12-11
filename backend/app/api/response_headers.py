"""すべての返事に付ける、もれを防ぐためのヘッダー。"""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

ALWAYS = {
    # ファイルの種類を、ブラウザに勝手に決めさせない
    "X-Content-Type-Options": "nosniff",
    # ほかのサイトへ移るときに、この画面の場所（URL）を伝えない
    "Referrer-Policy": "no-referrer",
    # ほかのサイトのページの中に、この画面を埋め込ませない
    "X-Frame-Options": "DENY",
}


def add_response_headers(app: FastAPI) -> None:
    @app.middleware("http")
    async def _headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        for name, value in ALWAYS.items():
            response.headers.setdefault(name, value)
        if request.url.path.startswith("/api/"):
            # 卒論のデータや管理画面の内容を、ブラウザに保存させない（共用の PC に残さないため）。
            # ページの画像のように、入口が自分で決めているものは、そのままにする
            response.headers.setdefault("Cache-Control", "no-store")
        return response
