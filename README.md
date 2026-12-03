# research-lineage-graph

**Live Research Exploration Graph & Agent Skill for Coding Agents (Claude Code / Codex / Cursor / Pi)**

**中文** · [English](#english) · [Live Demo (在线预览)](https://hozira.github.io/research-lineage-graph/viewer/?src=../examples/demo-reversal/graph.json)

> 一个用于 **Claude Code / Codex / Cursor / Pi 等 Coding Agent 的开源 Agent Skill**：在执行研究与探索任务时，实时可视化当前的探索方向、运行状态、已验证结论与被否决分支，并支持直接在图上打标记引导下一轮迭代（Human-in-the-loop）。

![research-lineage-graph live exploration graph demo for coding agents](./docs/preview.png)

研究课题的「探索演化图谱」：coding agent 一边做研究一边更新这张球状图，你在图上给节点做标记，agent 每一轮扫描标记、处理完再写回回复。

- **零安装**：一个静态 HTML 页面加两个 JSON 文件，不需要 server，也不需要 Python 或 Node。
- **实时追踪探索方向**：页面每 2 秒读一次 `graph.json`，实时显示 agent 正在回答哪个问题、哪些方向正在跑（`running`）、哪些排队中（`queued`）、哪些通过、哪些被否决。
- **标记，而不是发消息**：点一个球，可以标记「下一轮继续」「展开方向」「补证据」「提问」「否决」，也可以加新方向。标记写进 `marks.json`；agent 下一轮扫描到 `status: open` 的标记，处理后把 `reply` 和 `status: done` 写回同一条标记。
- **按轮迭代与谱系回溯**：每一轮是主干上的一个 stage，这一轮的方向散开在它周围。迭代是选择性的，只把值得继续的方向带进下一轮。点一个球，会亮出它跨轮的继承链，其余节点变暗。
- **证据优先**：每个节点都带结论、关键数字、验证记录（长度不限，由 agent 自己填）和证据超链接（可附 sha256）。
- **可自定义判定标准**：在「⚙ 设置」里新增、改名、改颜色、删除结论分类，还能给每个分类写判定标准，agent 会照着打结论。颜色按浅色 / 深色主题自动调整明度。

## 原理

```
 agent ──写──▶ graph.json ──轮询──▶ viewer/index.html
 agent ◀─扫描/关闭── marks.json ◀──新建/编辑 open 标记── 页面
```

`graph.json` 只有 agent 写，`settings.json` 只有页面写（agent 每轮读）。`marks.json` 两边都写，但字段分开：页面只新建标记，或编辑、删除还在 open 状态的标记；agent 只改 `status`、`reply`、`result_node_id`、`done_at`。双方写之前都先重新读一次文件。agent 已经关掉的标记，页面不会再改。

## 上手

1. 把 [SKILL.md](SKILL.md) 交给你的 agent（作为 skill，或者贴进它的指令里）。
2. 让它为你的课题建一张图谱。它会在一个文件夹里创建 `graph.json` 和 `marks.json`。
3. 用 Chrome 或 Edge 打开 `viewer/index.html`，点「打开研究文件夹」，选中那个文件夹，允许读写。

不接 agent 也能先看效果：直接打开 [在线 Demo](https://hozira.github.io/research-lineage-graph/viewer/?src=../examples/demo-reversal/graph.json)，或用任意静态 server（比如 `npx serve`）托管本仓库，打开 `viewer/index.html?src=../examples/demo-reversal/graph.json`。

| 浏览器 | 模式 |
|---|---|
| Chrome、Edge（桌面版） | 通过 File System Access API 读写 |
| Firefox、Safari | 只读（打开或拖入 JSON 文件）；标记会复制成文本，粘贴给 agent |
| 任意浏览器，经 http 加 `?src=` | 只读，自动刷新 |

「导出快照」会生成一个内嵌数据的独立 HTML。☾ / ☀ 按钮切换浅色 / 深色，默认跟随系统。通过 URL 查看时，浏览器按图谱地址保存自定义设置。「恢复源设置」会重新采用课题当前的设置。拖入文件或打开快照时，修改仅对本次查看生效，可下载 `settings.json` 保留。

## 数据

开发校验使用 Python 和 `jsonschema` 4.x。在仓库根目录运行 `python scripts/validate.py` 检查 Schema、示例和 Skill 中的 JSON；加上课题目录参数即可检查自己的文件。

- [schema/graph.schema.json](schema/graph.schema.json)：节点有两个维度。
  - 生命周期 `state`：queued、running、blocked、done、rejected；
  - 结论 `verdict`：默认是 pass、promising、fail、inconclusive、limited，课题可以自定义。
- [schema/settings.schema.json](schema/settings.schema.json)：结论分类（名字、颜色、判定标准）。key 固定，改名只改显示名字。
- [schema/marks.schema.json](schema/marks.schema.json)：标记有六种，`iterate`、`expand`、`need_evidence`、`ask`、`reject`、`add_node`；状态是 `open`、`done`、`declined`。
- [examples/demo-reversal](examples/demo-reversal)：合成的 demo，覆盖所有状态和标记。

## 限制

- 同一课题目录由一个页面和一个按回合工作的 agent 协作。写前重读能降低覆盖风险，多标签页或多个 agent 同时写入仍可能丢失改动。
- agent 按回合工作，不是常驻进程，标记要等到它下一轮扫描时才会处理。页面会显示每条标记的状态；进行中的课题超过 20 分钟没更新时，页面会提示。
- 在 `file://` 下，Chrome 重启后可能要重新授权文件夹，点一下就能恢复。
- 页面经 http 打开时，浏览器会拦截 `file:///` 证据链接；本地文件夹模式下的相对路径不受影响。

---

## English

A zero-install **Agent Skill** (compatible with **Claude Code**, **Codex**, **Cursor**, **Pi**, and any coding agent that reads `SKILL.md`) for rendering a **live exploration & research lineage graph**. As your coding agent investigates a topic, it updates a local bubble map in real time so you can see which directions are running, queued, verified, or rejected—and steer the next round by marking nodes directly in the browser (human-in-the-loop).

**Live Demo:** [Open interactive demo (`demo-reversal`)](https://hozira.github.io/research-lineage-graph/viewer/?src=../examples/demo-reversal/graph.json)

- **Zero install.** One static HTML page and two JSON files. No server, no Python, no Node.
- **Live exploration tracking.** The page polls `graph.json` every 2 seconds: which question the agent is on, which nodes are `running` or `queued`, what passed, and what was rejected.
- **Marks, not messages.** Click a bubble to mark it: carry it into the next round, expand it, ask for evidence, ask a question, reject it, or add a new direction. Marks go to `marks.json`; on its next round the agent finds the `status: open` ones, handles them and writes `reply` and `status: done` into the same mark.
- **Rounds & lineage.** Each round is a stage on the main line with its directions fanned around it. Iterating is selective: only directions worth continuing go into the next round. Click a bubble to light up its lineage across rounds; the rest dims.
- **Evidence first.** Each node carries its verdict, key numbers, verification records (free length, written by the agent) and evidence hyperlinks (with optional sha256).
- **Your own verdicts.** The settings dialog adds, renames, recolours and removes verdict categories, each with an optional rule the agent follows. Colours are re-lit per light / dark theme so text stays readable.

### How it works

```
 agent ──writes──────────▶ graph.json ──polled by──▶ viewer/index.html
 agent ◀─scans / closes── marks.json ◀─creates / edits open marks── viewer
```

Only the agent writes `graph.json`; only the page writes `settings.json` (the agent reads it every round). Both write `marks.json` with split ownership: the page creates marks and edits or deletes only open ones; the agent only sets `status`, `reply`, `result_node_id` and `done_at`. Both re-read the file right before writing, and the page never touches a mark the agent has closed.

### Quick start

1. Give your agent [SKILL.md](SKILL.md) (as a skill, or paste it into its instructions).
2. Ask it to start a lineage graph for your topic. It creates `graph.json` and `marks.json` in a folder.
3. Open `viewer/index.html` in Chrome or Edge, click the open-folder button, pick that folder, allow read/write.

Without an agent: open the [Live Demo](https://hozira.github.io/research-lineage-graph/viewer/?src=../examples/demo-reversal/graph.json), or serve this repo over http (`npx serve` or any static server) and open `viewer/index.html?src=../examples/demo-reversal/graph.json`.

| Browser | Mode |
|---|---|
| Chrome, Edge (desktop) | read/write via the File System Access API |
| Firefox, Safari | read-only (open or drop the JSON files); marks are copied as text to paste to the agent |
| any, via `?src=` over http | read-only, auto-refresh |

Export snapshot saves a self-contained HTML with the data embedded. The ☾ / ☀ button switches light / dark (default follows the system). The browser saves overrides per graph URL. Choose “恢复源设置” to use the latest source settings. Edits to imported files and snapshots last for the current view and can be downloaded as `settings.json`. The viewer's interface is in Chinese.

### Data

With Python and `jsonschema` 4.x, run `python scripts/validate.py` from the repository root to check the schemas, examples and JSON in the skill. Pass a topic folder as an argument to check its files and node references.

- [schema/graph.schema.json](schema/graph.schema.json): nodes with a lifecycle `state` (queued, running, blocked, done, rejected) and an outcome `verdict` (default: pass, promising, fail, inconclusive, limited; topics can define their own).
- [schema/settings.schema.json](schema/settings.schema.json): the verdict vocabulary (label, colour, rule). Keys are stable; renaming changes only the label.
- [schema/marks.schema.json](schema/marks.schema.json): six mark kinds (`iterate`, `expand`, `need_evidence`, `ask`, `reject`, `add_node`) with status `open`, `done` or `declined`.
- [examples/demo-reversal](examples/demo-reversal): synthetic demo with every state and mark.

### Limits

- Use one viewer tab and one turn-based agent per topic folder. Re-reading before a write reduces the chance of losing edits. Simultaneous writes from additional tabs or agents can still overwrite each other.
- The agent is turn-based, not a daemon: marks wait until its next round. The page shows each mark's status and warns when a running topic has not been updated for 20 minutes.
- On `file://`, Chrome may ask again for folder access after a restart; one click restores it.
- Over http, browsers block `file:///` evidence links; relative paths in folder mode are unaffected.

## License

MIT — see [LICENSE](LICENSE).
