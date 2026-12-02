"""校验测试：活动方案 Output Schema（order 2408）。

覆盖 AC1-AC4。运行：python -m pytest tests -v
"""
import json
import os
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = Path(os.environ.get("EVENT_PLAN_SCHEMA", str(ROOT / "schemas" / "ops" / "event_plan.v1.json")))
VALID_DIR = ROOT / "samples" / "valid"
INVALID_DIR = ROOT / "samples" / "invalid"


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_schema():
    return load_json(SCHEMA_PATH)


# 每份非法样例的预期失败原因：文件名 -> (expected_keyword, expected_path_prefix)
INVALID_EXPECTATIONS = {
    "invalid_01.json": ("minItems", "agenda"),
    "invalid_02.json": ("type", "kpis/0/target_value"),
    "invalid_03.json": ("additionalProperties", "materials/0"),
    "invalid_04.json": ("minItems", "risks"),
    "invalid_05.json": ("enum", "promotion_plan/0/channel"),
}


def errors_of(instance, schema=None):
    schema = schema or load_schema()
    validator = Draft202012Validator(schema)
    return sorted(validator.iter_errors(instance), key=lambda e: (list(e.absolute_path), e.message))


def test_ac4_metaschema_and_schema_id(capsys):
    """AC4: Schema 本身通过 draft 2020-12 元模式校验，$schema 正确。"""
    schema = load_schema()
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    Draft202012Validator.check_schema(schema)
    with capsys.disabled():
        print("AC4 | metaschema=OK | $schema=" + schema["$schema"])


@pytest.mark.parametrize("path", sorted(VALID_DIR.glob("*.json")), ids=lambda p: p.name)
def test_ac1_valid_samples_pass(path, capsys):
    """AC1: 5 份合法样例全部校验通过。"""
    errs = errors_of(load_json(path))
    with capsys.disabled():
        print("AC1 合法 " + path.name + " -> " + ("PASS" if not errs else "FAIL: " + errs[0].message))
    assert errs == [], "合法样例不应报错：" + str([e.message for e in errs])


@pytest.mark.parametrize("path", sorted(INVALID_DIR.glob("*.json")), ids=lambda p: p.name)
def test_ac1_invalid_samples_fail(path, capsys):
    """AC1: 5 份非法样例各自按预期原因失败。"""
    expected_kw, expected_path = INVALID_EXPECTATIONS[path.name]
    errs = errors_of(load_json(path))
    matched = [
        e for e in errs
        if e.validator == expected_kw and "/".join(map(str, e.absolute_path)).startswith(expected_path)
    ]
    with capsys.disabled():
        detail = "no-error" if not errs else (errs[0].validator + "@/" + "/".join(map(str, errs[0].absolute_path)))
        print("AC1 非法 " + path.name + " -> FAIL(预期) 实际=" + detail)
    assert errs, "非法样例 " + path.name + " 应当校验失败却通过了"
    assert matched, (
        path.name + " 期望关键字 " + expected_kw + " 在路径 " + expected_path
        + "，实际 " + json.dumps([[e.validator, list(e.absolute_path)] for e in errs], ensure_ascii=False)
    )


def test_ac2_materials_price_field_rejected(capsys):
    """AC2: materials 项里出现 price 字段必须校验失败。"""
    instance = load_json(VALID_DIR / "valid_01.json")
    # 基线先确认合法
    assert errors_of(instance) == []
    instance["materials"][0]["price"] = 199
    errs = errors_of(instance)
    hit = [e for e in errs if e.validator == "additionalProperties" and list(e.absolute_path) == ["materials", 0]]
    with capsys.disabled():
        print("AC2 materials 加 price -> " + ("FAIL(预期,additionalProperties)" if hit else "未拦截"))
    assert hit, "materials 项加入 price 未被 additionalProperties 拦截"


def test_ac3_risks_too_few_rejected(capsys):
    """AC3: risks 少于 3 项必须校验失败。"""
    instance = load_json(VALID_DIR / "valid_01.json")
    instance["risks"] = instance["risks"][:2]
    errs = errors_of(instance)
    hit = [e for e in errs if e.validator == "minItems" and list(e.absolute_path) == ["risks"]]
    with capsys.disabled():
        print("AC3 risks 仅 2 项 -> " + ("FAIL(预期,minItems)" if hit else "未拦截"))
    assert hit, "risks 少于 3 项未被 minItems 拦截"


def test_title_and_one_liner_length_limits(capsys):
    """补充：title>40 字、one_liner>60 字必须失败（字符上限）。"""
    base = load_json(VALID_DIR / "valid_01.json")
    over_title = dict(base, title="活" * 41)
    over_line = dict(base, one_liner="简" * 61)
    t_errs = errors_of(over_title)
    o_errs = errors_of(over_line)
    with capsys.disabled():
        print("补充 title 41 字 -> " + ("FAIL(预期,maxLength)" if any(e.validator == "maxLength" for e in t_errs) else "未拦截"))
        print("补充 one_liner 61 字 -> " + ("FAIL(预期,maxLength)" if any(e.validator == "maxLength" for e in o_errs) else "未拦截"))
    assert any(e.validator == "maxLength" for e in t_errs)
    assert any(e.validator == "maxLength" for e in o_errs)


def test_agenda_upper_bound(capsys):
    """补充：agenda 超过 20 项必须失败。"""
    base = load_json(VALID_DIR / "valid_01.json")
    item = dict(base["agenda"][0])
    base["agenda"] = [dict(item) for _ in range(21)]
    errs = errors_of(base)
    hit = [e for e in errs if e.validator == "maxItems" and list(e.absolute_path) == ["agenda"]]
    with capsys.disabled():
        print("补充 agenda 21 项 -> " + ("FAIL(预期,maxItems)" if hit else "未拦截"))
    assert hit