const state = {
  experiment: null,
  selectedMode: "safeguarded",
  selectedNode: null,
  playbackTimer: null,
  lastInspectorJson: "",
};

const PRESETS = {
  api_timeout: {
    query: "When does Project Orion launch?",
    target_node: "tool_retrieval",
    failure_type: "api_timeout",
    affected_attempts: 1,
    max_retries: 2,
  },
  malformed_response: {
    query: "When does Project Atlas launch?",
    target_node: "tool_retrieval",
    failure_type: "malformed_response",
    affected_attempts: 1,
    max_retries: 2,
  },
  persistent_failure: {
    query: "When does Project Orion launch?",
    target_node: "tool_retrieval",
    failure_type: "persistent_failure",
    affected_attempts: 5,
    max_retries: 2,
  },
};

const DEFAULT_NODES = [
  { node: "query_interpretation", label: "Query", state: "pending", duration_ms: 0, attempts: 0, retries: 0 },
  { node: "task_planning", label: "Plan", state: "pending", duration_ms: 0, attempts: 0, retries: 0 },
  { node: "tool_retrieval", label: "Retrieve", state: "pending", duration_ms: 0, attempts: 0, retries: 0 },
  { node: "response_validation", label: "Validate", state: "pending", duration_ms: 0, attempts: 0, retries: 0 },
  { node: "final_generation", label: "Respond", state: "pending", duration_ms: 0, attempts: 0, retries: 0 },
];

const NODE_ICONS = {
  query_interpretation: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>`,
  task_planning: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><circle cx="3" cy="6" r="1"/><circle cx="3" cy="12" r="1"/><circle cx="3" cy="18" r="1"/></svg>`,
  tool_retrieval: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>`,
  response_validation: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`,
  final_generation: `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 2 11 13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>`,
};

const SHORT_LABELS = {
  query_interpretation: "Query",
  task_planning: "Plan",
  tool_retrieval: "Retrieve",
  response_validation: "Validate",
  final_generation: "Respond",
};

const $ = (id) => document.getElementById(id);

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

// Presentation Mode
$("present-btn").addEventListener("click", () => {
  $("app-shell").classList.add("presenting");
  $("exit-present-btn").classList.remove("hidden");
});
$("exit-present-btn").addEventListener("click", () => {
  $("app-shell").classList.remove("presenting");
  $("exit-present-btn").classList.add("hidden");
});

// Navigation
document.querySelectorAll(".nav-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".nav-tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    tab.classList.add("active");
    const view = tab.dataset.view;
    $(`view-${view}`).classList.add("active");
    if (view === "evaluation") loadEvaluation();
    if (view === "traces") loadTraces();
  });
});

// Presets
document.querySelectorAll(".preset-tile").forEach((tile) => {
  tile.addEventListener("click", () => {
    document.querySelectorAll(".preset-tile").forEach((t) => t.classList.remove("active"));
    tile.classList.add("active");
    const p = PRESETS[tile.dataset.preset];
    if (p) {
      $("cfg-query").value = p.query;
      $("cfg-target-node").value = p.target_node;
      $("cfg-failure-type").value = p.failure_type;
      $("cfg-affected-attempts").value = p.affected_attempts;
      $("cfg-max-retries").value = p.max_retries;
    }
  });
});

// Run Experiment
$("run-experiment-btn").addEventListener("click", runExperiment);

