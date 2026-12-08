from app.services.public_view import RESTRICTED_NOTE, to_public
from tests.factories import FAKE_STUDENT_ID, make_record


def test_public_shape_never_carries_student_id_or_csv_no():
    dumped = to_public(make_record()).model_dump_json()
    assert FAKE_STUDENT_ID not in dumped
    assert "student_id" not in dumped and "csv_no" not in dumped


def test_restricted_thesis_has_no_links():
    public = to_public(make_record(restricted=True, paper_url="https://example.com/p.pdf"))
    assert public.paper_url is None and public.folder_url is None
    assert public.url_note == RESTRICTED_NOTE


def test_open_thesis_keeps_links():
    public = to_public(make_record())
    assert public.folder_url == "https://drive.google.com/drive/folders/abc"
    assert public.url_note == ""
