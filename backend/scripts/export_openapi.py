"""Write the API specification FastAPI generates to docs/openapi.yaml.

This is the Swagger YAML for Jira task TEAM012-63. Run it after changing any endpoint:

    python -m scripts.export_openapi
"""

from pathlib import Path

import yaml

from app.main import create_app

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "openapi.yaml"


def render_spec() -> str:
    return yaml.safe_dump(create_app().openapi(), sort_keys=False, allow_unicode=True)


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_spec(), encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
