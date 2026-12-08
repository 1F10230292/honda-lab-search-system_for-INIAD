"""入口で確かめること。書き換える通信は、この画面自身から来たものだけを受け付ける。"""

from urllib.parse import urlparse

from fastapi import Header, HTTPException, Request

MAX_KEY_CHARS = 200


def require_same_origin(request: Request) -> None:
    """ほかのサイトのページから、利用者のブラウザ越しに送られた通信を断る。"""
    origin = request.headers.get("origin")
    if origin is None:
        return
    if urlparse(origin).netloc != request.headers.get("host", ""):
        raise HTTPException(status_code=403, detail="この画面からの通信だけを受け付けます。")


def api_key_header(x_api_key: str = Header(default="", max_length=MAX_KEY_CHARS)) -> str:
    """利用者のキー。この通信の中でだけ使い、どこにも残さない。"""
    return x_api_key.strip()
