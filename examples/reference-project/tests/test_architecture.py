import ast
from pathlib import Path

MODULES = Path(__file__).resolve().parents[1] / "src/reference_app/modules"
FRAMEWORKS = {"fastapi", "starlette", "redis", "pymongo", "bson"}


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def architecture_violations(root: Path = MODULES) -> list[str]:
    problems: list[str] = []
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root)
        module = relative.parts[0]
        layer = path.stem
        for name in _imports(path):
            top = name.split(".")[0]
            if layer in {"domain", "application"} and top in FRAMEWORKS:
                problems.append(f"{relative}: {layer} imports framework/infrastructure '{name}'")
            if layer == "application" and name.startswith(f"reference_app.modules.{module}.adapters"):
                problems.append(f"{relative}: application imports its adapter '{name}'")
            if name.startswith("reference_app.modules."):
                parts = name.split(".")
                if len(parts) > 2 and parts[2] != module:
                    problems.append(f"{relative}: modules import each other via '{name}'")
            if layer in {"domain", "application", "adapters", "http"} and name.endswith(".http") and layer != "http":
                problems.append(f"{relative}: non-HTTP layer imports HTTP adapter '{name}'")
    return problems


def test_reference_modules_obey_architecture_rules():
    violations = architecture_violations()
    assert not violations, "\n".join(violations)


def test_checker_detects_a_deliberate_framework_violation(tmp_path: Path):
    bad = tmp_path / "notes" / "application.py"
    bad.parent.mkdir(parents=True)
    bad.write_text("import fastapi\n", encoding="utf-8")
    violations = architecture_violations(tmp_path)
    assert any("application imports framework" in item for item in violations)


def test_checker_detects_a_deliberate_cross_module_import(tmp_path: Path):
    bad = tmp_path / "comments" / "application.py"
    bad.parent.mkdir(parents=True)
    bad.write_text("from reference_app.modules.notes.domain import Note\n", encoding="utf-8")
    violations = architecture_violations(tmp_path)
    assert any("modules import each other" in item for item in violations)
