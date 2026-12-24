"""Self-contained local browser page for reviewing quarantined evidence."""

EVIDENCE_REVIEW_UI = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>PIR evidence review</title>
<style>
:root {
  color-scheme: light;
  --bg: #f4f7fb;
  --panel: #ffffff;
  --soft: #f8fafc;
  --border: #dbe3ee;
  --text: #102033;
  --muted: #5c6f88;
  --accent: #1d4ed8;
  --danger: #b91c1c;
  --ok: #047857;
  --shadow: 0 16px 40px rgba(24, 45, 78, 0.09);
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    --bg: #08101d;
    --panel: #101c2f;
    --soft: #0d1728;
    --border: #22334d;
    --text: #e8f0fb;
    --muted: #9cb0c9;
    --accent: #60a5fa;
    --danger: #f87171;
    --ok: #34d399;
    --shadow: 0 18px 45px rgba(0, 0, 0, 0.35);
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  min-height: 100vh;
  background:
    radial-gradient(circle at 12% -10%, rgba(59, 130, 246, 0.12), transparent 36rem),
    var(--bg);
  color: var(--text);
  font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  line-height: 1.5;
}
main { width: min(980px, calc(100% - 32px)); margin: 0 auto; padding: 34px 0 48px; }
header { margin-bottom: 20px; }
.brand {
  display: inline-grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 13px;
  margin-bottom: 12px;
  background: linear-gradient(135deg, #1d4ed8, #7c3aed);
  color: #fff;
  font-weight: 800;
  letter-spacing: 0.04em;
}
h1 { margin: 0 0 5px; font-size: clamp(25px, 4vw, 34px); letter-spacing: -0.02em; }
.lede { margin: 0; max-width: 760px; color: var(--muted); }
.panel {
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--panel);
  box-shadow: var(--shadow);
  padding: 18px;
}
.token-panel { margin-bottom: 16px; }
.token-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 9px; }
input {
  flex: 1 1 280px;
  min-width: 0;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 12px;
  background: var(--soft);
  color: var(--text);
  font: inherit;
}
label { font-weight: 700; font-size: 13px; }
.help { margin: 8px 0 0; color: var(--muted); font-size: 12px; }
code { overflow-wrap: anywhere; }
button {
  appearance: none;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 9px 13px;
  background: var(--panel);
  color: var(--text);
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  font-weight: 650;
}
button:hover { border-color: var(--accent); }
button.primary { border-color: var(--accent); background: var(--accent); color: #fff; }
button:disabled { cursor: not-allowed; opacity: 0.5; }
:focus-visible { outline: 3px solid #f59e0b; outline-offset: 2px; }
.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 12px;
}
.status { color: var(--muted); font-size: 13px; }
.status.error { color: var(--danger); }
.status.ok { color: var(--ok); }
.card {
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--soft);
  padding: 15px;
  margin-bottom: 12px;
}
.card h2 { margin: 0 0 4px; font-size: 18px; line-height: 1.25; }
.meta { color: var(--muted); font-size: 12px; margin-bottom: 10px; }
.badge {
  display: inline-block;
  margin-right: 6px;
  padding: 2px 8px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--panel);
  font-size: 11px;
  font-weight: 700;
}
.sources { margin: 0 0 10px; padding-left: 18px; font-size: 12px; }
.sources a { color: var(--accent); overflow-wrap: anywhere; }
pre {
  margin: 0 0 12px;
  padding: 11px;
  max-height: 230px;
  overflow: auto;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--panel);
  color: var(--text);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
}
.empty { padding: 28px 10px; text-align: center; color: var(--muted); }
.hidden { display: none; }
footer { margin-top: 16px; color: var(--muted); font-size: 12px; }
</style>
</head>
<body>
<main>
  <header>
    <div class="brand" aria-hidden="true">PIR</div>
    <h1>Evidence review</h1>
    <p class="lede">External evidence is quarantined from automatic prompt context until you review and approve it. Approval is recorded in the local audit log.</p>
  </header>

  <section class="panel token-panel" aria-label="Local authentication">
    <label for="token">Local API bearer token</label>
    <div class="token-row">
      <input id="token" type="password" autocomplete="off" placeholder="Paste token from the local PIR token file">
      <button id="saveToken" class="primary" type="button">Use token</button>
      <button id="refresh" type="button">Refresh</button>
    </div>
    <p class="help">Read it from the local PIR token file, by default <code>~/Library/Application Support/PIR/api_token</code>. The token is kept in this browser only and sent to the local PIR API.</p>
  </section>

  <div class="toolbar">
    <span id="status" class="status" role="status">No token loaded.</span>
    <span id="count" class="status"></span>
  </div>

  <section id="list" aria-live="polite">
    <div class="panel empty">Load a token to see evidence waiting for review.</div>
  </section>

  <footer>Local operation only. Approval is not exposed as an MCP tool.</footer>
