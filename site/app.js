const SVG_NS = "http://www.w3.org/2000/svg";
const HOME_VIEW = { x: 0, y: 0, w: 1300, h: 850 };

const ZONES = [
  { label: "Agent clients", x: 25, y: 25, w: 1230, h: 145 },
  { label: "Delivery paths", x: 25, y: 185, w: 1230, h: 140 },
  { label: "PIR core service · 127.0.0.1:8765", x: 25, y: 340, w: 1230, h: 270 },
  { label: "Vault, index & models", x: 25, y: 625, w: 1230, h: 210 }
];

const GROUP_COLORS = {
  client: "#3b82f6",
  adapter: "#0d9488",
  core: "#7c3aed",
  storage: "#d97706",
  external: "#db2777"
};

const GROUP_LABELS = {
  client: "Agent client",
  adapter: "Delivery adapter",
  core: "PIR core service",
  storage: "Local storage",
  external: "Model endpoint"
};

const NODES = [
  {
    id: "opencode",
    group: "client",
    x: 55,
    y: 66,
    w: 255,
    h: 82,
    title: ["OpenCode"],
    sub: ["pir-always plugin host"],
    summary: "The primary OpenCode client with the always-on plugin loaded.",
    points: [
      "Sends the latest user message to pir-always before the model request.",
      "Shows the returned <pir_context> block alongside the prompt.",
      "Continues normally when PIR is unavailable or returns no records."
    ],
    files: ["plugins/pir-always/index.ts", "docs/HOOK_INTEGRATION.md"]
  },
  {
    id: "directclients",
    group: "client",
    x: 340,
    y: 66,
    w: 280,
    h: 82,
    title: ["Claude Code · Codex", "Gemini CLI"],
    sub: ["prompt-hook clients"],
    summary: "Agent CLIs that expose a pre-prompt lifecycle hook.",
    points: [
      "Claude Code uses UserPromptSubmit in ~/.claude/settings.json.",
      "Codex uses UserPromptSubmit and must be trusted through /hooks.",
      "Gemini CLI uses BeforeAgent in ~/.gemini/settings.json.",
      "Each calls pir-hook with its client name."
    ],
    files: ["server/hook.py", "docs/HOOK_INTEGRATION.md"]
  },
  {
    id: "mcpclients",
    group: "client",
    x: 650,
    y: 66,
    w: 270,
    h: 82,
    title: ["Any MCP client"],
    sub: ["explicit tool calls"],
    summary: "Agents that connect over MCP and call PIR tools directly.",
    points: [
      "Connects through streamable HTTP at /mcp/ or the pir-mcp stdio bridge.",
      "Calls retrieval, memory, evidence, project, and capture tools.",
      "Works with any MCP-capable agent harness and model provider."
    ],
    files: ["server/mcp_tools.py", "docs/MCP_INTEGRATION.md"]
  },
  {
    id: "proxyclients",
    group: "client",
    x: 950,
    y: 66,
    w: 275,
    h: 82,
    title: ["OpenAI-compatible client"],
    sub: ["custom base URL"],
    summary: "An agent or chat client that can only change its provider base URL.",
    points: [
      "Sends normal OpenAI Chat Completions requests to /proxy/openai/v1.",
      "Uses its own provider key. PIR stores no provider credentials.",
      "Works with hosted providers and local Ollama or vLLM servers."
    ],
    files: ["server/proxy.py", "docs/MODEL_PROXY.md"]
  },
  {
    id: "plugin",
    group: "adapter",
    x: 55,
    y: 220,
    w: 255,
    h: 78,
    title: ["pir-always plugin"],
    sub: ["OpenCode"],
    summary: "OpenCode plugin that adds compact context to every prompt.",
    points: [
      "Strips fenced code blocks and caps the prompt at 1200 characters.",
      "Calls /retrieve with strict true and fallback false.",
      "Injects at most five records and about 4200 characters using server snippets.",
      "Logs injection counts only, never prompt text."
    ],
    files: ["plugins/pir-always/index.ts"]
  },
  {
    id: "hook",
    group: "adapter",
    x: 340,
    y: 220,
    w: 280,
    h: 78,
    title: ["pir-hook"],
    sub: ["pre-prompt lifecycle adapter"],
    summary: "Shared stdin/stdout adapter for clients with prompt hooks.",
    points: [
      "Reads hook JSON from stdin and normalizes the prompt.",
      "Calls the local /retrieve endpoint with strict true.",
      "Prints client-specific additionalContext JSON.",
      "Fails open with exit 0 and empty stdout on errors."
    ],
    files: ["server/hook.py", "docs/HOOK_INTEGRATION.md"]
  },
  {
    id: "mcp",
    group: "adapter",
    x: 650,
    y: 220,
    w: 270,
    h: 78,
    title: ["MCP endpoint"],
    sub: ["/mcp HTTP · pir-mcp stdio"],
    summary: "Thin adapter exposing core service tools over MCP.",
    points: [
      "Streamable HTTP endpoint at /mcp/ plus a stdio bridge process.",
      "Requires the local bearer token for API and MCP calls.",
      "Memory approval stays local and is never exposed as an MCP tool."
    ],
    files: ["server/mcp_tools.py", "server/mcp_bridge.py"]
  },
  {
    id: "proxy",
    group: "adapter",
    x: 950,
    y: 220,
    w: 275,
    h: 78,
    title: ["Local model proxy"],
    sub: ["/proxy/openai · opt-in"],
    summary: "Optional chat-completions proxy for clients without hooks or MCP.",
    points: [
      "Enabled with PIR_PROXY_ENABLED and only registered on loopback hosts.",
      "Rewrites only POST chat/completions requests.",
      "Prepends strict context to the latest user message and fails open.",
      "Forwards provider headers in memory and streams raw responses."
    ],
    files: ["server/proxy.py", "docs/MODEL_PROXY.md"]
  },
  {
    id: "api",
    group: "core",
    x: 490,
    y: 375,
    w: 300,
    h: 66,
    title: ["FastAPI service"],
    sub: ["/retrieve · /mcp · /proxy · /health"],
    summary: "One local process owns authentication, routing, and orchestration.",
    points: [
      "Binds to 127.0.0.1:8765 by default.",
      "Uses a local owner-only bearer token. Secret records are always excluded.",
      "Restricted records require an admin-scoped include_restricted request.",
      "No hosted control plane and no dependency on a specific model provider."
    ],
    files: ["server/api.py", "server/auth.py", "docs/ARCHITECTURE.md"]
  },
  {
    id: "retriever",
    group: "core",
    x: 55,
    y: 465,
    w: 180,
    h: 86,
    title: ["Retriever"],
    sub: ["strict gate", "IDF + cutoff", "snippets"],
    summary: "Deterministic relevance gate over SQLite FTS5.",
    points: [
      "Shapes Indonesian and English queries, removes stopwords, and expands phrases.",
      "Ranks with field-weighted BM25 and IDF-weighted concept coverage.",
      "Keeps only gated records above 80 percent of the top score.",
      "Returns a compact passage snippet and never uses embeddings."
    ],
    files: ["server/retrieval.py", "server/relevance.py", "server/query_expansion.py"]
  },
  {
    id: "memory",
    group: "core",
    x: 247,
    y: 465,
    w: 180,
    h: 86,
    title: ["Memory"],
    sub: ["proposals", "conflicts", "owner review"],
    summary: "Memory candidates and feedback with owner approval.",
    points: [
      "Agents propose candidates. They cannot approve them.",
      "Duplicate and conflict checks run before a candidate becomes pending.",
      "The owner approves or rejects through the local CLI.",
      "Approved records are written to the vault and reindexed."
    ],
    files: ["server/memory.py", "docs/MEMORY_LIFECYCLE.md"]
  },
  {
    id: "evidence",
    group: "core",
    x: 439,
    y: 465,
    w: 180,
    h: 86,
    title: ["Evidence"],
    sub: ["search · fetch", "quarantined evidence"],
    summary: "External research and saved evidence references.",
    points: [
      "Combines stored evidence with an optional external search provider.",
      "Fetches public HTTP(S) pages and rejects private or loopback targets.",
      "Saves unverified evidence under 08-Evidence with source and verification fields.",
      "Unverified evidence stays quarantined from automatic prompt injection until the owner verifies it with the local CLI. Explicit research tools can still inspect it with provenance."
    ],
    files: ["server/evidence.py", "docs/EVIDENCE_RESEARCH.md"]
  },
  {
    id: "projects",
    group: "core",
    x: 631,
    y: 465,
    w: 180,
    h: 86,
    title: ["Projects"],
    sub: ["work logs", "project register"],
    summary: "Project records and structured work logs.",
    points: [
      "One record per repository or workspace.",
      "Appends goal, actions, decisions, evidence, and next step.",
      "Updates version and status, then refreshes the generated project register.",
      "Available through MCP and the local CLI."
    ],
    files: ["server/projects.py", "docs/OPERATIONS.md"]
  },
  {
    id: "capture",
    group: "core",
    x: 823,
    y: 465,
    w: 180,
    h: 86,
    title: ["Inbox capture"],
    sub: ["frontmatter", "body preserved"],
    summary: "Turns free-form Obsidian inbox notes into valid records.",
    points: [
      "Reads notes under vault/Inbox and suggests a destination domain.",
      "Writes valid frontmatter, moves the note, indexes it, and removes the inbox source.",
      "Auto-capture skips notes modified recently and today's daily note.",
      "Failed captures stay in place and surface in the inbox dashboard."
    ],
    files: ["server/capture.py", "docs/OBSIDIAN_INTEGRATION.md"]
  },
  {
    id: "indexer",
    group: "core",
    x: 1015,
    y: 465,
    w: 180,
    h: 86,
    title: ["Watcher + indexer"],
    sub: ["sync · reconcile", "FTS5 build"],
    summary: "Keeps the derived index synchronized with the vault.",
    points: [
      "Watches vault changes and runs a full reconciliation every 300 seconds.",
      "Rebuilds FTS5 rows, tags, links, and record metadata.",
      "Index state is derived and can be rebuilt from Markdown at any time.",
      "Reports indexing errors through /health and dashboards."
    ],
    files: ["server/indexer.py", "server/watcher.py"]
  },
  {
    id: "vault",
    group: "storage",
    x: 55,
    y: 663,
    w: 330,
    h: 96,
    title: ["Markdown vault"],
    sub: ["source of truth", "frontmatter + body", "Obsidian friendly"],
    summary: "Human-editable Markdown records are the canonical knowledge.",
    points: [
      "Domains range from 00-Identity through 10-Intellectual-Standards.",
      "Validated YAML frontmatter carries confidence, verification, and sensitivity.",
      "Knowledge stays readable and Git-friendly without a runtime dependency on Obsidian.",
      "Replace sample records with your own before storing personal data."
    ],
    files: ["vault/README.md", "docs/DATA_MODEL.md"]
  },
  {
    id: "sqlite",
    group: "storage",
    x: 455,
    y: 663,
    w: 330,
    h: 96,
    title: ["SQLite FTS5"],
    sub: ["derived index", "records · candidates · audit"],
    summary: "Rebuildable search index and local runtime metadata.",
    points: [
      "Stores records, tags, related links, memory candidates, and audit events.",
      "Full-text search uses FTS5 with field-weighted BM25.",
      "Lives in ~/Library/Application Support/PIR by default.",
      "Can be deleted and rebuilt from the Markdown vault."
    ],
    files: ["server/db.py", "server/migrations/"]
  },
  {
    id: "model",
    group: "external",
    x: 855,
    y: 663,
    w: 370,
    h: 96,
    title: ["Model provider / local model"],
    sub: ["hosted API · Ollama · vLLM"],
    summary: "The model chosen by the agent, outside PIR core.",
    points: [
      "PIR does not host or call a model itself.",
      "Clients send prompt plus optional <pir_context> to their provider.",
      "The proxy forwards Chat Completions to the configured upstream and streams replies.",
      "Provider retention and data handling policies apply outside PIR."
    ],
    files: ["docs/MODEL_PROXY.md", "docs/ARCHITECTURE.md"]
  }
];