async function runExperiment() {
  const btn = $("run-experiment-btn");
  btn.disabled = true;
  btn.textContent = "Executing...";

  const payload = {
    workflow: "day19_rag",
    query: $("cfg-query").value,
    target_node: $("cfg-target-node").value,
    failure_type: $("cfg-failure-type").value,
    affected_attempts: Number($("cfg-affected-attempts").value),
    max_retries: Number($("cfg-max-retries").value),
  };

  try {
    const res = await fetch("/api/experiments/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const exp = await res.json();
    displayExperiment(exp, "Trace Replay (Recorded)");
  } catch (err) {
    $("outcome-strip").classList.remove("hidden");
    $("outcome-headline").textContent = "Experiment failed to run";
    $("outcome-summary").textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Run Experiment";
  }
}

function displayExperiment(exp, modeLabel) {
  state.experiment = exp;
  $("replay-btn").disabled = false;
  $("export-json-btn").disabled = false;
  $("export-csv-btn").disabled = false;
  $("playback-indicator").textContent = modeLabel;
  $("outcome-strip").classList.add("hidden");

  animatePlayback(exp);
}

function animatePlayback(exp) {
  if (state.playbackTimer) clearInterval(state.playbackTimer);
  const bNodes = exp.baseline.nodes;
  const sNodes = exp.safeguarded.nodes;
  let step = 1;

  const renderStep = (limit) => {
    renderGraph("graph-baseline", bNodes, "baseline", limit);
    renderGraph("graph-safeguarded", sNodes, "safeguarded", limit);
  };

  renderStep(step);
  // 5 stages * 600ms = 3.0s cinematic trace replay
  state.playbackTimer = setInterval(() => {
    step += 1;
    renderStep(step);
    if (step >= 5) {
      clearInterval(state.playbackTimer);
      state.playbackTimer = null;
      renderOutcome(exp);
    }
  }, 600);
}

function renderEdgeSvg(stateStr) {
  const isSkipped = stateStr === "skipped" || stateStr === "failed";
  const isActive = stateStr === "successful" || stateStr === "recovered";
  const stroke = isActive ? "#10b981" : isSkipped ? "#323846" : "#2b313e";
  const pulseClass = isActive ? "edge-pulse" : "";
  const dash = isSkipped ? 'stroke-dasharray="3 3"' : "";
  return `
    <svg class="g-edge" viewBox="0 0 34 24" fill="none">
      <path d="M2 12 C12 12, 20 12, 29 12" stroke="${stroke}" stroke-width="1.8" ${dash} class="${pulseClass}"/>
      <polygon points="27,8 33,12 27,16" fill="${stroke}"/>
    </svg>
  `;
}

function renderGraph(containerId, nodes, mode, visibleCount) {
  const container = $(containerId);
  container.innerHTML = nodes
    .map((n, idx) => {
      const shownState = idx < visibleCount ? n.state : "pending";
      const isSelected = state.selectedMode === mode && state.selectedNode === n.node ? "selected" : "";
      const boxState =
        shownState === "failed"
          ? "state-box-failed"
          : shownState === "retrying"
          ? "state-box-retrying"
          : "";
      const retryTag =
        idx < visibleCount && n.retries > 0
          ? `<div class="retry-loop-tag">↻ ${n.retries} retry loop</div>`
          : "";
      const edge = idx < nodes.length - 1 ? renderEdgeSvg(shownState) : "";

      return `
        <div class="g-node ${isSelected} ${boxState}" data-mode="${mode}" data-node="${n.node}">
          <div class="g-node-head">
            <span class="g-node-id">${NODE_ICONS[n.node] || ""}${SHORT_LABELS[n.node] || n.label}</span>
            <span class="state-pill state-${shownState}">${shownState}</span>
          </div>
          <div class="g-node-meta">${idx < visibleCount ? `${n.attempts} att · ${n.duration_ms} ms` : "pending"}</div>
          ${retryTag}
        </div>
        ${edge}
      `;
    })
    .join("");

  container.querySelectorAll(".g-node").forEach((el) => {
    el.addEventListener("click", () => {
      if (!state.experiment) return;
      state.selectedMode = el.dataset.mode;
      state.selectedNode = el.dataset.node;
      renderGraph("graph-baseline", state.experiment.baseline.nodes, "baseline", 5);
      renderGraph("graph-safeguarded", state.experiment.safeguarded.nodes, "safeguarded", 5);
      openInspector(state.selectedMode, state.selectedNode);
    });
  });
}

function renderOutcome(exp) {
  const strip = $("outcome-strip");
  strip.classList.remove("hidden");
  $("outcome-exp-id").textContent = `EXPERIMENT ${exp.experiment_id}`;

  const b = exp.baseline;
  const s = exp.safeguarded;
  let headline = "Same failure. Different outcomes.";
  if (b.status === "success" && s.status === "success") {
    headline = "Nominal execution. Both agents succeeded.";
  } else if (s.status === "failed") {
    headline = "Persistent outage. Safeguards terminated gracefully.";
  }
  $("outcome-headline").textContent = headline;
  $("outcome-summary").textContent = exp.diagnostics.summary;

  $("outcome-metrics").innerHTML = `
    <span>Failed node: <strong>${esc(b.failed_node || s.failed_node || "none")}</strong></span>
    <span>Retries: <strong>${s.retry_count}</strong></span>
    <span>Valid output: <strong>${s.output_valid}</strong></span>
  `;

  const bPill = $("baseline-status-pill");
  bPill.textContent = b.status;
  bPill.className = `state-pill state-${b.status}`;

  const sPill = $("safeguarded-status-pill");
  sPill.textContent = s.status;
  sPill.className = `state-pill state-${s.status}`;

  $("baseline-response").textContent = b.final_response;
  $("safeguarded-response").textContent = s.final_response;
}

function openInspector(mode, nodeName) {
  const run = state.experiment[mode];
  const node = run.nodes.find((n) => n.node === nodeName);
  if (!node) return;

  $("inspector-slide").classList.remove("hidden");
  $("inspector-mode").textContent = mode.toUpperCase();
  $("inspector-title").textContent = node.label;

  $("inspector-details").innerHTML = `
    <div class="kv-row"><span>State</span><span class="mono">${esc(node.state)}</span></div>
    <div class="kv-row"><span>Attempts</span><span class="mono">${node.attempts}</span></div>
    <div class="kv-row"><span>Retries</span><span class="mono">${node.retries}</span></div>
    <div class="kv-row"><span>Duration</span><span class="mono">${node.duration_ms} ms</span></div>
    <div class="kv-row"><span>Recovery</span><span>${esc(node.recovery_decision || "None")}</span></div>
    ${node.error ? `<div class="insp-label mono" style="margin-top:8px;color:var(--red);">ERROR</div><pre class="json-block">${esc(JSON.stringify(node.error, null, 2))}</pre>` : ""}
  `;

  const ioObj = { inputs: node.inputs, outputs: node.outputs };
  state.lastInspectorJson = JSON.stringify(ioObj, null, 2);
  $("inspector-io").innerHTML = `
    <pre class="json-block">${esc(state.lastInspectorJson)}</pre>
  `;

  const nodeEvents = run.events.filter((e) => e.node_name === nodeName);
  $("inspector-timeline").innerHTML = nodeEvents
    .map(
      (ev) => `
      <div class="timeline-item">
        <div><strong class="mono">${esc(ev.event_type)}</strong> · attempt ${ev.attempt}</div>
        <div class="muted">${ev.duration_ms} ms · ${esc(ev.status)}</div>
        ${ev.detail ? `<div class="muted">${esc(ev.detail)}</div>` : ""}
      </div>
    `
    )
    .join("");
}

$("close-inspector-btn").addEventListener("click", () => {
  $("inspector-slide").classList.add("hidden");
});

$("copy-io-btn").addEventListener("click", () => {
  if (state.lastInspectorJson && navigator.clipboard) {
    navigator.clipboard.writeText(state.lastInspectorJson);
    $("copy-io-btn").textContent = "Copied";
    setTimeout(() => { $("copy-io-btn").textContent = "Copy JSON"; }, 1200);
  }
});

// Replay & Export
$("replay-btn").addEventListener("click", async () => {
  if (!state.experiment) return;
  const res = await fetch(`/api/experiments/${state.experiment.experiment_id}/replay`, { method: "POST" });
  if (res.ok) {
    const exp = await res.json();
    displayExperiment(exp, "Trace Replay (Recorded)");
  }
});

$("export-json-btn").addEventListener("click", () => {
  if (!state.experiment) return;
  window.location.href = `/api/experiments/${state.experiment.experiment_id}/export?format=json`;
});

$("export-csv-btn").addEventListener("click", () => {
  if (!state.experiment) return;
  window.location.href = `/api/experiments/${state.experiment.experiment_id}/export?format=csv`;
});

// Evaluation Charts & Matrix
async function loadEvaluation() {
  const [wfRes, d28Res] = await Promise.all([
    fetch("/api/evaluation/workflow"),
    fetch("/api/evaluation"),
  ]);
  const wf = await wfRes.json();
  const d28 = await d28Res.json();

  const metricsList = [
    ["Execution Correctness", wf.baseline.execution_correctness, wf.safeguarded.execution_correctness],
    ["Recovery Success", wf.baseline.recovery_success, wf.safeguarded.recovery_success],
    ["Graceful Failure", wf.baseline.graceful_failure_handling, wf.safeguarded.graceful_failure_handling],
    ["Output Validity", wf.baseline.output_validity, wf.safeguarded.output_validity],
  ];

  $("eval-bars").innerHTML = metricsList
    .map(([label, bVal, sVal]) => {
      const delta = (sVal - bVal).toFixed(1);
      const deltaTag = delta > 0 ? `<span class="delta-pill">+${delta} pp</span>` : "";
      return `
        <div class="bar-group">
          <div class="bar-label">
            <span>${label}${deltaTag}</span>
            <span class="mono">Base ${bVal}% · Safe ${sVal}%</span>
          </div>
          <div class="bar-track"><div class="bar-fill-base" style="width:${bVal}%"></div></div>
          <div class="bar-track"><div class="bar-fill-safe" style="width:${sVal}%"></div></div>
        </div>
      `;
    })
    .join("");

  $("eval-tradeoffs").innerHTML = `
    <div class="tradeoff-card">
      <div class="muted">RECOVERY GAIN</div>
      <div class="tradeoff-val" style="color:var(--emerald)">+${(wf.safeguarded.recovery_success - wf.baseline.recovery_success).toFixed(1)}%</div>
      <div class="muted">vs baseline</div>
    </div>
    <div class="tradeoff-card">
      <div class="muted">RETRY OVERHEAD</div>
      <div class="tradeoff-val">${wf.safeguarded.retry_overhead}</div>
      <div class="muted">avg retries / run</div>
    </div>
    <div class="tradeoff-card">
      <div class="muted">BASELINE LATENCY</div>
      <div class="tradeoff-val">${wf.baseline.avg_latency_ms} ms</div>
      <div class="muted">local in-memory</div>
    </div>
    <div class="tradeoff-card">
      <div class="muted">SAFEGUARDED LATENCY</div>
      <div class="tradeoff-val">${wf.safeguarded.avg_latency_ms} ms</div>
      <div class="muted">local in-memory</div>
    </div>
  `;

  const byScenario = {};
  wf.rows.forEach((r) => {
    byScenario[r.scenario] = byScenario[r.scenario] || {};
    byScenario[r.scenario][r.mode] = r;
  });

  const tbody = document.querySelector("#eval-matrix tbody");
  tbody.innerHTML = Object.entries(byScenario)
    .map(([name, pair]) => {
      const b = pair.baseline || {};
      const s = pair.safeguarded || {};
      return `
        <tr>
          <td class="mono">${esc(name)}</td>
          <td class="mono">${esc(s.failure_type || b.failure_type)}</td>
          <td><button class="matrix-cell-btn state-${b.status}" onclick='showMatrixDetail(${JSON.stringify(b)})'>${esc(b.status)}</button></td>
          <td><button class="matrix-cell-btn state-${s.status}" onclick='showMatrixDetail(${JSON.stringify(s)})'>${esc(s.status)}</button></td>
          <td class="mono">${s.retry_count ?? 0}</td>
        </tr>
      `;
    })
    .join("");

  $("day28-kpis").innerHTML = `
    <div class="kpi-box"><div class="muted">DAY-28 V1 CORRECTNESS</div><div class="kpi-val">${d28.baseline.execution_correctness}%</div></div>
    <div class="kpi-box"><div class="muted">DAY-28 REVIEWED CORRECTNESS</div><div class="kpi-val">${d28.enhanced.execution_correctness}%</div></div>
    <div class="kpi-box"><div class="muted">DAY-28 SCENARIOS</div><div class="kpi-val">${d28.scenario_count}</div></div>
  `;
}

window.showMatrixDetail = (row) => {
  const box = $("matrix-detail");
  box.classList.remove("hidden");
  box.innerHTML = `
    <strong>${esc(row.scenario)} (${esc(row.mode)})</strong> —
    Status: <span class="mono">${esc(row.status)}</span> ·
    Expected: <span class="mono">${esc(row.expected_status)}</span> ·
    Outcome: <span class="mono">${esc(row.recovery_outcome)}</span> ·
    Output valid: <span class="mono">${row.output_valid}</span> ·
    Duration: <span class="mono">${row.duration_ms} ms</span>
  `;
};

$("run-eval-btn").addEventListener("click", loadEvaluation);

// Forensic Traces
let cachedTraces = [];

async function loadTraces() {
  const res = await fetch("/api/experiments");
  const data = await res.json();
  cachedTraces = data.experiments || [];
  renderTracesList(cachedTraces);
}

function renderTracesList(items) {
  const list = $("traces-list");
  if (!items.length) {
    list.innerHTML = `<div class="muted">No saved experiments yet. Run one in Mission Control.</div>`;
    return;
  }
  list.innerHTML = items
    .map(
      (e) => `
      <button class="trace-item" onclick="inspectForensic('${e.experiment_id}', this)">
        <div class="mono" style="font-size:11px;color:var(--emerald)">${esc(e.experiment_id)}</div>
        <div style="font-size:12px;margin:2px 0;">${esc(e.query)}</div>
        <div class="muted mono">${esc(e.failure_type)} · B:${esc(e.baseline_status)} / S:${esc(e.safeguarded_status)}</div>
      </button>
    `
    )
    .join("");
}

$("trace-search").addEventListener("input", (e) => {
  const q = e.target.value.toLowerCase();
  const filtered = cachedTraces.filter(
    (t) =>
      t.experiment_id.toLowerCase().includes(q) ||
      t.query.toLowerCase().includes(q) ||
      t.failure_type.toLowerCase().includes(q)
  );
  renderTracesList(filtered);
});

window.inspectForensic = async (id, btnEl) => {
  document.querySelectorAll(".trace-item").forEach((el) => el.classList.remove("active"));
  if (btnEl) btnEl.classList.add("active");

  const res = await fetch(`/api/experiments/${id}`);
  if (!res.ok) return;
  const exp = await res.json();
  const d = exp.diagnostics;

  $("traces-detail").innerHTML = `
    <div class="eval-head" style="margin-bottom:12px;">
      <div>
        <div class="mono muted">${esc(exp.experiment_id)} · ${esc(exp.created_at)}</div>
        <h3>Root-Cause Investigation</h3>
      </div>
      <div style="display:flex;gap:6px;">
        <button class="btn-ghost" onclick="loadInMissionControl('${exp.experiment_id}')">Open in Canvas</button>
        <a class="btn-ghost" href="/api/experiments/${exp.experiment_id}/export?format=json" style="text-decoration:none;">Export JSON</a>
      </div>
    </div>

    <div class="chart-card" style="margin-bottom:14px;">
      <p style="margin-bottom:8px;">${esc(d.summary)}</p>
      <div class="kv-row"><span>Root Failure Location</span><span class="mono">${esc(d.root_failure_location)}</span></div>
      <div class="kv-row"><span>Propagation</span><span>${esc(d.failure_propagation)}</span></div>
      <div class="kv-row"><span>Recovery Mechanism</span><span>${esc(d.recovery_mechanism)}</span></div>
      <div class="kv-row"><span>Final Outcome</span><span>${esc(d.final_outcome)}</span></div>
    </div>

    <div class="chart-title mono">SEQUENTIAL EVENT WATERFALL (SAFEGUARDED TRACE)</div>
    <div>
      ${exp.safeguarded.events
        .map(
          (ev) => `
          <div class="waterfall-row">
            <span class="mono">${esc(ev.node_name)}</span>
            <span>${esc(ev.event_type)} (att ${ev.attempt}) <span class="state-pill state-${ev.status}">${esc(ev.status)}</span></span>
            <span class="mono muted" style="text-align:right;">${ev.duration_ms} ms</span>
          </div>
        `
        )
        .join("")}
    </div>
  `;
};

window.loadInMissionControl = async (id) => {
  const res = await fetch(`/api/experiments/${id}`);
  if (res.ok) {
    const exp = await res.json();
    document.querySelector('[data-view="lab"]').click();
    displayExperiment(exp, "Trace Replay (Recorded)");
  }
};

$("refresh-traces-btn").addEventListener("click", loadTraces);

// Init
renderGraph("graph-baseline", DEFAULT_NODES, "baseline", 5);
renderGraph("graph-safeguarded", DEFAULT_NODES, "safeguarded", 5);
