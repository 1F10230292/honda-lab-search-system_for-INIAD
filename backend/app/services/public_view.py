"""公開してよい形への変換。学生画面と LLM に渡す卒論は、必ずここを通す。"""

from app.schemas.thesis import PublicThesis, ThesisRecord

RESTRICTED_NOTE = "先生に閲覧可能か確認してください。"
NO_URL_NOTE = "URL未登録"


def to_public(thesis: ThesisRecord) -> PublicThesis:
    # 発表会サイトの CSV にはフォルダの URL しか無く、その中に論文が入っていることがある。
    # そのため、確認が必要な卒論は、リンクを種類によらず全部落とす
    paper_url = None if thesis.restricted else (thesis.paper_url or None)
    folder_url = None if thesis.restricted else (thesis.folder_url or None)
    return PublicThesis(
        id=thesis.id,
        title=thesis.title,
        summary=thesis.summary.strip() or None,
        project=thesis.project or None,
        restricted=thesis.restricted,
        paper_url=paper_url,
        folder_url=folder_url,
        url_note=_url_note(thesis.restricted, paper_url, folder_url),
    )


def _url_note(restricted: bool, paper_url: str | None, folder_url: str | None) -> str:
    if restricted:
        return RESTRICTED_NOTE
    if paper_url or folder_url:
        return ""
    return NO_URL_NOTE