const EDGES = [
  { id: "oc-plugin", from: "opencode", to: "plugin", fromSide: "bottom", toSide: "top" },
  { id: "pc-hook", from: "directclients", to: "hook", fromSide: "bottom", toSide: "top" },
  { id: "mc-mcp", from: "mcpclients", to: "mcp", fromSide: "bottom", toSide: "top" },
  { id: "pxc-proxy", from: "proxyclients", to: "proxy", fromSide: "bottom", toSide: "top" },
  {
    id: "plugin-api",
    from: "plugin",
    to: "api",
    fromSide: "bottom",
    toPoint: [530, 375],
    label: "POST /retrieve strict"
  },
  {
    id: "hook-api",
    from: "hook",
    to: "api",
    fromSide: "bottom",
    toPoint: [590, 375],
    label: "POST /retrieve strict"
  },
  {
    id: "mcp-api",
    from: "mcp",
    to: "api",
    fromSide: "bottom",
    toPoint: [660, 375],
    label: "tool call"
  },
  {
    id: "proxy-api",
    from: "proxy",
    to: "api",
    fromSide: "bottom",
    toPoint: [735, 375],
    label: "retrieve latest user text"
  },
  {
    id: "api-retriever",
    from: "api",
    to: "retriever",
    fromPoint: [505, 441],
    toPoint: [145, 465],
    label: "search"
  },
  {
    id: "api-memory",
    from: "api",
    to: "memory",
    fromPoint: [540, 441],
    toPoint: [337, 465],
    label: "memory tools"
  },
  {
    id: "api-evidence",
    from: "api",
    to: "evidence",
    fromPoint: [590, 441],
    toPoint: [529, 465],
    label: "evidence tools"
  },
  {
    id: "api-projects",
    from: "api",
    to: "projects",
    fromPoint: [690, 441],
    toPoint: [721, 465],
    label: "project tools"
  },
  {
    id: "api-capture",
    from: "api",
    to: "capture",
    fromPoint: [740, 441],
    toPoint: [913, 465],
    label: "capture tools"
  },
  {
    id: "api-indexer",
    from: "api",
    to: "indexer",
    fromPoint: [775, 441],
    toPoint: [1105, 465],
    label: "reindex"
  },
  {
    id: "retriever-sqlite",
    from: "retriever",
    to: "sqlite",
    fromSide: "bottom",
    toPoint: [555, 663],
    label: "FTS5 query"
  },
  {
    id: "memory-vault",
    from: "memory",
    to: "vault",
    fromSide: "bottom",
    toPoint: [150, 663],
    label: "approved writes"
  },
  {
    id: "evidence-vault",
    from: "evidence",
    to: "vault",
    fromSide: "bottom",
    toPoint: [215, 663],
    label: "evidence records"
  },
  {
    id: "projects-vault",
    from: "projects",
    to: "vault",
    fromSide: "bottom",
    toPoint: [285, 663],
    label: "work logs"
  },
  {
    id: "capture-vault",
    from: "capture",
    to: "vault",
    fromSide: "bottom",
    toPoint: [350, 663],
    label: "captured notes"
  },
  {
    id: "indexer-sqlite",
    from: "indexer",
    to: "sqlite",
    fromSide: "bottom",
    toPoint: [690, 663],
    label: "upsert derived records"
  },
  {
    id: "proxy-model",
    from: "proxy",
    to: "model",
    fromSide: "right",
    toSide: "right",
    via: [
      [1276, 259],
      [1276, 711]
    ],
    label: "forward · stream"
  }
];

