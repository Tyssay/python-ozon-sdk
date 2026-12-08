"""Compare two Ozon OpenAPI snapshots for removed or changed operations."""
import argparse
import json
from pathlib import Path

METHODS = ("get", "post", "put", "patch", "delete")

def operations(document):
    result = {}
    for path, path_item in document.get("paths", {}).items():
        for method in METHODS:
            operation = path_item.get(method)
            if operation:
                result[(method.upper(), path)] = {
                    "operationId": operation.get("operationId", ""),
                    "tags": operation.get("tags", []),
                    "deprecated": bool(operation.get("deprecated", False)),
                    "requestBody": operation.get("requestBody", {}),
                    "responses": operation.get("responses", {}),
                }
    return result

def compare(old_path: Path, new_path: Path) -> str:
    old = operations(json.loads(old_path.read_text(encoding="utf-8")))
    new = operations(json.loads(new_path.read_text(encoding="utf-8")))
    lines = []
    for key in sorted(old.keys() - new.keys()):
        lines.append(f"REMOVED {key[0]} {key[1]} ({old[key]['operationId']})")
    for key in sorted(new.keys() - old.keys()):
        lines.append(f"ADDED   {key[0]} {key[1]} ({new[key]['operationId']})")
    for key in sorted(old.keys() & new.keys()):
        if old[key] != new[key]:
            lines.append(f"CHANGED {key[0]} {key[1]} ({old[key]['operationId']} -> {new[key]['operationId']})")
    return "\n".join(lines) if lines else "No operation changes."

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    print(compare(args.old, args.new))

if __name__ == "__main__":
    main()
