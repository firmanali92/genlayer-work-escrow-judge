"""Local unit tests for the verdict parser (no GenVM needed).

The contract imports `genlayer`, which only exists inside GenVM, so these
tests extract and exec just the pure `_parse_verdict` helper.
Run: python3 -m pytest tests/ -q   (or plain: python3 tests/test_parse_verdict.py)
"""
import ast
import json
import pathlib

SRC = pathlib.Path(__file__).parent.parent / "contracts" / "work_escrow_judge.py"


def load_parser():
    tree = ast.parse(SRC.read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_parse_verdict")
    ns = {"json": json}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(SRC), "exec"), ns)
    return ns["_parse_verdict"]


parse = load_parser()


def test_plain_json():
    v = parse('{"score": 85, "passed": true, "reason": "meets criteria"}')
    assert v == {"score": 85, "passed": True, "reason": "meets criteria"}


def test_code_fenced():
    v = parse('```json\n{"score": 40, "passed": false, "reason": "thin"}\n```')
    assert v["score"] == 40 and v["passed"] is False


def test_dict_input_and_clamp():
    v = parse({"score": 250, "reason": "x"})
    assert v["score"] == 100 and v["passed"] is True


def test_garbage_defaults_to_fail():
    v = parse("no json here")
    assert v["score"] == 0 and v["passed"] is False


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all tests passed")
