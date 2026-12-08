"""利用状況の集計（F-A60・F-A61）と、研究用データの zip（7.3）。利用記録（JSON Lines）から作る。"""

import io
import zipfile
from collections import Counter
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.repositories.settings_repository import SettingsRepository
from app.repositories.turn_log import ACTIONS_FILE, PAPER_CHATS_FILE, TURNS_FILE, TurnLog
from app.schemas.log import ActionRecord, TurnRecord
from app.schemas.usage import RecentQuestion, UsageView
from app.services.ask_context import LABEL_KEY
from app.services.csv_text import to_csv
from app.services.research_readme import README
from app.services.research_tables import (
    ACTION_FIELDS,
    RESULT_FIELDS,
    SUMMARY_FIELDS,
    TURN_FIELDS,
    is_no_hit,
    result_rows,
    summary_rows,
    turn_rows,
)

Record = TypeVar("Record", bound=BaseModel)
RECENT = 30
NO_HIT_SHOWN = 20


@dataclass
class UsageService:
    log: TurnLog
    settings: SettingsRepository

    def view(self) -> UsageView:
        turns, actions = self._turns(), self._actions()
        no_hit = [turn.question for turn in reversed(turns) if is_no_hit(turn) and turn.question]
        recent = [
            RecentQuestion(
                time=turn.time,
                question=turn.question or (turn.entry.form_input if turn.entry else ""),
                answer_mode=turn.answer_mode,
                shown=len(turn.shown_ids),
                error=bool(turn.error),
            )
            for turn in reversed(turns[-RECENT:])
        ]
        return UsageView(
            turns=len(turns),
            tokens=sum(turn.tokens for turn in turns),
            errors=sum(bool(turn.error) for turn in turns),
            paper_chats=len(self.log.read_lines(PAPER_CHATS_FILE)),
            by_mode=dict(Counter(turn.answer_mode or "（なし）" for turn in turns)),
            no_hit_questions=list(dict.fromkeys(no_hit))[:NO_HIT_SHOWN],
            recent=recent,
            conditions=summary_rows(turns, actions),
            label=self.settings.get(LABEL_KEY),
        )

    def set_label(self, label: str) -> None:
        self.settings.set(LABEL_KEY, label.strip())

    def research_zip(self) -> bytes:
        """4 つの表（CSV）と、列の説明を、1 つの zip にまとめる。"""
        turns, actions = self._turns(), self._actions()
        summary = [row.model_dump() for row in summary_rows(turns, actions)]
        files = {
            "turns.csv": to_csv(TURN_FIELDS, turn_rows(turns, actions)),
            "results.csv": to_csv(RESULT_FIELDS, result_rows(turns, actions)),
            "actions.csv": to_csv(ACTION_FIELDS, [action.model_dump() for action in actions]),
            "summary.csv": to_csv(SUMMARY_FIELDS, summary),
            "README.txt": README,
        }
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, text in files.items():
                archive.writestr(name, text.encode("utf-8"))
        return buffer.getvalue()

    def _turns(self) -> list[TurnRecord]:
        return _parse(self.log.read_lines(TURNS_FILE), TurnRecord)

    def _actions(self) -> list[ActionRecord]:
        return _parse(self.log.read_lines(ACTIONS_FILE), ActionRecord)


def _parse(lines: list[str], kind: type[Record]) -> list[Record]:
    """読めない行（途中で切れた行など）は飛ばす。"""
    records = []
    for line in lines:
        try:
            records.append(kind.model_validate_json(line))
        except ValidationError:
            continue
    return records
