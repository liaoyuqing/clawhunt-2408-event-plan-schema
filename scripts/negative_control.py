"""反向对照：故意改坏三处 Schema 约束，确认对应测试会变红。

流程：
  1. 复制整个工程到临时目录
  2. 依次应用三个变异（每次用全新副本，避免相互污染）
  3. 每个变异只跑其对应测试节点，必须非 0 退出（变红）
  4. 未改动基线跑全量测试，必须 0 退出（全绿）
  5. 全部命中后打印 RESULT: ALL_MUTANTS_CAUGHT

用法：python scripts/negative_control.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_REL = Path("schemas") / "ops" / "event_plan.v1.json"

# 三个变异：名称、对 schema 的改动、应被打红的测试节点
MUTANTS = [
    (
        "materials.additionalProperties->true",
        lambda s: _set(s["properties"]["materials"]["items"], "additionalProperties", True),
        "tests/test_schema.py::test_ac2_materials_price_field_rejected",
    ),
    (
        "risks.minItems->0",
        lambda s: _set(s["properties"]["risks"], "minItems", 0),
        "tests/test_schema.py::test_ac3_risks_too_few_rejected",
    ),
    (
        "agenda.maxItems->999",
        lambda s: _set(s["properties"]["agenda"], "maxItems", 999),
        "tests/test_schema.py::test_agenda_upper_bound",
    ),
]


def _set(obj, key, value):
    obj[key] = value
    return obj


def run_pytest(cwd, node):
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", node, "-q", "-p", "no:cacheprovider"],
        cwd=str(cwd), env=env, capture_output=True, text=True,
    )
    return proc.returncode, proc.stdout + proc.stderr


def copy_project():
    tmp = Path(tempfile.mkdtemp(prefix="negctl_"))
    dst = tmp / "repo"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"))
    return tmp, dst


def main():
    failures = []

    # 基线：全量测试必须全绿
    base_code, base_out = run_pytest(ROOT, "tests")
    baseline_green = base_code == 0
    print("[基线] 未改动全量测试 -> " + ("全绿 EXIT=0" if baseline_green else "红 EXIT=" + str(base_code)))
    if not baseline_green:
        failures.append("基线未全绿")
        print(base_out[-1500:])

    for name, mutate, node in MUTANTS:
        tmp, dst = copy_project()
        try:
            schema_file = dst / SCHEMA_REL
            schema = json.loads(schema_file.read_text(encoding="utf-8"))
            mutate(schema)
            schema_file.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            code, out = run_pytest(dst, node)
            caught = code != 0
            print("[变异] " + name + " -> " + ("变红 EXIT=" + str(code) + " 已捕获" if caught else "仍然全绿 未捕获"))
            if not caught:
                failures.append(name)
                print(out[-1200:])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    print("")
    if failures:
        print("RESULT: MUTANTS_MISSED " + ", ".join(failures))
        return 1
    print("RESULT: ALL_MUTANTS_CAUGHT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
