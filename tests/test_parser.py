import json

import pytest

from jsonstream import JSONStreamParser, parse_array_stream, parse_stream


def test_single_object_in_one_chunk():
    parser = JSONStreamParser()
    assert parser.feed('{"a": 1}') == [{"a": 1}]
    assert parser.close() == 1


def test_values_split_across_chunks():
    chunks = ['{"a": ', '1, "b"', ': [1, 2, ', '3]}', '{"c": true}']
    assert list(parse_stream(chunks)) == [{"a": 1, "b": [1, 2, 3]}, {"c": True}]


def test_json_lines():
    text = '{"id": 1}\n{"id": 2}\n{"id": 3}\n'
    chunks = [text[i:i + 7] for i in range(0, len(text), 7)]
    assert [value["id"] for value in parse_stream(chunks)] == [1, 2, 3]


def test_braces_and_quotes_inside_strings_do_not_confuse_it():
    payload = {"text": 'a } b ] c " d \\ e', "n": 2}
    encoded = json.dumps(payload)
    chunks = [encoded[i:i + 3] for i in range(0, len(encoded), 3)]
    assert list(parse_stream(chunks)) == [payload]


def test_scalars_are_values_too():
    assert list(parse_stream(["1 2 ", "3 true null", ' "x"'])) == [1, 2, 3, True, None, "x"]


def test_incomplete_stream_raises_on_close():
    parser = JSONStreamParser()
    assert parser.feed('{"a": [1, 2') == []
    with pytest.raises(ValueError):
        parser.close()


def test_top_level_array_streams_element_by_element():
    chunks = ['[{"a": 1}, ', '{"b": [1, 2]}', ', 3, "four"', ']']
    assert list(parse_array_stream(chunks)) == [{"a": 1}, {"b": [1, 2]}, 3, "four"]


def test_empty_array_and_single_element():
    assert list(parse_array_stream(["[", "]"])) == []
    assert list(parse_array_stream(['[{"only": true}]'])) == [{"only": True}]


def test_validation():
    with pytest.raises(TypeError):
        JSONStreamParser().feed(b"{}")
    with pytest.raises(ValueError):
        list(parse_array_stream(['{"not": "an array"}']))
    with pytest.raises(ValueError):
        list(parse_array_stream(['[{"a": 1}']))
