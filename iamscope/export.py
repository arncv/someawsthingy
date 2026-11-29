"""Generate deterministic case evidence for GitHub Pages."""

import argparse
import json
from pathlib import Path

from iamscope.model import Comparison
from iamscope.workbench import compare


def catalog(fixtures: Path) -> dict:
    cases = []
    for path in sorted(fixtures.glob("*.json")):
        fixture = json.loads(path.read_text())
        result = compare(Comparison.model_validate(fixture["input"]))
        for version in ("before", "after"):
            actual = [row[version]["decision"] for row in result["requests"]]
            if actual != fixture["expected"][version]:
                raise ValueError(f"{path}: {version} decisions differ from the research record")
        cases.append({key: fixture[key] for key in ("id", "title", "study", "provenance", "input")}
                     | {"result": result})
    if not cases:
        raise ValueError(f"No JSON fixtures found in {fixtures}")
    return {"schema_version": 1, "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("fixtures"))
    parser.add_argument("--output", type=Path, default=Path("frontend/public/cases.json"))
    args = parser.parse_args()
    content = json.dumps(catalog(args.fixtures), indent=2, sort_keys=True) + "\n"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(content)


if __name__ == "__main__":
    main()
