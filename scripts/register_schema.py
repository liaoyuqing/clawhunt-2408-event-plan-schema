"""把 Schema 种子条目登记到本地 mock 网关注册表 registry/registry.json。

用法：python scripts/register_schema.py
- 读取 registry/schema_registry.seed.json
- 对每个条目按其 path 重新计算 sha256 前 12 位并与种子比对
- 合并写入 registry/registry.json（同一 schema_id+version 覆盖更新）
- 打印登记结果；校验和不一致则非 0 退出
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "registry" / "schema_registry.seed.json"
TARGET = ROOT / "registry" / "registry.json"


def sha256_12(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def main() -> int:
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    entries = seed.get("entries", [])
    if not entries:
        print("种子文件没有条目", file=sys.stderr)
        return 2

    registry = {"registry_version": seed.get("registry_version", "v1"), "entries": []}
    if TARGET.exists():
        registry = json.loads(TARGET.read_text(encoding="utf-8"))

    by_key = {(e["schema_id"], e["version"]): e for e in registry.get("entries", [])}
    ok = True
    for entry in entries:
        schema_path = ROOT / entry["path"]
        if not schema_path.exists():
            print("缺失 Schema 文件: " + entry["path"], file=sys.stderr)
            return 3
        actual = sha256_12(schema_path)
        expected = entry["checksum_sha256_12"]
        match = actual == expected
        ok = ok and match
        record = dict(entry)
        record["checksum_sha256_12"] = actual
        record["checksum_match"] = match
        by_key[(entry["schema_id"], entry["version"])] = record
        print(
            "登记 " + entry["schema_id"] + " v" + entry["version"]
            + " | path=" + entry["path"]
            + " | sha256_12=" + actual
            + " | 种子比对=" + ("一致" if match else "不一致")
            + " | status=" + entry["status"]
        )

    registry["entries"] = sorted(by_key.values(), key=lambda e: (e["schema_id"], e["version"]))
    TARGET.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写入 " + str(TARGET.relative_to(ROOT)))
    print("REGISTER_OK" if ok else "REGISTER_CHECKSUM_MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
