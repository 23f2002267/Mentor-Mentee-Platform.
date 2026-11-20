"""docs/openapi.yaml must match the real API, and document every error the API returns (V-21)."""

import re
from pathlib import Path

from app.main import create_app
from scripts.export_openapi import OUTPUT, render_spec

APP_DIR = Path(__file__).resolve().parent.parent / "app"
RAISED = re.compile(r'AppError\(\s*(\d{3}),\s*"([A-Z_]+)"')


def test_openapi_yaml_is_up_to_date():
    assert OUTPUT.exists(), "docs/openapi.yaml is missing. Run: python -m scripts.export_openapi"
    assert OUTPUT.read_text(encoding="utf-8") == render_spec(), (
        "docs/openapi.yaml is out of date. Run: python -m scripts.export_openapi"
    )


def _documented() -> dict[tuple[int, str], list[str]]:
    """(status, code) -> the operations that document it."""
    found: dict[tuple[int, str], list[str]] = {}
    for path, operations in create_app().openapi()["paths"].items():
        for method, operation in operations.items():
            for status, response in operation["responses"].items():
                for code in re.findall(r"`([A-Z_]+)`", response["description"]):
                    found.setdefault((int(status), code), []).append(f"{method.upper()} {path}")
    return found


def _source() -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path in APP_DIR.rglob("*.py"))


def test_errors_use_the_apps_shape_not_fastapis():
    spec = create_app().openapi()
    assert "HTTPValidationError" not in spec["components"]["schemas"]
    for operations in spec["paths"].values():
        for operation in operations.values():
            for status, response in operation["responses"].items():
                if int(status) >= 400:
                    assert response["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ErrorOut"}


def test_every_raised_error_code_is_documented_with_its_status():
    documented = _documented()
    missing = sorted({(int(s), c) for s, c in RAISED.findall(_source())} - documented.keys())
    assert not missing, f"Add these to a route's openapi_extra=errors(...): {missing}"


def test_every_documented_error_code_exists():
    source = _source()
    unknown = sorted({code for _, code in _documented()} - set(re.findall(r'"([A-Z_]+)"', source)))
    assert not unknown, f"Documented but never raised: {unknown}"


def test_a_protected_endpoint_documents_login_and_role_errors():
    responses = create_app().openapi()["paths"]["/api/sessions"]["post"]["responses"]
    assert set(responses) == {"201", "401", "403", "404", "409", "413", "422", "500"}
    assert "`ACCOUNT_NOT_VERIFIED`" in responses["403"]["description"] and "`FORBIDDEN`" in responses["403"]["description"]
    assert "`SESSION_IN_PAST`" in responses["422"]["description"] and "`VALIDATION_ERROR`" in responses["422"]["description"]
