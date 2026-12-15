"""Index public mcp-pack releases without checking out or running package code."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

OWNER = "MauricioPerera"
DEST = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*-dot(?:-[a-f0-9]{8})?")
OUTPUT = Path(__file__).resolve().parents[1] / "site/catalog.json"
# Keep the URLs used by the original examples when older builds coexist.
FEATURED = {"time-dot-b3573f3b", "sequentialthinking-dot-94b79d1a",
            "memory-dot", "mcp-knowledge-server-dot", "Unconventional-thinking-dot"}


def github(path, raw=False):
    accept = "application/vnd.github.raw+json" if raw else "application/vnd.github+json"
    data = subprocess.check_output(["gh", "api", "--hostname", "github.com",
                                    "-H", "Accept: " + accept, path])
    return data if raw else json.loads(data)


def candidates():
    page = 1
    while True:
        repos = github(f"users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        for repo in repos:
            if (repo["owner"]["login"] == OWNER and not repo["private"] and
                    not repo["fork"] and not repo["archived"] and DEST.fullmatch(repo["name"])
                    and (repo["description"] or "").startswith("Portable MCP for Dot from ")):
                yield repo["name"]
        if len(repos) < 100:
            break
        page += 1


def latest(name):
    commits = github(f"repos/{OWNER}/{name}/commits?path=manifest.json&per_page=1")
    if commits and commits[0]["commit"]["message"].startswith("Publish verified stdio bundle for "):
        return commits[0]


# Bump when the phrasing rules change to regenerate even unchanged packages.
DESCRIPTION_VERSION = "es-1"


def spanish_description(tools):
    """Summarize capabilities using identifiers and JSON Schema, never upstream prose."""
    count = "1 herramienta" if len(tools) == 1 else f"{len(tools)} herramientas"
    names, words, kinds = set(), set(), set()
    for tool in tools:
        name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", tool["name"]).lower()
        names.add(name)
        words.update(re.findall("[a-z]+", name))
        schema = tool.get("inputSchema") or {}
        for spec in (schema.get("properties") or {}).values():
            if isinstance(spec, dict) and isinstance(spec.get("type"), str):
                kinds.add(spec["type"])

    def join(items):
        return ", ".join(items[:-1]) + " y " + items[-1] if len(items) > 1 else items[0]

    # Require corroborating identifiers for broad capabilities.
    operations = []
    if len(names & {"add", "subtract", "multiply", "divide", "sum", "sqrt", "power"}) >= 2:
        operations.append("operaciones aritméticas")
    if len(names & {"sin", "cos", "tan", "asin", "acos"}) >= 2:
        operations.append("cálculos trigonométricos")
    if len(names & {"mean", "median", "variance", "std_dev", "percentile"}) >= 2:
        operations.append("análisis estadísticos")
    if "matrix" in words and words & {"transpose", "determinant", "inverse", "multiply"}:
        operations.append("operaciones con matrices")
    if operations:
        text = "Realiza " + join(operations)
    elif names & {"convert_timezone", "convert_time_zone", "convert_timezones"}:
        text = "Convierte horarios entre zonas horarias"
    elif "convert_time" in names:
        text = "Convierte horarios"
    elif {"graph", "relations"} <= words and words & {"read", "search"}:
        text = "Consulta entidades y relaciones en un grafo de conocimiento"
    elif "sequentialthinking" in names or {"sequential", "thinking"} <= words:
        text = "Organiza el razonamiento en pasos sucesivos"
    elif words & {"thought", "thoughts"} and "branch" in words:
        text = "Explora alternativas a partir de una idea"
    else:
        verbs = (("search find", "Busca"), ("list", "Enumera"), ("read get", "Consulta"),
                 ("create", "Crea"), ("update", "Actualiza"), ("delete", "Elimina"))
        objects = (("note notes", "notas"), ("file files", "archivos"),
                   ("document documents", "documentos"), ("event events", "eventos"),
                   ("task tasks", "tareas"), ("record records", "registros"),
                   ("message messages", "mensajes"), ("issue issues", "incidencias"))
        matches = []
        for name in names:
            parts = set(re.findall("[a-z]+", name))
            for i, (actions, verb) in enumerate(verbs):
                if parts.intersection(actions.split()):
                    for nouns, noun in objects:
                        if parts.intersection(nouns.split()):
                            matches.append((i, verb + " " + noun))
        if matches:
            text = min(matches)[1]
        else:
            types = [label for keys, label in (("string", "texto"), ("integer number", "números"),
                     ("boolean", "valores lógicos"), ("array", "listas"), ("object", "objetos"))
                     if kinds.intersection(keys.split())]
            text = ("Acepta " + join(types) + " como entrada" if types else
                    "Consulta en Dot las operaciones disponibles y sus parámetros")
    return f"{count} · {text}."


def card(name, commit):
    sha = commit["sha"]
    base = f"repos/{OWNER}/{name}/contents/"
    sums = github(base + "SHA256SUMS?ref=" + sha, True).decode().splitlines()

    def read(path):
        data = github(base + path + "?ref=" + sha, True)
        if hashlib.sha256(data).hexdigest() + "  " + path not in sums:
            raise ValueError(f"{name}: invalid digest for {path}")
        return json.loads(data)

    meta, tools = read("manifest.json"), read("catalog.json")
    source, revision = meta["source"], meta["revision"]
    if not (meta["generator"].startswith("mcp-pack/") and meta["transport"] == "stdio"
            and set(meta["architectures"]) == {"amd64", "arm64"}
            and re.fullmatch(r"https://github.com/[\w.-]+/[\w.-]+", source)
            and re.fullmatch("[0-9a-f]{40}", revision)
            and commit["commit"]["message"].strip() ==
            f"Publish verified stdio bundle for {source} at {revision}" and tools):
        raise ValueError(f"{name}: unexpected package metadata")
    subdir = meta.get("subdir", "")
    title = (subdir or source).split("/")[-1].replace("-", " ").replace("_", " ").title().replace("Mcp ", "MCP ")
    names = [t["name"] for t in tools if re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", t["name"])]
    sample = next((t for t in tools if t["name"] in names and
                   (t.get("annotations") or {}).get("readOnlyHint") is True), tools[0])
    focus = sample["name"] if sample["name"] in names else "una herramienta disponible"
    return dict(slug=name, url=f"https://github.com/{OWNER}/{name}", commit=sha,
                source=source, subdir=subdir, name=title,
                language={"node": "Node.js", "python": "Python", "go": "Go"}[meta.get("adapter", "go")],
                description=spanish_description(tools), descriptionVersion=DESCRIPTION_VERSION,
                task=f"Examina el esquema de {focus}. Usa un HOME temporal vacío y datos ficticios. "
                     "Si es posible, prueba una operación local de solo lectura sin acceder a datos personales, "
                     "servicios externos ni credenciales. Si ninguna es adecuada, limita la prueba al descubrimiento "
                     "y muestra un ejemplo de argumentos sin ejecutarlo.")


def collect(previous):
    cache = {row["slug"]: row for row in previous}
    result = {}
    for name in sorted(set(candidates()), key=lambda n: (n not in FEATURED, n.lower())):
        commit = latest(name)
        if not commit:
            continue
        entry = cache.get(name)
        if (not entry or entry["commit"] != commit["sha"]
                or entry.get("descriptionVersion") != DESCRIPTION_VERSION):
            entry = card(name, commit)
        result.setdefault((entry["source"].lower(), entry["subdir"]), entry)
    return list(result.values())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", default="")
    name = parser.parse_args().wait
    if name:
        if not DEST.fullmatch(name):
            parser.error("Invalid destination")
        for _ in range(40):
            if latest(name):
                break
            time.sleep(30)
        else:
            raise TimeoutError(f"No verified publication yet for {name}")
    rows = collect(json.loads(OUTPUT.read_text(encoding="utf8")) if OUTPUT.exists() else [])
    if not rows:
        raise ValueError("Refusing to replace the catalog with an empty response")
    OUTPUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
    print("Published packages:", ", ".join(row["slug"] for row in rows))


if __name__ == "__main__":
    main()
