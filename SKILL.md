---
name: research-lineage-graph
description: Keep a live bubble map of a research topic's explored directions (queued / running / blocked / done / rejected, with verdicts, verification evidence and evidence links) in graph.json, and each round scan marks.json for the user's open marks (iterate, expand, need evidence, ask, reject, new direction), do them, and close them with a reply. Use when running a multi-branch research topic (factor variants, model sweeps, hypothesis trees) that the user wants to watch and steer, or when the user asks to start, update or migrate an exploration map.
---

# Research lineage graph

A topic folder holds `graph.json`, `marks.json`, and optional `settings.json`. Open it in `viewer/index.html` (a single static page).

| File | Who writes what | Read by |
|---|---|---|
| `graph.json` | **agent only** | viewer (polls every 2 s) |
| `marks.json` | viewer: creates marks, edits or deletes its own **open** marks · agent: closes marks (`status`, `reply`, `result_node_id`, `done_at`) | both |
| `settings.json` | **viewer only** (the user's settings dialog) | agent, every round |

The user does not send you messages through the page. They **mark** nodes; you find the marks by reading the file.

Schemas: [schema/graph.schema.json](schema/graph.schema.json), [schema/marks.schema.json](schema/marks.schema.json), [schema/settings.schema.json](schema/settings.schema.json). Examples: [examples/](examples/).

## Model

- **state** (lifecycle): `queued` → `running` → `done` | `rejected`; `blocked` when you need the user to decide. `done`/`rejected` may be reopened to `queued`.
- **verdict** (outcome, only when `done`): a key of the verdict vocabulary. The vocabulary is, in order of precedence and each replacing the whole set: `settings.json` `verdicts` (the user's, edited in the page's settings dialog), then `graph.json` `verdicts` (yours, if you need one before the user sets any), then the defaults `pass`, `promising`, `fail`, `inconclusive`, `limited`. Each entry is `{label, color, hint?}`; **use only keys that exist, and when an entry has a `hint`, that is the user's rule for when to use it — follow it.** Keys are stable ids: the user may rename a label without changing its key. Never write `settings.json`.
- `rejected` = decided not to pursue (reason in `conclusion`). `fail` = pursued, did not hold. Keep them apart.
- `kind: "stage"` marks a round on the main line; everything else is a `branch`. `parent` gives the tree; `edges[]` holds follow-up links across rounds.
- Bubbles show `label` (≤3 short lines) or `title`, plus `tag` (e.g. `n=131`, `IC 0.041`). Keep both short.

## Iterations (rounds)

Iterating is selective: only the directions worth carrying forward go into the next round, chosen by you or marked by the user with `iterate`.

Each round is a `stage` node (G0 → G1 → G2 …); the directions tried in that round are its branches. A direction carried into the next round gets a **new** branch under the new stage plus a follow-up edge from the old one:

```
G1 (stage) ── G1-rr25 (branch, fail)
   │              ┊ follow-up
G2 (stage) ── G2-rr25 (branch, promising)   parent: G2, edges: [{source: G1-rr25, target: G2-rr25}]
   │                          ┊ follow-up
G3B (stage)  ◀┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┘   a later stage built on a branch's result also gets a follow-up edge
```

Inheritance defaults to the edge it came from: a new direction made from node X inherits from X unless told otherwise.

The viewer lays rounds out left to right with each round's branches fanned around it; clicking a bubble lights up everything it inherits from (parents and follow-ups, transitively) plus what it directly derives, and dims the rest.

## Start a topic

Read the existing files first. Create only missing files. For a new graph, replace the example title, question and direction with the user's wording, in their language. Set `updated_at` to the current time with its UTC offset.

```json
{
  "schema_version": 1,
  "meta": {
    "title": "Topic title", "question": "Research question",
    "updated_at": "2026-12-03T09:00:00+08:00", "active_node_id": null, "focus": null
  },
  "nodes": [
    {"id": "G0", "parent": null, "kind": "stage", "title": "First round", "state": "queued"},
    {"id": "G0-1", "parent": "G0", "kind": "branch", "title": "First direction to explore", "state": "queued"}
  ],
  "edges": [], "log": []
}
```

Initial `marks.json`

```json
{"schema_version": 1, "marks": []}
```

The following node fragment illustrates field shapes. Add actual values and links as results become available.

```json
{
  "facts": [["Metric", "Value"]],
  "checks": [{"title": "Check", "metrics": [["Sample size", "—"]], "text": "What was checked"}],
  "tables": [{"title": "Results", "columns": ["Group", "Value"], "rows": [["A", null]]}],
  "evidence": [{"path": "runs/example/result.csv", "label": "Result file"}]
}
```

`facts` and `checks[].metrics` are arrays of two-string pairs. Use `"—"` for a missing display value. Each table needs a title, column names and rows of string, number or null cells. Each evidence link needs a real `path` or `url`. Include an optional `sha256` only when it was computed from that file.

## When to write graph.json

Write on state transitions, not on every tool call:

1. **Topic start**: tell the user the folder path to open. Update existing nodes by their stable `id`.
2. **Before starting a direction**: add the node (`queued`), or move it to `running` with `started_at`; set `meta.active_node_id` and a one-line `meta.focus` (the question you are answering now).
3. **Long runs**: update `progress_note` occasionally (e.g. "fold 5 / 8") so the page shows life.
4. **Result in hand**: `done` + `verdict` + `conclusion` + `facts` + `checks` + `evidence`.
   - `checks` is your verification evidence, in whatever shape the check needs: any number of checks, each with any number of `metrics` pairs, free `text` (line breaks kept), and its own `evidence` links. Do not pad to a fixed set of fields.
   - `evidence` links use a path relative to the topic folder or an http(s)/file URL, with optional `label`, `sha256` and `note`.
   - A `pass` or `promising` verdict needs at least one evidence link; without one the verdict is not earned yet.
5. **Dropping a direction**: `rejected` with the reason.
6. **Need the user**: `blocked` with the question in `progress_note`.

After each transition, point `meta.active_node_id` and `meta.focus` at the current running direction. Set both to `null` when none is running. On every graph write, advance `meta.updated_at` and append a short `log[]` entry (keep ~50).

## Scanning marks (each round)

At each checkpoint (start of a round, end of a step, before ending your turn) re-read `settings.json` (the vocabulary may have changed), then read `marks.json` and take every mark with `"status": "open"`:

| kind | Do |
|---|---|
| `iterate` | carry `node_id` into the next round: a new `queued` branch under the next (or a new) stage, follow-up edge from `derive_from` (= `node_id`); `title`/`text` say what to change |
| `add_node` | new `queued` branch under `node_id`, `created_by: "user"`; follow-up edge from `derive_from` when it differs from `node_id` |
| `expand` | propose child directions of `node_id` as `queued` nodes |
| `need_evidence` | add the evidence or checks to the node, or explain why it cannot exist |
| `ask` | answer in `reply` |
| `reject` | if the node is running, finish the current step first, then mark it `rejected` |

Before creating nodes for `add_node`, `iterate` or `expand`, check the graph for the result of this mark. Reuse stable node IDs on retry. Save the graph first. Then **re-read `marks.json`** and, if the mark is still open, set only its `status` (`done` or `declined`), `reply`, `result_node_id` (when there is a result node) and `done_at`. Preserve all other marks and fields. Ask the user about marks that conflict with an agreed protocol.

## Writing JSON safely

- Write UTF-8 with a standard JSON serializer (in Python, `json.dumps(doc, ensure_ascii=False, allow_nan=False)`). JSON excludes comments, trailing commas, NaN and Infinity.
- For both `graph.json` and `marks.json`, write a temporary file in the same directory and rename it over the target when supported. This workflow assumes one page and one turn-based agent. Re-reading before a write reduces the chance of overwriting a recent edit.
- Keep large tables out: link the file in `evidence` and put only the numbers that decide the verdict in `facts` and `checks`.
- When the repository is available, run `python scripts/validate.py path/to/topic` from its root to check a topic's files and node references.

## Viewer

- Chrome / Edge: "打开研究文件夹" grants read/write once; after a reload, one click on "恢复连接".
- Other browsers, or `?src=path/graph.json` over http: read-only, auto-refresh; marks are copied as text for the user to paste.
- "导出快照" saves a self-contained HTML with the data embedded. "⚙ 设置" edits the verdict vocabulary (name, colour, rule) and the theme; the ☾/☀ button switches light / dark.
- The side panel shows, in order: conclusion and key numbers, open marks, evidence links, then folded "验证记录" (checks + tables), "研究设定" (question / description / scope), "继承与派生" and mark history. Write `conclusion` and `facts` so they stand on their own: they are what the user sees first.
