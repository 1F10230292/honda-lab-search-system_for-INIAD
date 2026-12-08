"""サーバーが作る A2UI メッセージの見本。画面側のテストが、同じファイルを読んで表示できるかを確かめる。

形を変えたら、UPDATE_CONTRACT=1 を付けて pytest を走らせ、見本を作り直す（画面側のテストも走らせること）。
"""

import json
import os
from pathlib import Path

from app.a2ui import entry_messages

CONTRACT_FILE = Path(__file__).resolve().parents[2] / "contract" / "entry_messages.json"
CONVERSATION = "contract-0001"


def build_sample() -> dict[str, object]:
    fields_surface = entry_messages.fields_surface_id(CONVERSATION)
    return {
        "form": entry_messages.to_json(entry_messages.search_form(CONVERSATION)),
        "fields": entry_messages.to_json(
            entry_messages.field_buttons(CONVERSATION, {"農業": 2, "医療": 4})
        ),
        "fields_used": entry_messages.to_json(entry_messages.mark_used(fields_surface, "医療")),
    }


def test_messages_match_the_contract_file():
    sample = json.dumps(build_sample(), ensure_ascii=False, indent=2) + "\n"
    if os.environ.get("UPDATE_CONTRACT") == "1":
        CONTRACT_FILE.write_text(sample, encoding="utf-8")
    assert CONTRACT_FILE.read_text(encoding="utf-8") == sample