</main>
<script>
(function () {
  const tokenKey = "pir-evidence-review-token";
  const tokenInput = document.getElementById("token");
  const statusEl = document.getElementById("status");
  const countEl = document.getElementById("count");
  const listEl = document.getElementById("list");
  const refreshButton = document.getElementById("refresh");
  let token = "";
  try { token = localStorage.getItem(tokenKey) || ""; } catch (error) { token = ""; }
  if (token) tokenInput.value = token;

  function setStatus(message, kind) {
    statusEl.textContent = message;
    statusEl.className = "status" + (kind ? " " + kind : "");
  }

  async function request(path, options) {
    const response = await fetch(path, {
      ...options,
      headers: {
        ...(options && options.headers ? options.headers : {}),
        Authorization: "Bearer " + token,
      },
    });
    let payload = null;
    try { payload = await response.json(); } catch (error) { payload = null; }
    if (!response.ok) {
      const message = payload && payload.detail ? String(payload.detail) : "Request failed (" + response.status + ")";
      const failure = new Error(message);
      failure.status = response.status;
      throw failure;
    }
    return payload;
  }

  function element(name, className, text) {
    const node = document.createElement(name);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function renderEvidence(records) {
    listEl.replaceChildren();
    countEl.textContent = records.length + " pending";
    if (!records.length) {
      const empty = element("div", "panel empty", "No evidence is waiting for review.");
      listEl.append(empty);
      return;
    }
    for (const record of records) {
      const card = element("article", "card");
      card.append(element("h2", "", record.title || record.id));
      const meta = element("div", "meta");
      meta.append(element("span", "badge", "confidence: " + (record.confidence || "unknown")));
      meta.append(element("span", "badge", "verification: " + (record.verification || "unknown")));
      if (record.created_by) meta.append(element("span", "badge", "by " + record.created_by));
      if (record.created_at) meta.append(element("span", "badge", "at " + record.created_at));
      meta.append(document.createTextNode(record.id));
      card.append(meta);

      const sources = Array.isArray(record.sources) ? record.sources : [];
      if (sources.length) {
        const list = element("ul", "sources");
        for (const source of sources) {
          const item = document.createElement("li");
          if (typeof source === "string" && /^https?:\\/\\//i.test(source)) {
            try {
              const url = new URL(source);
              const link = element("a", "", source);
              link.href = url.toString();
              link.target = "_blank";
              link.rel = "noopener noreferrer";
              item.append(link);
            } catch (error) {
              item.textContent = String(source);
            }
          } else {
            item.textContent = String(source);
          }
          list.append(item);
        }
        card.append(list);
      }

      const excerpt = String(record.content || "").slice(0, 2400);
      card.append(element("pre", "", excerpt + (String(record.content || "").length > 2400 ? "\\n..." : "")));

      const approve = element("button", "primary", "Approve for automatic context");
      approve.type = "button";
      approve.addEventListener("click", async () => {
        if (!window.confirm("Approve " + record.id + " for automatic prompt context?")) return;
        approve.disabled = true;
        setStatus("Approving " + record.id + "...", "");
        try {
          await request("/evidence/" + encodeURIComponent(record.id) + "/verify", { method: "POST" });
          setStatus("Approved " + record.id + ".", "ok");
          await load();
        } catch (error) {
          setStatus(error.message || "Approval failed.", "error");
          approve.disabled = false;
        }
      });
      card.append(approve);
      listEl.append(card);
    }
  }

  async function load() {
    if (!token) {
      setStatus("Enter the local API token first.", "error");
      listEl.replaceChildren(element("div", "panel empty", "Load a token to see evidence waiting for review."));
      return;
    }
    setStatus("Loading pending evidence...", "");
    refreshButton.disabled = true;
    try {
      const data = await request("/evidence/pending?limit=100");
      const records = Array.isArray(data.records) ? data.records : [];
      renderEvidence(records);
      setStatus("Connected to the local PIR service.", "ok");
    } catch (error) {
      if (error.status === 401) {
        setStatus("Token was rejected. Check the token file and try again.", "error");
      } else {
        setStatus(error.message || "Could not load pending evidence.", "error");
      }
      countEl.textContent = "";
      listEl.replaceChildren();
    } finally {
      refreshButton.disabled = false;
    }
  }

  document.getElementById("saveToken").addEventListener("click", async () => {
    token = tokenInput.value.trim();
    try {
      if (token) localStorage.setItem(tokenKey, token);
      else localStorage.removeItem(tokenKey);
    } catch (error) {
      // Local file or private mode may block storage.
    }
    await load();
  });
  tokenInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      document.getElementById("saveToken").click();
    }
  });
  refreshButton.addEventListener("click", load);
  if (token) load();
})();
</script>
</body>
</html>
"""
