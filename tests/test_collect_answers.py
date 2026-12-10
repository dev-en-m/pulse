import json
from types import SimpleNamespace

import collect_answers


def fake_client(observations):
    page = SimpleNamespace(data=observations)
    get_many = lambda **_: page
    return lambda: SimpleNamespace(api=SimpleNamespace(observations=SimpleNamespace(get_many=get_many)))


def observation(raw_input, output="It is 5."):
    return SimpleNamespace(name="x: answer", input=raw_input, output=output)


def test_as_value_keeps_plain_text_and_non_strings():
    assert collect_answers.as_value("not json") == "not json"
    assert collect_answers.as_value(None) is None


def test_answer_call_reads_the_prompt(monkeypatch):
    user = "Question: How many?\nSQL: select 1\nResult: 5"
    monkeypatch.setattr(collect_answers, "get_client", fake_client([observation(json.dumps({"user": user}))]))
    assert collect_answers.answer_call("t") == {"question": "How many?", "sql": "select 1", "result": "5", "answer": "It is 5."}


def test_answer_call_survives_input_that_is_not_a_dict(monkeypatch):
    for raw in (None, "plain text", "[1]"):
        monkeypatch.setattr(collect_answers, "get_client", fake_client([observation(raw)]))
        assert collect_answers.answer_call("t")["question"] == ""


def test_answer_call_returns_none_without_answer_call(monkeypatch):
    monkeypatch.setattr(collect_answers, "get_client", fake_client([SimpleNamespace(name=None, input=None, output=None)]))
    assert collect_answers.answer_call("t") is None
