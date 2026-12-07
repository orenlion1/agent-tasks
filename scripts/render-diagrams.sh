#!/usr/bin/env bash
# Render each README diagram in light and dark palettes, plus an adaptive SVG.
# Modeled on skill-sync and investigation-skills' render scripts, so the four repositories
# share one diagram house style.
set -euo pipefail

repository_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
resolver="$repository_root/skills/workflow-artifact-naming/scripts/resolve_artifact_names.py"

command -v dot >/dev/null || { printf 'Graphviz dot is required.\n' >&2; exit 1; }
command -v python3 >/dev/null || { printf 'Python 3.8+ is required.\n' >&2; exit 1; }

resolve_path() {
  python3 "$resolver" --repository-root "$repository_root" \
    --slug "$name" --type DIAGRAM --destination docs/diagrams "$@" \
    | python3 -c 'import json, sys; print(json.load(sys.stdin)["absolute_path"])'
}

refuse_symlink() {
  [[ ! -L "$1" ]] || { printf 'Refusing symlink: %s\n' "${1#"$repository_root/"}" >&2; exit 1; }
}

# Each source is written in the light palette. The dark rendition swaps every light colour for
# its counterpart below, so both renditions share one layout; an unmapped colour fails the
# render. Greys follow GitHub Primer; blue (agent-tasks) and bluish green (agent-skills) are
# Okabe-Ito, as in the sibling repositories.
dark_palette='{
  "#ffffff": "#0d1117", "#1f2328": "#e6edf3", "#57606a": "#9198a1",
  "#8c959f": "#6e7681", "#f6f8fa": "#161b22", "#eaeef2": "#262c36",
  "#0072b2": "#56b4e9", "#0b4f8a": "#8cc8f0", "#e6f1fa": "#0f2537",
  "#009e73": "#2fbf8f", "#006b4f": "#7fdcbc", "#e3f4ee": "#0b2a21"
}'

themed_source() {
  python3 - "$1" "$2" "$dark_palette" <<'PY'
import json
import re
import sys

source = open(sys.argv[1], encoding="utf-8").read()
if sys.argv[2] == "dark":
    palette = json.loads(sys.argv[3])
    colour = re.compile(r"#[0-9A-Fa-f]{6}\b")
    unknown = sorted({match.lower() for match in colour.findall(source)} - set(palette))
    if unknown:
        raise SystemExit("No dark colour for: " + ", ".join(unknown))
    source = colour.sub(lambda match: palette[match.group(0).lower()], source)
sys.stdout.write(source)
PY
}

if [[ "$#" -eq 0 ]]; then
  set -- how-a-task-flows delivery-routing external-docs-publication push-and-merge
fi

for name in "$@"; do
  source_path="$(resolve_path --extension dot)"
  refuse_symlink "$source_path"
  test -f "$source_path" || { printf 'Missing diagram source: %s\n' "$source_path" >&2; exit 1; }

  for theme in light dark; do
    for format in svg png; do
      output_path="$(resolve_path --suffix "$theme" --extension "$format")"
      refuse_symlink "$output_path"
      themed_source "$source_path" "$theme" | dot -Gdpi=144 -T"$format" -o "$output_path"
      printf 'Rendered %s\n' "${output_path#"$repository_root/"}"
    done
  done

  adaptive_path="$(resolve_path --extension svg)"
  refuse_symlink "$adaptive_path"
  python3 - "$(resolve_path --suffix light --extension svg)" \
    "$(resolve_path --suffix dark --extension svg)" "$adaptive_path" <<'PY'
import sys
import xml.etree.ElementTree as ET

namespace = "http://www.w3.org/2000/svg"
ET.register_namespace("", namespace)
light = ET.parse(sys.argv[1])
dark = ET.parse(sys.argv[2])
light_elements, dark_elements = list(light.getroot().iter()), list(dark.getroot().iter())
if len(light_elements) != len(dark_elements):
    raise SystemExit("Light and dark SVG structures differ")
colors = {}
for left, right in zip(light_elements, dark_elements):
    if left.tag != right.tag or left.text != right.text or left.attrib.keys() != right.attrib.keys():
        raise SystemExit("Light and dark SVG content differs")
    for attribute, value in left.attrib.items():
        replacement = right.attrib[attribute]
        if value == replacement:
            continue
        if attribute not in ("fill", "stroke") or not value.startswith("#") or not replacement.startswith("#"):
            raise SystemExit("Light and dark SVG geometry differs")
        key = (attribute, value)
        if key in colors and colors[key] != replacement:
            raise SystemExit("Conflicting dark palette mapping")
        colors[key] = replacement

style = ET.Element(f"{{{namespace}}}style")
rules = [f'  [{attribute}="{value}"] {{ {attribute}: {replacement}; }}'
         for (attribute, value), replacement in sorted(colors.items())]
style.text = "\n@media (prefers-color-scheme: dark) {\n" + "\n".join(rules) + "\n}\n"
light.getroot().insert(0, style)
light.write(sys.argv[3], encoding="utf-8", xml_declaration=True)
PY
  printf 'Rendered %s\n' "${adaptive_path#"$repository_root/"}"
done
