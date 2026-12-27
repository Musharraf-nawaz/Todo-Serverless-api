from unittest.mock import call, patch

from src.db import list_todos


@patch("src.db.get_table")
def test_list_follows_scan_keys_through_empty_page(get_table):
    scan = get_table.return_value.scan
    scan.side_effect = [
        {"Items": [{"id": "a"}], "LastEvaluatedKey": {"id": "a"}},
        {"Items": [], "LastEvaluatedKey": {"id": "b"}},
        {"Items": [{"id": "c"}], "LastEvaluatedKey": {}},
    ]
    assert list_todos() == [{"id": "a"}, {"id": "c"}]
    assert scan.call_args_list == [
        call(),
        call(ExclusiveStartKey={"id": "a"}),
        call(ExclusiveStartKey={"id": "b"}),
    ]
