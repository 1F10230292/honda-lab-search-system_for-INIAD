"""会話ごとの入口の状態。分野ボタンの選択が、サーバーの出したものかを確かめるために持つ。

サーバーのメモリにだけ置く（再起動で消えてよい。消えたら、利用者は会話をリセットすればよい）。
"""

from collections import OrderedDict
from dataclasses import dataclass, field

from app.schemas.ask import ThesisCard

MAX_CONVERSATIONS = 500


@dataclass
class EntryState:
    question: str = ""
    # いま出しているフォームが何回目か、もう送られたか
    form_round: int = 1
    form_used: bool = False
    fields: dict[str, list[ThesisCard]] = field(default_factory=dict)
    # いま出している分野ボタンが何回目か（0 は、まだ出していない）、もう選ばれたか
    fields_round: int = 0
    field_selected: bool = False
    # この回の返事で、分野ボタンを出したか（出したら、選ばれるまで次のフォームは出さない）
    offered_now: bool = False


class ConversationStore:
    def __init__(self) -> None:
        self._states: OrderedDict[str, EntryState] = OrderedDict()

    def get(self, conversation_id: str) -> EntryState:
        state = self._states.get(conversation_id)
        if state is None:
            state = EntryState()
            self._states[conversation_id] = state
            # 古い会話から捨てる（開きっぱなしのタブで、メモリが増え続けないようにするため）
            while len(self._states) > MAX_CONVERSATIONS:
                self._states.popitem(last=False)
        return state
