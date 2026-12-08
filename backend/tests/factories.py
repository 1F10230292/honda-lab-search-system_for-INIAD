"""テスト用の卒論。学籍番号は、ありえない形の作り物だけを使う。"""

from app.schemas.thesis import ThesisFields, ThesisRecord

FAKE_STUDENT_ID = "s9z999999999"


def make_fields(title: str = "画像認識による作物の病害検出", **overrides) -> ThesisFields:
    values = {
        "title": title,
        "abstract": "畳み込みニューラルネットワークで葉の画像から病害を見分けた。",
        "summary": "葉の画像から病害を見分ける。",
        "project": "スマート農業",
        "folder_url": "https://drive.google.com/drive/folders/abc",
        "student_id": FAKE_STUDENT_ID,
        "csv_no": FAKE_STUDENT_ID,
    }
    return ThesisFields(**{**values, **overrides})


def make_record(thesis_id: str = "T001", **overrides) -> ThesisRecord:
    return ThesisRecord(id=thesis_id, **make_fields(**overrides).model_dump())
