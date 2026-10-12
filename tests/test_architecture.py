"""docs/architecture.md#layers, enforced: every unit is in the layer table, and imports point to lower layers."""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "architecture.md"
SRC = ROOT / "src"
BEGIN, END = "<!-- layers:begin -->", "<!-- layers:end -->"


def table_rows() -> list[tuple[int, str]]:
    """(layer, unit) for every unit named in the table between the markers."""
    text = DOC.read_text(encoding="utf-8")
    if BEGIN not in text or END not in text:
        return []
    rows = []
    for line in text[text.index(BEGIN) + len(BEGIN) : text.index(END)].splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0].isdigit():
            rows += [(int(cells[0]), unit) for unit in re.findall(r"`([\w.]+)`", cells[1])]
    return rows


def modules() -> dict[str, Path]:
    """Every module under src/reap by dotted name. A package is its __init__.py."""
    found = {}
    for path in sorted((SRC / "reap").rglob("*.py")):
        parts = list(path.relative_to(SRC).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        found[".".join(parts)] = path
    return found


def unit_of(module: str) -> str:
    """`reap.config.merge` -> `reap.config`; `reap.errors` -> `reap.errors`; `reap` -> `reap`."""
    return ".".join(module.split(".")[:2])


def imports(module: str, path: Path, known: set[str]) -> list[tuple[int, str]]:
    """(line, imported module) for every import of reap code in one file, including imports inside functions."""
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = package.split(".")
                base = ".".join(parts[: len(parts) - node.level + 1] + ([node.module] if node.module else []))
            # `from reap import cli` imports the module reap.cli; `from reap import __version__` imports from reap.
            names = [f"{base}.{alias.name}" if f"{base}.{alias.name}" in known else base for alias in node.names]
        else:
            continue
        found += [(node.lineno, name) for name in names if name == "reap" or name.startswith("reap.")]
    return found


def test_the_layer_table_is_readable():
    units = [unit for _layer, unit in table_rows()]
    assert units, f"no layer table between {BEGIN} and {END} in {DOC}"
    assert sorted(u for u in set(units) if units.count(u) > 1) == [], "units listed twice"
    not_units = [u for u in units if u != "reap" and not re.fullmatch(r"reap\.\w+", u)]
    assert not_units == [], "a unit is `reap`, a package or a top-level module, such as `reap.config`"


def test_every_unit_is_in_the_layer_table():
    layers = {unit: layer for layer, unit in table_rows()}
    missing = sorted({unit_of(module) for module in modules()} - set(layers))
    assert missing == [], f"add these to the layer table in docs/architecture.md: {missing}"


def test_imports_only_point_to_lower_layers():
    layers = {unit: layer for layer, unit in table_rows()}
    found = modules()
    wrong = []
    for module, path in found.items():
        unit = unit_of(module)
        if unit not in layers:
            continue  # test_every_unit_is_in_the_layer_table reports it
        for line, name in imports(module, path, set(found)):
            target = unit_of(name)
            if target == unit:
                continue
            if target not in layers or layers[target] >= layers[unit]:
                wrong.append(
                    f"{path.relative_to(ROOT)}:{line}: {unit} (layer {layers[unit]}) imports {target} (layer {layers.get(target, 'none')})"
                )
    assert wrong == [], "imports must point to a lower layer (docs/architecture.md#layers):\n" + "\n".join(wrong)
