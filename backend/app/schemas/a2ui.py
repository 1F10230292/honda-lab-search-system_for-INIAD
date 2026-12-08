"""A2UI v1.0 のメッセージの形。

画面側の @a2ui/web_core の定義（agent_to_renderer.json）に合わせてある。

部品は、画面側のカタログに登録した 2 つ（SearchForm、FieldButtons）だけ。
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

A2UI_VERSION: Literal["1.0"] = "1.0"
ENTRY_CATALOG_ID = "https://thesis-search.local/catalogs/entry/v1"
ROOT_COMPONENT_ID = "root"


class DataBinding(BaseModel):
    """データモデルの中の場所を指す。画面側が、そこの値を読み書きする。"""

    model_config = ConfigDict(populate_by_name=True)
    path: str = Field(alias="@path")


class ActionEvent(BaseModel):
    name: str
    context: dict[str, str | DataBinding]


class Action(BaseModel):
    event: ActionEvent


class SearchFormComponent(BaseModel):
    id: str = ROOT_COMPONENT_ID
    component: Literal["SearchForm"] = "SearchForm"
    label: str
    placeholder: str
    value: DataBinding
    submitLabel: str  # noqa: N815  A2UI の約束に合わせた名前
    usedLabel: str  # noqa: N815
    disabled: DataBinding
    onSubmit: Action  # noqa: N815


class FieldOption(BaseModel):
    label: str
    count: int
    onSelect: Action  # noqa: N815


class FieldButtonsComponent(BaseModel):
    id: str = ROOT_COMPONENT_ID
    component: Literal["FieldButtons"] = "FieldButtons"
    options: list[FieldOption]
    disabled: DataBinding
    selected: DataBinding


class CreateSurface(BaseModel):
    surfaceId: str  # noqa: N815
    catalogId: str = ENTRY_CATALOG_ID  # noqa: N815
    components: list[SearchFormComponent | FieldButtonsComponent]
    dataModel: dict[str, Any]  # noqa: N815


class CreateSurfaceMessage(BaseModel):
    version: Literal["1.0"] = A2UI_VERSION
    createSurface: CreateSurface  # noqa: N815


class UpdateDataModel(BaseModel):
    surfaceId: str  # noqa: N815
    path: str
    value: Any


class UpdateDataModelMessage(BaseModel):
    version: Literal["1.0"] = A2UI_VERSION
    updateDataModel: UpdateDataModel  # noqa: N815


class DeleteSurface(BaseModel):
    surfaceId: str  # noqa: N815


class DeleteSurfaceMessage(BaseModel):
    version: Literal["1.0"] = A2UI_VERSION
    deleteSurface: DeleteSurface  # noqa: N815


A2uiMessage = CreateSurfaceMessage | UpdateDataModelMessage | DeleteSurfaceMessage


class ClientAction(BaseModel):
    """画面から届く操作。中身は信用せず、受け取った側で確かめる。"""

    name: str = Field(max_length=40)
    surfaceId: str = Field(max_length=120)  # noqa: N815
    context: dict[str, Any] = Field(default_factory=dict)