const FLOWS = [
  {
    id: "plugin-flow",
    name: "Prompt · plugin",
    short: "Prompt plugin",
    description: "How OpenCode receives compact context on every prompt.",
    steps: [
      {
        node: "opencode",
        nodes: ["opencode"],
        edges: ["oc-plugin"],
        title: "User prompt arrives",
        text: "A prompt is submitted in OpenCode. The pir-always plugin reads the latest user message before the model request is sent."
      },
      {
        node: "plugin",
        nodes: ["plugin"],
        edges: ["plugin-api"],
        title: "Strict local request",
        text: "Fenced code is removed, the query is capped at 1200 characters, and the plugin calls POST /retrieve with strict true and fallback false."
      },
      {
        node: "api",
        nodes: ["api"],
        edges: ["api-retriever"],
        title: "Authenticated service",
        text: "FastAPI validates the local bearer token and passes the query to the retriever."
      },
      {
        node: "retriever",
        nodes: ["retriever"],
        edges: ["retriever-sqlite"],
        title: "Relevance gate",
        text: "Field-weighted BM25 runs in SQLite FTS5. IDF coverage, title and tag boosts, an 80 percent score cutoff, and a 700-character passage snippet keep only useful records."
      },
      {
        node: "opencode",
        nodes: ["opencode", "model"],
        edges: ["plugin-api"],
        title: "Inject or fail open",
        text: "Passing records return as a compact <pir_context> block and OpenCode sends the prompt to its model. Empty results, timeouts, or errors leave the prompt unchanged."
      }
    ]
  },
  {
    id: "hooks-flow",
    name: "Prompt · hooks",
    short: "Prompt hooks",
    description: "How Claude Code, Codex, and Gemini CLI reuse the same strict retrieval.",
    steps: [
      {
        node: "directclients",
        nodes: ["directclients"],
        edges: ["pc-hook"],
        title: "Client hook fires",
        text: "Claude Code, Codex, or Gemini CLI invokes pir-hook at its pre-prompt event and pipes hook JSON on stdin."
      },
      {
        node: "hook",
        nodes: ["hook"],
        edges: ["hook-api"],
        title: "Shared adapter runs",
        text: "pir-hook reads the prompt from stdin, strips fenced code, reads the token file itself, and calls local /retrieve with strict true."
      },
      {
        node: "retriever",
        nodes: ["retriever"],
        edges: ["retriever-sqlite"],
        title: "Same retrieval policy",
        text: "The retriever applies the same deterministic gate and snippet renderer as the OpenCode plugin."
      },
      {
        node: "hook",
        nodes: ["hook", "directclients", "model"],
        edges: ["hook-api"],
        title: "additionalContext or silence",
        text: "pir-hook prints client-specific additionalContext JSON only when relevant records exist. Any failure exits 0 with empty stdout so the prompt continues."
      }
    ]
  },
  {
    id: "proxy-flow",
    name: "Model proxy",
    short: "Model proxy",
    description: "How an OpenAI-compatible client without a hook receives context.",
    steps: [
      {
        node: "proxyclients",
        nodes: ["proxyclients"],
        edges: ["pxc-proxy"],
        title: "Normal chat request",
        text: "The client points its OpenAI-compatible base URL at /proxy/openai/v1 and sends its normal provider key or local dummy key."
      },
      {
        node: "proxy",
        nodes: ["proxy"],
        edges: ["proxy-api"],
        title: "Latest user message",
        text: "The opt-in proxy interrupts only POST chat/completions requests and extracts the latest user content."
      },
      {
        node: "retriever",
        nodes: ["retriever"],
        edges: ["api-retriever", "retriever-sqlite"],
        title: "Strict retrieval",
        text: "The latest user text is normalized and passed through the same strict retriever. Only gated snippets become context."
      },
      {
        node: "proxy",
        nodes: ["proxy"],
        title: "Rewrite or fail open",
        text: "If records pass, the compact <pir_context> block is prepended to the latest user message. Malformed input, empty results, or retrieval errors forward original bytes."
      },
      {
        node: "model",
        nodes: ["proxy", "model"],
        edges: ["proxy-model"],
        title: "Forward and stream",
        text: "Provider headers pass in memory only. The upstream can be a hosted API or local Ollama or vLLM server. JSON and SSE responses stream back raw."
      }
    ]
  },
  {
    id: "mcp-flow",
    name: "MCP tools",
    short: "MCP tools",
    description: "How any MCP-capable agent calls PIR explicitly.",
    steps: [
      {
        node: "mcpclients",
        nodes: ["mcpclients"],
        edges: ["mc-mcp"],
        title: "Connect",
        text: "A client connects to the streamable HTTP MCP endpoint or starts the pir-mcp stdio bridge."
      },
      {
        node: "mcp",
        nodes: ["mcp"],
        edges: ["mcp-api"],
        title: "Tool call",
        text: "The agent chooses a PIR tool such as get_relevant_context, search_personal_knowledge, or append_work_log."
      },
      {
        node: "api",
        nodes: ["api"],
        edges: ["api-retriever"],
        title: "Route and authorize",
        text: "FastAPI validates the token and scope, routes the call, and audits tool activity without storing secrets."
      },
      {
        node: "retriever",
        nodes: ["retriever"],
        edges: ["retriever-sqlite"],
        title: "Retrieve or operate",
        text: "Read tools query the FTS5 index. Write tools route to memory, evidence, projects, or capture services after validation."
      },
      {
        node: "memory",
        nodes: ["memory", "evidence", "projects", "capture"],
        edges: [],
        title: "Owner-controlled writes",
        text: "Agents can propose memory and add work logs or evidence, but approval and consolidation stay in local owner commands."
      }
    ]
  },
  {
    id: "memory-flow",
    name: "Memory loop",
    short: "Memory loop",
    description: "From an agent proposal to an owner-approved vault record.",
    steps: [
      {
        node: "mcpclients",
        nodes: ["mcpclients", "mcp"],
        edges: ["mc-mcp"],
        title: "Propose",
        text: "An agent calls propose_memory or submit_feedback. The result is a pending candidate, not knowledge and not a vault write."
      },
      {
        node: "api",
        nodes: ["api"],
        edges: ["mcp-api"],
        title: "Validate request",
        text: "The authenticated call reaches the memory service through MCP."
      },
      {
        node: "memory",
        nodes: ["memory"],
        edges: ["api-memory"],
        title: "Check duplicates and conflicts",
        text: "The memory service checks duplicates and conflicts and caps agent confidence. Candidate status starts as pending."
      },
      {
        node: "memory",
        nodes: ["memory", "vault"],
        edges: ["memory-vault"],
        title: "Owner review",
        text: "The owner runs pir memory review locally. Approval writes a Markdown record. Rejection or conflict stays pending until resolved."
      },
      {
        node: "indexer",
        nodes: ["vault", "indexer", "sqlite"],
        edges: ["indexer-sqlite"],
        title: "Indexed for retrieval",
        text: "The approved record enters the vault and the indexer upserts its FTS5 row and metadata so future retrieval sees it."
      }
    ]
  },
  {
    id: "vault-flow",
    name: "Vault & index",
    short: "Vault & index",
    description: "How notes, Markdown records, and the derived SQLite index stay aligned.",
    steps: [
      {
        node: "capture",
        nodes: ["capture", "vault"],
        edges: ["capture-vault"],
        title: "Capture inbox notes",
        text: "A note in vault/Inbox is normalized with valid frontmatter, moved into its domain folder, and indexed. The original body is preserved."
      },
      {
        node: "indexer",
        nodes: ["vault", "indexer"],
        edges: [],
        title: "Watch vault changes",
        text: "The watcher reacts to file changes. A periodic reconciliation runs every 300 seconds to catch drift."
      },
      {
        node: "indexer",
        nodes: ["indexer", "sqlite"],
        edges: ["indexer-sqlite"],
        title: "Rebuild derived state",
        text: "The indexer writes FTS5 rows, tags, links, and metadata. The index can always be rebuilt with uv run pir index."
      },
      {
        node: "retriever",
        nodes: ["retriever", "sqlite"],
        edges: ["retriever-sqlite"],
        title: "Fresh retrieval",
        text: "The next search reads the updated SQLite index. Markdown remains the source of truth if the database disappears."
      }
    ]
  }
];

