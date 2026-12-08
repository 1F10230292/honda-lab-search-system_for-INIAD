"""入口で確かめること。書き換える通信は、この画面自身から来たものだけを受け付ける。"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated
from urllib.parse import urlparse

from fastapi import Depends, Header, HTTPException, Request

MAX_KEY_CHARS = 200
THIS_PC = ("127.0.0.1", "::1")


@dataclass(frozen=True)
class SavedKeyPolicy:
    """この PC に保存してあるキーを、だれに使わせるかの決まり（F-S05）。"""

    shared: bool  # 共有モード（ほかの PC からも開ける起動）のときは、だれにも使わせない
    load: Callable[[], str]

    def key_for(self, request: Request) -> str:
        """サーバーを動かしている PC 自身のブラウザから来た通信にだけ、保存してあるキーを返す。

        途中の中継が付ける「元の送り主」のヘッダーは信用しない（書き換えられるため）。
        """
        if self.shared or request.client is None or request.client.host not in THIS_PC:
            return ""
        return self.load()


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


def saved_key_policy(request: Request) -> SavedKeyPolicy:
    policy: SavedKeyPolicy = request.app.state.saved_key_policy
    return policy


def effective_api_key(
    request: Request,
    header_key: Annotated[str, Depends(api_key_header)],
    policy: Annotated[SavedKeyPolicy, Depends(saved_key_policy)],
    x_keyless: str = Header(default="", max_length=8),
) -> str:
    """この通信で使うキー。入れたキーが無く、「キーなしで使う」でもなければ、保存してあるキー。"""
    if header_key or x_keyless == "1":
        return header_key
    return policy.key_for(request)
