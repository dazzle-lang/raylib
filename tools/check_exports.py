"""Checks that the binding's root exports every name of `core` a program is meant to reach.

    python3 tools/check_exports.py

`core`'s `pub` names are a program's, `rl::Window`, once the root's `dazzle.toml` lists them in
`core`'s `export`; those in INTERNAL are `pub` only so that `gl`, the binding's other module,
reaches them, and no program does. A name in neither, or an export `core` does not have, is
an error: a new function would otherwise be no program's without a word.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# `pub` in `core` for `gl` alone: shared state, checks and conversions.
INTERNAL = {
    "GL_ACTIVE_BATCH", "GL_PUSHED", "SHADER_IN_USE", "attrib_of", "bytes_of", "copied", "count",
    "gl_popping", "gl_pushing", "gpu_alive", "gpu_generation", "matrices_to_c", "matrix_from_c", "matrix_to_c",
    "pixels", "texture_sized", "uniform_count", "uniform_of", "window",
}

declared = set()
for f in sorted((ROOT / "core" / "src").glob("*.dz")):
    if f.name.endswith("_test.dz"):
        continue
    text = f.read_text(encoding="utf-8")
    declared.update(re.findall(
        r"(?m)^pub (?:fn|struct|enum|trait|const|union|static|view struct) (\w+)", text))

manifest = (ROOT / "dazzle.toml").read_text(encoding="utf-8")
block = re.search(r'core\s*=\s*\{[^}]*?export\s*=\s*\[(.*?)\]', manifest, re.S)
exported = set(re.findall(r'"(\w+)"', block.group(1))) if block else set()

missing = sorted(declared - exported - INTERNAL)
unknown = sorted(exported - declared)
leaked = sorted(exported & INTERNAL)
for name in missing:
    print(f"core's `{name}` is pub but not exported: add it to dazzle.toml, or to INTERNAL here")
for name in unknown:
    print(f"dazzle.toml exports `{name}`, which core does not have")
for name in leaked:
    print(f"dazzle.toml exports `{name}`, which is core's own (INTERNAL)")
if missing or unknown or leaked:
    sys.exit(1)
print(f"{len(exported)} names exported, {len(INTERNAL)} kept for gl")