const state = {
  selectedNode: "api",
  flowId: null,
  stepIndex: 0,
  hoverNode: null,
  view: { ...HOME_VIEW },
  drag: null
};

const nodeById = new Map(NODES.map((node) => [node.id, node]));
const edgeById = new Map(EDGES.map((edge) => [edge.id, edge]));
const flowById = new Map(FLOWS.map((flow) => [flow.id, flow]));

const svg = document.getElementById("diagram");
const layers = {
  zones: document.getElementById("zonesLayer"),
  edges: document.getElementById("edgesLayer"),
  labels: document.getElementById("labelsLayer"),
  nodes: document.getElementById("nodesLayer")
};
const nodeElements = new Map();
const edgeElements = new Map();
const labelElements = new Map();

function svgEl(name, attrs = {}) {
  const el = document.createElementNS(SVG_NS, name);
  for (const [key, value] of Object.entries(attrs)) {
    el.setAttribute(key, String(value));
  }
  return el;
}

function anchor(node, side, explicitPoint) {
  if (Array.isArray(explicitPoint)) {
    return { x: explicitPoint[0], y: explicitPoint[1] };
  }
  switch (side) {
    case "top":
      return { x: node.x + node.w / 2, y: node.y };
    case "left":
      return { x: node.x, y: node.y + node.h / 2 };
    case "right":
      return { x: node.x + node.w, y: node.y + node.h / 2 };
    case "bottom":
    default:
      return { x: node.x + node.w / 2, y: node.y + node.h };
  }
}

