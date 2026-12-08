"""検索の入口（フォームと分野ボタン）の A2UI メッセージを組み立てる。LLM には書かせない。"""

from app.schemas.a2ui import (
    A2uiMessage,
    Action,
    ActionEvent,
    CreateSurface,
    CreateSurfaceMessage,
    DataBinding,
    FieldButtonsComponent,
    FieldOption,
    SearchFormComponent,
    UpdateDataModel,
    UpdateDataModelMessage,
)

SUBMIT_SEARCH = "submit_search"
SELECT_FIELD = "select_field"
FORM_LABEL = "どのようなことを検索したいか"
FORM_PLACEHOLDER = "例：口コミサイトをスクレイピングして感情分析したい"


def form_surface_id(conversation_id: str) -> str:
    return f"form-{conversation_id}"


def fields_surface_id(conversation_id: str) -> str:
    return f"fields-{conversation_id}"


def search_form(conversation_id: str) -> list[A2uiMessage]:
    action = Action(
        event=ActionEvent(name=SUBMIT_SEARCH, context={"query": DataBinding(path="/query")})
    )
    form = SearchFormComponent(
        label=FORM_LABEL,
        placeholder=FORM_PLACEHOLDER,
        value=DataBinding(path="/query"),
        submitLabel="送る",
        usedLabel="送信済み",
        disabled=DataBinding(path="/used"),
        onSubmit=action,
    )
    surface = CreateSurface(
        surfaceId=form_surface_id(conversation_id),
        components=[form],
        dataModel={"query": "", "used": False},
    )
    return [CreateSurfaceMessage(createSurface=surface)]


def field_buttons(conversation_id: str, counts: dict[str, int]) -> list[A2uiMessage]:
    """counts は、分野名から件数への対応。学籍番号などは、ここに入りようがない形にしてある。"""
    options = [
        FieldOption(
            label=name,
            count=count,
            onSelect=Action(event=ActionEvent(name=SELECT_FIELD, context={"field": name})),
        )
        for name, count in counts.items()
    ]
    buttons = FieldButtonsComponent(
        options=options,
        disabled=DataBinding(path="/used"),
        selected=DataBinding(path="/selected"),
    )
    surface = CreateSurface(
        surfaceId=fields_surface_id(conversation_id),
        components=[buttons],
        dataModel={"used": False, "selected": ""},
    )
    return [CreateSurfaceMessage(createSurface=surface)]


def mark_used(surface_id: str, selected: str | None = None) -> list[A2uiMessage]:
    """押したあとも会話に残すが、二度は押せないようにする（F-S54）。"""
    messages: list[A2uiMessage] = [
        UpdateDataModelMessage(
            updateDataModel=UpdateDataModel(surfaceId=surface_id, path="/used", value=True)
        )
    ]
    if selected is not None:
        update = UpdateDataModel(surfaceId=surface_id, path="/selected", value=selected)
        messages.append(UpdateDataModelMessage(updateDataModel=update))
    return messages


def to_json(messages: list[A2uiMessage]) -> list[dict[str, object]]:
    return [message.model_dump(by_alias=True) for message in messages]
