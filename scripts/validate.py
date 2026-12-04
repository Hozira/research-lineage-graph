"""Check the repository's JSON contracts, or a topic folder supplied on the command line."""

import argparse
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator, SchemaError, ValidationError


ROOT = Path(__file__).resolve().parents[1]
KINDS = ("graph", "marks", "settings")


def read_json(text, source):
    def reject_constant(value):
        raise ValueError(f"invalid JSON number {value}")

    try:
        return json.loads(text, parse_constant=reject_constant)
    except ValueError as error:
        raise ValueError(f"{source}: {error}") from error


def validate(doc, validator, source):
    try:
        validator.validate(doc)
    except ValidationError as error:
        raise ValueError(f"{source} {error.json_path}: {error.message}") from error


def check_references(graph, marks, source):
    parents = {}
    for node in graph["nodes"]:
        node_id = node["id"]
        if node_id in parents:
            raise ValueError(f"{source}: duplicate node id {node_id!r}")
        parents[node_id] = node.get("parent")

    def reference(target, field):
        if target is not None and target not in parents:
            raise ValueError(f"{source}: {field} refers to unknown node {target!r}")

    checked = set()
    for node_id, parent in parents.items():
        reference(parent, f"{node_id}.parent")
    for node_id in parents:
        path = set()
        while node_id is not None and node_id not in checked:
            if node_id in path:
                raise ValueError(f"{source}: parent cycle at {node_id!r}")
            path.add(node_id)
            node_id = parents[node_id]
        checked.update(path)
    reference(graph["meta"].get("active_node_id"), "meta.active_node_id")
    for i, edge in enumerate(graph.get("edges", [])):
        for field in ("source", "target"):
            reference(edge[field], f"edges[{i}].{field}")
    for i, item in enumerate(graph.get("log", [])):
        reference(item.get("node_id"), f"log[{i}].node_id")
    for mark in marks:
        for field in ("node_id", "derive_from", "result_node_id"):
            reference(mark.get(field), f"marks[{mark['id']}].{field}")


def check_topic(folder, validators):
    docs = {}
    for kind in KINDS:
        file = folder / f"{kind}.json"
        if kind == "graph" or file.exists():
            docs[kind] = read_json(file.read_text(encoding="utf-8"), file)
            validate(docs[kind], validators[kind], file)
    check_references(docs["graph"], docs.get("marks", {}).get("marks", []), folder)


def check_skill(validators):
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^```json[ \t]*\n(.*?)^```[ \t]*$", text, re.MULTILINE | re.DOTALL)
    graph = None
    marks_examples, fragments = [], []
    for i, block in enumerate(blocks, 1):
        source = f"SKILL.md JSON block {i}"
        doc = read_json(block, source)
        if not isinstance(doc, dict):
            raise ValueError(f"{source}: expected an object")
        if "nodes" in doc:
            validate(doc, validators["graph"], source)
            check_references(doc, [], source)
            if graph is None:
                graph = doc
        elif "marks" in doc:
            validate(doc, validators["marks"], source)
            marks_examples.append((doc["marks"], source))
        elif "verdicts" in doc:
            validate(doc, validators["settings"], source)
        else:
            fragments.append((doc, source))
    if graph is None or not marks_examples or not fragments:
        raise ValueError("SKILL.md: expected JSON examples for graph, marks and node fields")
    for marks, source in marks_examples:
        check_references(graph, marks, source)
    for fields, source in fragments:
        node = {"id": "example", "title": "Example", "state": "queued", **fields}
        validate({**graph, "nodes": [node]}, validators["graph"], source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", type=Path, nargs="?")
    args = parser.parse_args()
    validators = {}
    for kind in KINDS:
        file = ROOT / "schema" / f"{kind}.schema.json"
        schema = read_json(file.read_text(encoding="utf-8"), file)
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as error:
            raise ValueError(f"{file} {error.json_path}: {error.message}") from error
        validators[kind] = Draft202012Validator(schema)
    if args.topic is not None:
        check_topic(args.topic, validators)
    else:
        examples = ROOT / "examples"
        names = {f"{kind}.json" for kind in KINDS}
        folders = {p.parent for p in examples.rglob("*.json") if p.name in names}
        if not folders:
            raise ValueError("examples/: no topic files found")
        for folder in sorted(folders):
            check_topic(folder, validators)
        check_skill(validators)
    print("JSON contracts and references OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