function linePath(start, end, orientation) {
  if (orientation === "vertical") {
    const midY = (start.y + end.y) / 2;
    return {
      d: `M ${start.x} ${start.y} C ${start.x} ${midY}, ${end.x} ${midY}, ${end.x} ${end.y}`,
      mid: { x: (start.x + end.x) / 2, y: midY }
    };
  }
  if (orientation === "horizontal") {
    const midX = (start.x + end.x) / 2;
    return {
      d: `M ${start.x} ${start.y} C ${midX} ${start.y}, ${midX} ${end.y}, ${end.x} ${end.y}`,
      mid: { x: midX, y: (start.y + end.y) / 2 }
    };
  }
  const dx = end.x - start.x;
  const dy = end.y - start.y;
  const horizontal = Math.abs(dx) >= Math.abs(dy);
  return horizontal
    ? linePath(start, end, "horizontal")
    : linePath(start, end, "vertical");
}

function edgeGeometry(edge) {
  const from = nodeById.get(edge.from);
  const to = nodeById.get(edge.to);
  if (!from || !to) return null;
  const start = anchor(from, edge.fromSide || "bottom", edge.fromPoint);
  const end = anchor(to, edge.toSide || "top", edge.toPoint);

  if (Array.isArray(edge.via) && edge.via.length > 0) {
    const points = [start, ...edge.via.map(([x, y]) => ({ x, y })), end];
    const d = points
      .map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`)
      .join(" ");
    const middle = points[Math.floor((points.length - 1) / 2)];
    const next = points[Math.min(points.length - 1, Math.floor((points.length - 1) / 2) + 1)];
    return {
      d,
      mid: { x: (middle.x + next.x) / 2, y: (middle.y + next.y) / 2 }
    };
  }

  const forcedOrientation =
    edge.fromSide === "top" || edge.fromSide === "bottom"
      ? "vertical"
      : edge.fromSide === "left" || edge.fromSide === "right"
        ? "horizontal"
        : null;
  return linePath(start, end, forcedOrientation);
}

function renderZones() {
  for (const zone of ZONES) {
    const group = svgEl("g", { class: "zone-group" });
    group.append(
      svgEl("rect", {
        class: "zone",
        x: zone.x,
        y: zone.y,
        width: zone.w,
        height: zone.h,
        rx: 20
      })
    );
    const label = svgEl("text", {
      class: "zone-title",
      x: zone.x + 16,
      y: zone.y + 22
    });
    label.textContent = zone.label;
    group.append(label);
    layers.zones.append(group);
  }
}

function renderEdges() {
  for (const edge of EDGES) {
    const geometry = edgeGeometry(edge);
    if (!geometry) continue;
    const path = svgEl("path", {
      d: geometry.d,
      class: "edge",
      "data-edge": edge.id
    });
    layers.edges.append(path);
    edgeElements.set(edge.id, path);

    if (edge.label) {
      const label = svgEl("text", {
        class: "edge-label",
        x: geometry.mid.x,
        y: geometry.mid.y - 5,
        "data-edge": edge.id
      });
      label.textContent = edge.label;
      layers.labels.append(label);
      labelElements.set(edge.id, label);
    }
  }
}

function addText(group, lines, className, x, startY, lineHeight) {
  const text = svgEl("text", { class: className, x, y: startY });
  lines.forEach((line, index) => {
    const tspan = svgEl("tspan", {
      x,
      dy: index === 0 ? 0 : lineHeight
    });
    tspan.textContent = line;
    text.append(tspan);
  });
  group.append(text);
}

function renderNodes() {
  for (const node of NODES) {
    const group = svgEl("g", {
      class: "node",
      "data-id": node.id,
      "data-group": node.group,
      tabindex: "0",
      role: "button",
      "aria-label": `${node.title.join(" ")}. ${node.summary}`
    });
    const tooltip = svgEl("title");
    tooltip.textContent = `${node.title.join(" ")} · ${node.summary}`;
    group.append(tooltip);

    group.append(
      svgEl("rect", {
        class: "node-card",
        x: node.x,
        y: node.y,
        width: node.w,
        height: node.h,
        rx: 13
      }),
      svgEl("rect", {
        class: "node-accent",
        x: node.x,
        y: node.y + 10,
        width: 4.5,
        height: Math.max(16, node.h - 20),
        rx: 2.25
      })
    );

    const titleLineHeight = 17;
    const subLineHeight = 14;
    const hasSub = node.sub && node.sub.length > 0;
    const total =
      node.title.length * titleLineHeight +
      (hasSub ? 4 + node.sub.length * subLineHeight : 0);
    let cursorY = node.y + (node.h - total) / 2 + 13;
    addText(group, node.title, "node-title", node.x + 17, cursorY, titleLineHeight);
    if (hasSub) {
      cursorY += node.title.length * titleLineHeight + 4;
      addText(group, node.sub, "node-sub", node.x + 17, cursorY, subLineHeight);
    }

    group.addEventListener("click", (event) => {
      event.stopPropagation();
      selectNode(node.id);
    });
    group.addEventListener("pointerenter", () => {
      if (!state.drag) {
        state.hoverNode = node.id;
        applyVisualState();
      }
    });
    group.addEventListener("pointerleave", () => {
      if (state.hoverNode === node.id) {
        state.hoverNode = null;
        applyVisualState();
      }
    });
    group.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectNode(node.id);
      }
    });
    group.addEventListener("focus", () => {
      state.hoverNode = node.id;
      applyVisualState();
    });
    group.addEventListener("blur", () => {
      if (state.hoverNode === node.id) {
        state.hoverNode = null;
        applyVisualState();
      }
    });

    layers.nodes.append(group);
    nodeElements.set(node.id, group);
  }
}

function connectedEdgeIds(nodeId) {
  return EDGES.filter((edge) => edge.from === nodeId || edge.to === nodeId).map(
    (edge) => edge.id
  );
}

function endpointsOf(edgeIds) {
  const ids = new Set();
  for (const id of edgeIds) {
    const edge = edgeById.get(id);
    if (edge) {
      ids.add(edge.from);
      ids.add(edge.to);
    }
  }
  return ids;
}

function activeFlow() {
  return state.flowId ? flowById.get(state.flowId) || null : null;
}

function activeFlowStep() {
  const flow = activeFlow();
  return flow ? flow.steps[state.stepIndex] || null : null;
}

function applyVisualState() {
  const flow = activeFlow();
  const step = activeFlowStep();
  const hovered = state.hoverNode;

  let activeNodes = new Set();
  let activeEdges = new Set();
  let focusMode = false;

  if (hovered) {
    activeNodes.add(hovered);
    for (const edgeId of connectedEdgeIds(hovered)) {
      activeEdges.add(edgeId);
    }
    focusMode = true;
  } else if (flow && step) {
    const stepNodes = step.nodes || [step.node];
    for (const id of stepNodes) activeNodes.add(id);
    for (const edgeId of step.edges || []) {
      activeEdges.add(edgeId);
      const edge = edgeById.get(edgeId);
      if (edge) {
        activeNodes.add(edge.from);
        activeNodes.add(edge.to);
      }
    }
    focusMode = true;
  } else if (state.selectedNode) {
    activeNodes.add(state.selectedNode);
    for (const edgeId of connectedEdgeIds(state.selectedNode)) {
      activeEdges.add(edgeId);
    }
  }

  const highlightedNodes = new Set(activeNodes);
  for (const id of endpointsOf(activeEdges)) highlightedNodes.add(id);
  const primaryNode = step?.node || state.selectedNode;

  for (const node of NODES) {
    const el = nodeElements.get(node.id);
    if (!el) continue;
    el.classList.toggle("is-active", Boolean(flow && step && activeNodes.has(node.id)));
    el.classList.toggle("is-selected", Boolean(!flow && state.selectedNode === node.id));
    el.classList.toggle(
      "is-related",
      highlightedNodes.has(node.id) &&
        node.id !== primaryNode &&
        !(flow && step && activeNodes.has(node.id))
    );
    el.classList.toggle(
      "is-dim",
      Boolean(focusMode && !highlightedNodes.has(node.id))
    );
  }

  for (const edge of EDGES) {
    const path = edgeElements.get(edge.id);
    const label = labelElements.get(edge.id);
    const isActive = activeEdges.has(edge.id);
    if (path) {
      path.classList.toggle("is-active", Boolean(flow && step && isActive && !hovered));
      path.classList.toggle("is-hover", Boolean((hovered || !flow) && isActive));
      path.classList.toggle("is-dim", Boolean(focusMode && !isActive));
    }
    if (label) {
      label.classList.toggle("is-active", Boolean(flow && step && isActive));
      label.classList.toggle("is-hover", Boolean(hovered && isActive));
    }
  }
}

function renderComponentPanel(nodeId) {
  const node = nodeById.get(nodeId);
  if (!node) return;
  document.getElementById("componentGroup").textContent = GROUP_LABELS[node.group] || "Component";
  document.getElementById("componentTitle").textContent = node.title.join(" ");
  document.getElementById("componentSubtitle").textContent = node.sub?.join(" · ") || "";
  document.getElementById("componentSummary").textContent = node.summary;

  const points = document.getElementById("componentPoints");
  points.replaceChildren();
  for (const point of node.points || []) {
    const li = document.createElement("li");
    li.textContent = point;
    points.append(li);
  }

  const links = document.getElementById("componentLinks");
  links.replaceChildren();
  const neighbours = new Map();
  for (const edge of EDGES) {
    const other = edge.from === node.id ? edge.to : edge.to === node.id ? edge.from : null;
    if (other && !neighbours.has(other)) neighbours.set(other, edge.label || "");
  }
  for (const otherId of neighbours.keys()) {
    const other = nodeById.get(otherId);
    if (!other) continue;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "chip";
    button.textContent = other.title[0];
    button.addEventListener("click", () => selectNode(otherId));
    links.append(button);
  }

  document.getElementById("componentFiles").textContent = (node.files || []).join(" · ");
}

function renderFlowTabs() {
  const container = document.getElementById("flowTabs");
  container.replaceChildren();
  for (const flow of FLOWS) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "flow-tab";
    button.setAttribute("role", "tab");
    button.setAttribute("aria-selected", String(state.flowId === flow.id));
    button.textContent = flow.short || flow.name;
    button.addEventListener("click", () => startFlow(flow.id));
    container.append(button);
  }
}

function renderFlowPanel() {
  const flow = activeFlow();
  const step = activeFlowStep();
  const title = document.getElementById("flowTitle");
  const subtitle = document.getElementById("flowSubtitle");
  const stepCard = document.getElementById("stepCard");
  const count = document.getElementById("stepCount");
  const stepTitle = document.getElementById("stepTitle");
  const stepText = document.getElementById("stepText");
  const stepList = document.getElementById("stepList");
  const prev = document.getElementById("prevStep");
  const next = document.getElementById("nextStep");
  const clear = document.getElementById("clearFlow");
  const summary = document.getElementById("flowSummary");

  stepList.replaceChildren();

  if (!flow || !step) {
    title.textContent = "Explore at your own pace";
    subtitle.textContent = flow
      ? "Select a component or start a flow above."
      : "Pick a flow above to walk through one request path.";
    stepCard.classList.add("is-empty");
    stepCard.style.display = "none";
    prev.disabled = true;
    next.disabled = true;
    next.textContent = "Next step";
    clear.disabled = true;
    summary.textContent = "Select a node to inspect it, or follow a guided flow above.";
    return;
  }

  title.textContent = flow.name;
  subtitle.textContent = flow.description;
  stepCard.style.display = "";
  count.textContent = `Step ${state.stepIndex + 1} of ${flow.steps.length}`;
  stepTitle.textContent = step.title;
  stepText.textContent = step.text;
  summary.textContent = `${flow.name} · ${step.title}`;
  prev.disabled = state.stepIndex === 0;
  next.disabled = false;
  next.textContent = state.stepIndex === flow.steps.length - 1 ? "Done" : "Next step";
  clear.disabled = false;

  flow.steps.forEach((item, index) => {
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = `${index + 1}. ${item.title}`;
    if (index === state.stepIndex) button.setAttribute("aria-current", "step");
    button.addEventListener("click", () => {
      state.stepIndex = index;
      state.selectedNode = flow.steps[index].node;
      renderFlowPanel();
      renderComponentPanel(state.selectedNode);
      applyVisualState();
    });
    li.append(button);
    stepList.append(li);
  });
}

function syncUrl() {
  try {
    const params = new URLSearchParams();
    if (state.flowId) {
      params.set("flow", state.flowId);
      params.set("step", String(state.stepIndex + 1));
    } else if (state.selectedNode) {
      params.set("node", state.selectedNode);
    }
    params.set("theme", document.documentElement.dataset.theme === "dark" ? "dark" : "light");
    const query = params.toString();
    const nextUrl = query ? `${location.pathname}?${query}` : location.pathname;
    history.replaceState(null, "", nextUrl);
  } catch {
    // History updates can be blocked for local file URLs.
  }
}

function selectNode(nodeId) {
  state.flowId = null;
  state.stepIndex = 0;
  state.selectedNode = nodeId;
  state.hoverNode = null;
  syncUrl();
  renderFlowTabs();
  renderFlowPanel();
  renderComponentPanel(nodeId);
  applyVisualState();
}

function startFlow(flowId) {
  const flow = flowById.get(flowId);
  if (!flow) return;
  state.flowId = flow.id;
  state.stepIndex = 0;
  state.selectedNode = flow.steps[0].node;
  state.hoverNode = null;
  syncUrl();
  renderFlowTabs();
  renderFlowPanel();
  renderComponentPanel(state.selectedNode);
  applyVisualState();
}

function clearFlow() {
  state.flowId = null;
  state.stepIndex = 0;
  state.hoverNode = null;
  syncUrl();
  renderFlowTabs();
  renderFlowPanel();
  renderComponentPanel(state.selectedNode);
  applyVisualState();
}

function moveStep(delta) {
  const flow = activeFlow();
  if (!flow) return;
  if (delta > 0 && state.stepIndex === flow.steps.length - 1) {
    clearFlow();
    return;
  }
  const next = Math.max(0, Math.min(flow.steps.length - 1, state.stepIndex + delta));
  state.stepIndex = next;
  state.selectedNode = flow.steps[next].node;
  syncUrl();
  renderFlowPanel();
  renderComponentPanel(state.selectedNode);
  applyVisualState();
}

function applyView() {
  const { x, y, w, h } = state.view;
  svg.setAttribute("viewBox", `${x} ${y} ${w} ${h}`);
  const scale = w / HOME_VIEW.w;
  document.getElementById("zoomIn").disabled = scale < 0.38;
  document.getElementById("zoomOut").disabled = scale > 1.08;
}

function clampView(view) {
  const maxW = HOME_VIEW.w * 1.12;
  const maxH = HOME_VIEW.h * 1.12;
  const minW = HOME_VIEW.w * 0.35;
  const minH = HOME_VIEW.h * 0.35;
  const ratio = HOME_VIEW.w / HOME_VIEW.h;
  let w = Math.max(minW, Math.min(maxW, view.w));
  let h = w / ratio;
  if (h > maxH) {
    h = maxH;
    w = h * ratio;
  }
  const marginX = 160;
  const marginY = 120;
  const x = Math.max(-marginX, Math.min(HOME_VIEW.w - w + marginX, view.x));
  const y = Math.max(-marginY, Math.min(HOME_VIEW.h - h + marginY, view.y));
  return { x, y, w, h };
}

function zoomAt(clientX, clientY, factor) {
  const rect = svg.getBoundingClientRect();
  const px = state.view.x + ((clientX - rect.left) / rect.width) * state.view.w;
  const py = state.view.y + ((clientY - rect.top) / rect.height) * state.view.h;
  const nextW = state.view.w * factor;
  const nextH = state.view.h * factor;
  const nextX = px - ((px - state.view.x) * nextW) / state.view.w;
  const nextY = py - ((py - state.view.y) * nextH) / state.view.h;
  state.view = clampView({ x: nextX, y: nextY, w: nextW, h: nextH });
  applyView();
}

function svgPointFromEvent(event) {
  const rect = svg.getBoundingClientRect();
  return {
    x: state.view.x + ((event.clientX - rect.left) / rect.width) * state.view.w,
    y: state.view.y + ((event.clientY - rect.top) / rect.height) * state.view.h
  };
}

function attachViewportControls() {
  const wrap = document.getElementById("canvasWrap");

  svg.addEventListener(
    "wheel",
    (event) => {
      event.preventDefault();
      const factor = event.deltaY > 0 ? 1.11 : 0.9;
      zoomAt(event.clientX, event.clientY, factor);
    },
    { passive: false }
  );

  svg.addEventListener("pointerdown", (event) => {
    if (event.button !== 0 || event.target.closest(".node")) return;
    const point = svgPointFromEvent(event);
    state.drag = {
      pointerId: event.pointerId,
      startX: point.x,
      startY: point.y,
      viewX: state.view.x,
      viewY: state.view.y
    };
    svg.setPointerCapture(event.pointerId);
    wrap.classList.add("dragging");
  });

  svg.addEventListener("pointermove", (event) => {
    if (!state.drag || state.drag.pointerId !== event.pointerId) return;
    const point = svgPointFromEvent(event);
    state.view = clampView({
      ...state.view,
      x: state.drag.viewX - (point.x - state.drag.startX),
      y: state.drag.viewY - (point.y - state.drag.startY)
    });
    applyView();
  });

  const endDrag = (event) => {
    if (!state.drag || state.drag.pointerId !== event.pointerId) return;
    state.drag = null;
    wrap.classList.remove("dragging");
    if (svg.hasPointerCapture(event.pointerId)) {
      svg.releasePointerCapture(event.pointerId);
    }
  };
  svg.addEventListener("pointerup", endDrag);
  svg.addEventListener("pointercancel", endDrag);

  document.getElementById("zoomIn").addEventListener("click", () => {
    const rect = svg.getBoundingClientRect();
    zoomAt(rect.left + rect.width / 2, rect.top + rect.height / 2, 0.87);
  });
  document.getElementById("zoomOut").addEventListener("click", () => {
    const rect = svg.getBoundingClientRect();
    zoomAt(rect.left + rect.width / 2, rect.top + rect.height / 2, 1.15);
  });
  document.getElementById("resetView").addEventListener("click", () => {
    state.view = { ...HOME_VIEW };
    applyView();
  });
}

function initTheme() {
  const root = document.documentElement;
  const toggle = document.getElementById("themeToggle");
  let theme = root.dataset.theme === "dark" ? "dark" : "light";
  const applyTheme = () => {
    root.dataset.theme = theme;
    toggle.textContent = theme === "dark" ? "Light theme" : "Dark theme";
    toggle.setAttribute("aria-label", `Switch to ${theme === "dark" ? "light" : "dark"} theme`);
  };
  applyTheme();
  toggle.addEventListener("click", () => {
    theme = theme === "dark" ? "light" : "dark";
    applyTheme();
    syncUrl();
    try {
      localStorage.setItem("pir-diagram-theme", theme);
    } catch {
      // Storage can be unavailable for local file URLs.
    }
  });
}

function applyInitialUrlState() {
  const params = new URLSearchParams(location.search);
  const flowId = params.get("flow");
  const flow = flowId ? flowById.get(flowId) : null;
  if (flow) {
    const requested = Number.parseInt(params.get("step") || "1", 10);
    const index = Number.isFinite(requested)
      ? Math.max(0, Math.min(flow.steps.length - 1, requested - 1))
      : 0;
    state.flowId = flow.id;
    state.stepIndex = index;
    state.selectedNode = flow.steps[index].node;
    return;
  }
  const nodeId = params.get("node");
  if (nodeId && nodeById.has(nodeId)) {
    state.selectedNode = nodeId;
  }
}

function init() {
  applyInitialUrlState();
  renderZones();
  renderEdges();
  renderNodes();
  renderFlowTabs();
  renderFlowPanel();
  renderComponentPanel(state.selectedNode);
  applyVisualState();
  applyView();
  attachViewportControls();
  initTheme();

  document.getElementById("prevStep").addEventListener("click", () => moveStep(-1));
  document.getElementById("nextStep").addEventListener("click", () => moveStep(1));
  document.getElementById("clearFlow").addEventListener("click", clearFlow);
}

init();
