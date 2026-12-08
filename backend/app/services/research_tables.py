"""利用記録から、研究用データの 4 つの表を作る（7.3）。

記録に無い項目（キー・氏名・学籍番号）は、出ようがない。
"""

import statistics
from collections import defaultdict
from dataclasses import dataclass, field

from app.schemas.log import ActionRecord, TurnRecord
from app.schemas.usage import ConditionRow

Row = dict[str, object]

TURN_FIELDS = [
    "time",
    "conversation_id",
    "turn_id",
    "label",
    "version",
    "answer_mode",
    "retriever",
    "question",
    "form_input",
    "hit_count",
    "buttons_shown",
    "selected_field",
    "n_searches",
    "n_shown",
    "shown_ids",
    "answered_with_text",
    "seconds",
    "first_output_seconds",
    "tokens",
    "error",
    "no_hit",
    "feedback",
    "reads",
    "downloads",
    "chats",
]
RESULT_FIELDS = [
    "time",
    "turn_id",
    "label",
    "version",
    "retriever",
    "search_no",
    "query",
    "rank",
    "thesis_id",
    "score",
    "shown",
    "read",
    "downloaded",
    "chatted",
]
ACTION_FIELDS = ["time", "conversation_id", "turn_id", "kind", "thesis_id", "card_position"]
SUMMARY_FIELDS = list(ConditionRow.model_fields)


@dataclass
class Reaction:
    """質問 1 つに対して、利用者がしたこと。"""

    feedback: str = ""
    by_kind: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))


def reactions(actions: list[ActionRecord]) -> dict[str, Reaction]:
    found: dict[str, Reaction] = defaultdict(Reaction)
    for action in actions:
        reaction = found[action.turn_id]
        if action.kind in ("good", "bad"):
            reaction.feedback = action.kind
        else:
            reaction.by_kind[action.kind].add(action.thesis_id)
    return found


def is_no_hit(turn: TurnRecord) -> bool:
    """探したのに、何も出せなかった質問。"""
    asked = bool(turn.searches) or (turn.entry is not None and turn.entry.form_input != "")
    return asked and not turn.error and not turn.shown_ids


def turn_rows(turns: list[TurnRecord], actions: list[ActionRecord]) -> list[Row]:
    found = reactions(actions)
    rows = []
    for turn in turns:
        reaction = found.get(turn.turn_id, Reaction())
        entry = turn.entry
        row: Row = turn.model_dump(exclude={"searches", "shown_ids", "entry"})
        row.update(
            form_input=entry.form_input if entry else "",
            hit_count=entry.hit_count if entry else "",
            buttons_shown=entry.buttons_shown if entry else "",
            selected_field=entry.selected_field if entry else "",
            n_searches=len(turn.searches),
            n_shown=len(turn.shown_ids),
            shown_ids=" ".join(turn.shown_ids),
            no_hit=is_no_hit(turn),
            feedback=reaction.feedback,
            reads=len(reaction.by_kind["read"]),
            downloads=len(reaction.by_kind["download"]),
            chats=len(reaction.by_kind["chat"]),
        )
        rows.append(row)
    return rows


def result_rows(turns: list[TurnRecord], actions: list[ActionRecord]) -> list[Row]:
    """検索で取り出した卒論 1 件が 1 行。"""
    found = reactions(actions)
    rows: list[Row] = []
    for turn in turns:
        kinds = found.get(turn.turn_id, Reaction()).by_kind
        for number, search in enumerate(turn.searches, 1):
            for result in search.results:
                thesis_id = result.thesis_id
                rows.append(
                    {
                        "time": turn.time,
                        "turn_id": turn.turn_id,
                        "label": turn.label,
                        "version": turn.version,
                        "retriever": turn.retriever,
                        "search_no": number,
                        "query": search.query,
                        "rank": result.rank,
                        "thesis_id": thesis_id,
                        "score": round(result.score, 6),
                        "shown": thesis_id in turn.shown_ids,
                        "read": thesis_id in kinds["read"],
                        "downloaded": thesis_id in kinds["download"],
                        "chatted": thesis_id in kinds["chat"],
                    }
                )
    return rows


def summary_rows(turns: list[TurnRecord], actions: list[ActionRecord]) -> list[ConditionRow]:
    found = reactions(actions)
    groups: dict[tuple[str, str, str, str], list[TurnRecord]] = defaultdict(list)
    for turn in turns:
        groups[(turn.label, turn.version, turn.answer_mode, turn.retriever)].append(turn)
    rows = []
    for (label, version, mode, retriever), group in sorted(groups.items()):
        seen = [found.get(turn.turn_id, Reaction()) for turn in group]
        rows.append(
            ConditionRow(
                label=label,
                version=version,
                answer_mode=mode,
                retriever=retriever,
                turns=len(group),
                errors=sum(bool(turn.error) for turn in group),
                no_hit=sum(is_no_hit(turn) for turn in group),
                with_text=sum(turn.answered_with_text for turn in group),
                good=sum(reaction.feedback == "good" for reaction in seen),
                bad=sum(reaction.feedback == "bad" for reaction in seen),
                reads=sum(len(reaction.by_kind["read"]) for reaction in seen),
                downloads=sum(len(reaction.by_kind["download"]) for reaction in seen),
                chats=sum(len(reaction.by_kind["chat"]) for reaction in seen),
                median_seconds=round(statistics.median(turn.seconds for turn in group), 2),
                tokens=sum(turn.tokens for turn in group),
            )
        )
    return rows
