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
DESCRIPTION_VERSION = "es-3"

# Independent vocabularies: an action can be combined with any compatible object.
ACTIONS = (
    ("convert conversion transform convertir", "Convierte"),
    ("translate translation traducir", "Traduce"),
    ("search find lookup buscar", "Busca"), ("list enumerate listar", "Enumera"),
    ("read get fetch consultar leer", "Consulta"), ("create insert crear", "Crea"),
    ("update edit modify actualizar", "Actualiza"), ("delete remove eliminar", "Elimina"),
    ("extract extraer", "Extrae"), ("summarize resumir", "Resume"),
    ("validate verify validar", "Valida"), ("resize redimensionar", "Redimensiona"),
    ("compare comparison comparar diff difference differences diferencias", "Compara"), ("export exportar", "Exporta"),
    ("import importar", "Importa"), ("generate generar", "Genera"),
)
OBJECTS = (
    ("note notes nota notas", "notas"), ("file files archivo archivos", "archivos"),
    ("document documents documento documentos", "documentos"),
    ("event events evento eventos", "eventos"), ("task tasks tarea tareas", "tareas"),
    ("record records registro registros", "registros"), ("message messages mensaje mensajes", "mensajes"),
    ("issue issues", "incidencias"), ("image images imagen imagenes", "imágenes"),
    ("text texto", "texto"), ("audio", "audio"), ("video videos", "vídeos"),
    ("currency currencies divisa divisas", "divisas"), ("unit units unidad unidades", "unidades"),
    ("format formats formato formatos", "formatos"), ("contact contacts", "contactos"),
    ("time hora horario", "horarios"), ("date dates fecha fechas", "fechas"),
    ("language languages idioma idiomas", "idiomas"), ("link links url urls", "enlaces"),
)
DIMENSIONS = (
    ("length distance longitud distancia", "longitud"), ("weight peso", "peso"),
    ("mass masa", "masa"), ("temperature temperatura", "temperatura"),
    ("speed velocity velocidad", "velocidad"), ("area superficie", "superficie"),
    ("volume volumen", "volumen"), ("energy energia", "energía"),
    ("pressure presion", "presión"), ("duration duracion", "duración"),
    ("angle angulo", "ángulo"), ("power potencia", "potencia"),
)


def tokens(identifier):
    identifier = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", identifier)
    identifier = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", identifier)
    return re.findall("[a-z]+", identifier.lower())


def labels(parts, vocabulary):
    return [label for aliases, label in vocabulary if parts.intersection(aliases.split())]


def join(items):
    if len(items) == 1:
        return items[0]
    conjunction = " e " if items[-1].startswith(("i", "hi")) else " y "
    return ", ".join(items[:-1]) + conjunction + items[-1]


def paired_concepts(fields):
    """Match the same concept in distinct source and destination fields."""
    origins = {"from", "source", "input", "origen"}
    targets = {"to", "target", "output", "destino"}
    left, right = set(), set()
    for field in fields:
        if field & origins and not field & targets:
            left.update(field - origins)
        if field & targets and not field & origins:
            right.update(field - targets)
    return left & right


def enum_dimensions(props):
    terms = set()
    for key, spec in props.items():
        if not set(tokens(key)) & {"dimension", "quantity", "category", "magnitud"}:
            continue
        values = spec.get("enum") if isinstance(spec, dict) else None
        if isinstance(values, list):
            terms.update(t for value in values if isinstance(value, str) for t in tokens(value))
    return labels(terms, DIMENSIONS)


def comparison_objects(props):
    """Find two matching operands, ignoring unrelated string options."""
    sides = (("a", "b"), ("left", "right"), ("old", "new"), ("before", "after"),
             ("first", "second"), ("original", "modified"), ("source", "target"))
    fields = [(set(tokens(key)), spec.get("type")) for key, spec in props.items()
              if isinstance(spec, dict)]
    for left, right in sides:
        for parts, kind in fields:
            if left not in parts or right in parts:
                continue
            common = parts - {left}
            if (common | {right}, kind) not in fields:
                continue
            objects = labels(common, OBJECTS)
            if objects == ["texto"] or (not objects and common & {"string", "str", "content"}):
                return ["dos textos"] if kind == "string" else []
            return objects
    return []


def purpose(tools):
    """Infer action and object within each tool, then rank by independent support."""
    groups = {}
    for tool in tools:
        parts = set(tokens(tool["name"]))
        props = (tool.get("inputSchema") or {}).get("properties") or {}
        fields = [set(tokens(key)) for key in props]
        actions = labels(parts, ACTIONS)
        if "Compara" in actions and "Consulta" in actions:
            actions.remove("Consulta")
        pair = paired_concepts(fields)
        if not actions and pair & {"unit", "unidad", "currency", "divisa", "timezone"}:
            if any(f & {"value", "amount", "time", "valor", "cantidad"} for f in fields):
                actions = ["Convierte"]
        if len(actions) != 1:
            continue
        verb = actions[0]
        objects = labels(parts, OBJECTS)
        if verb == "Compara" and (not objects or objects == ["texto"]):
            objects = comparison_objects(props) or objects
        if not objects:
            objects = labels(pair, OBJECTS)
        if not objects:
            ids = set().union(*(f for f in fields if "id" in f))
            objects = labels(ids, OBJECTS)
        family = ""
        if verb == "Convierte":
            dimensions = labels(parts, DIMENSIONS)
            if pair & {"timezone"} or parts & {"timezone", "timezones"} or {"time", "zone"} <= parts:
                objects = ["horarios entre zonas horarias"]
            elif dimensions and (not objects or objects == ["unidades"]):
                family, objects = "unidades de ", dimensions
            elif "unidades" in objects:
                dimensions = enum_dimensions(props)
                if dimensions:
                    family, objects = "unidades de ", dimensions
        if not objects:
            continue
        support, nouns = groups.setdefault((verb, family), (set(), set()))
        support.add(tool["name"])
        nouns.update(objects)

    if not groups:
        return None
    order = [label for _, label in ACTIONS]
    verb, family = min(groups, key=lambda key: (-len(groups[key][0]), order.index(key[0]), key[1]))
    nouns = groups[verb, family][1]
    ordered = [label for _, label in DIMENSIONS if label in nouns] if family else sorted(nouns)
    return verb + " " + family + join(ordered[:4])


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
    elif {"graph", "relations"} <= words and words & {"read", "search"}:
        text = "Consulta entidades y relaciones en un grafo de conocimiento"
    elif "sequentialthinking" in names or {"sequential", "thinking"} <= words:
        text = "Organiza el razonamiento en pasos sucesivos"
    elif words & {"thought", "thoughts"} and "branch" in words:
        text = "Explora alternativas a partir de una idea"
    else:
        text = purpose(tools)
        if not text:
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
