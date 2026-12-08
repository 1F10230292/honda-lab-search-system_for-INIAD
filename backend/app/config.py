"""場所と上限の決まりごと。値を 1 か所に集め、テストでは保存場所だけ差し替えられるようにする。"""

import os
from dataclasses import dataclass
from pathlib import Path

AI_BASE_URL = "https://api.openai.iniad.org/api/v1"
DEFAULT_CHAT_MODEL = "gpt-6-luna"
EMBEDDING_MODEL = os.environ.get("INIAD_EMBED_MODEL", "text-embedding-3-small")

# AI-MOP の上限は 1 分 50 回。まとめて呼ぶ処理は余裕を見て 40 回に抑える
BULK_CALLS_PER_MINUTE = 40

RRF_K = 60
SEARCH_RESULT_LIMIT = 8
AGENT_MAX_TOOL_CALLS = 6
AI_TIMEOUT_SECONDS = 90
# これ以上なら分野ボタンを出す（要件定義書 F-S51）
FIELD_BUTTON_THRESHOLD = 6

# 「AI と話す」で、1 つの質問のあいだに AI が見られる画像の数と、頼める回数（F-S44）
PAPER_CHAT_MAX_VIEWS = 4
PAPER_CHAT_MAX_ROUNDS = 3

MAX_QUESTION_CHARS = 500
MAX_PDF_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True)
class DataPaths:
    """バックアップは、この 4 つをコピーすれば足りる（N-31）。"""

    root: Path

    @property
    def database(self) -> Path:
        return self.root / "theses.db"

    @property
    def papers(self) -> Path:
        return self.root / "papers"

    @property
    def index(self) -> Path:
        return self.root / "index"

    @property
    def logs(self) -> Path:
        return self.root / "logs"


def shared_mode() -> bool:
    """共有モード（ほかの PC からも開ける起動）か。起動ファイルが THESIS_SHARED=1 を付ける。"""
    return os.environ.get("THESIS_SHARED") == "1"


def default_paths() -> DataPaths:
    root = os.environ.get("THESIS_DATA_DIR")
    return DataPaths(Path(root) if root else Path(__file__).resolve().parent.parent / "data")
