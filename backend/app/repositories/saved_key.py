"""この PC に保存してあるキーを読む。読むだけで、書かない・記録しない・画面に返さない。

置き場所は、プロジェクトの外（環境変数か、利用者のホームの下）。旧システムと同じ場所を使う。
"""

import os
from pathlib import Path

ENV_NAME = "INIAD_API_KEY"
MAX_KEY_CHARS = 200


def key_file() -> Path:
    return Path.home() / ".thesis_chatbot" / "iniad_api_key.txt"


def load_saved_key() -> str:
    key = os.environ.get(ENV_NAME, "").strip()
    if key:
        return key[:MAX_KEY_CHARS]
    try:
        return key_file().read_text(encoding="utf-8").strip()[:MAX_KEY_CHARS]
    except OSError:
        return ""
