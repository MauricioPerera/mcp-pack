"""Build both distributable ZIPs from the repo skill. Only ship allowlisted files."""
import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "procesar-datos"
SKILL = ROOT / ".agents" / "skills" / NAME
# Each entry point can bootstrap independently, from one audited script.
ENTRY_POINTS = ("calculos-recurrentes", "procesar-archivo")
OUTPUT = ROOT / "integrations"


def archive(files):
    # Stored entries with fixed timestamps also match across Python and zlib versions.
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as package:
        for name, path in sorted(files.items()):
            if not path.is_file() or path.is_symlink():
                raise ValueError(f"Missing or linked resource: {path}")
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            package.writestr(entry, path.read_bytes())
    return buffer.getvalue()


def packages():
    files = {f"{NAME}/{name}": SKILL / name for name in
             ("SKILL.md", "agents/openai.yaml", "scripts/prepare.sh")}
    skill_files = dict(files)
    skill_files[f"{NAME}/LICENSE"] = ROOT / "LICENSE"
    yield OUTPUT / f"{NAME}.zip", archive(skill_files)
    manifest = OUTPUT / "plugin.json"
    if json.loads(manifest.read_bytes())["name"] != "mcp-pack":
        raise ValueError("Plugin name differs from its archive directory")
    plugin = {f"mcp-pack/skills/{name}": path for name, path in files.items()}
    for entry in ENTRY_POINTS:
        for resource in ("SKILL.md", "agents/openai.yaml", "references/continuar.md"):
            plugin[f"mcp-pack/skills/{entry}/{resource}"] = SKILL.parent / entry / resource
        plugin[f"mcp-pack/skills/{entry}/scripts/prepare.sh"] = SKILL / "scripts/prepare.sh"
    # Attachment-only discovery leads to procesar-archivo, which owns the workflow.
    for route in ("csv-adjunto-sin-texto", "varios-csv-sin-texto"):
        for resource in ("SKILL.md", "agents/openai.yaml"):
            plugin[f"mcp-pack/skills/{route}/{resource}"] = SKILL.parent / route / resource
    plugin["mcp-pack/LICENSE"] = ROOT / "LICENSE"
    plugin["mcp-pack/plugin.json"] = manifest
    plugin["mcp-pack/mcp.json"] = OUTPUT / "mcp.json"
    plugin["mcp-pack/assets/mark.svg"] = OUTPUT / "assets" / "mark.svg"
    yield OUTPUT / "mcp-pack.zip", archive(plugin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if a published ZIP has drifted")
    options = parser.parse_args()
    for path, expected in packages():
        if options.check:
            if not path.is_file() or path.read_bytes() != expected:
                raise SystemExit(f"Run python3 automation/skill.py to refresh {path.name}")
        else:
            path.write_bytes(expected)
        print(path.name, len(expected), "bytes")


if __name__ == "__main__":
    main()
