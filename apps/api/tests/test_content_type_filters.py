from app.core.enums import ContentTypeEnum
from app.services.query_service import normalize_content_type_filter


def test_content_type_filter_apps():
    assert normalize_content_type_filter("apps") == ContentTypeEnum.APP


def test_content_type_filter_games():
    assert normalize_content_type_filter("games") == ContentTypeEnum.GAME


def test_content_type_filter_both():
    assert normalize_content_type_filter("both") is None

