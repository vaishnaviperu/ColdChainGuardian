import React, { useEffect, useMemo, useState } from "react";
import {
  Activity, AlertTriangle, Bell, Boxes, CheckCircle2, ChevronRight,
  ClipboardCheck, LayoutDashboard, Menu, Package, RefreshCw, Truck,
  Warehouse, X
} from "lucide-react";
import {
  CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis
} from "recharts";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const batches = [
  { id: "B-003", name: "Insulin Glargine", asset: "TR-02", temperature: 10.0, risk: "Critical", status: "Review required", updated: "14:32" },
  { id: "B-001", name: "DTaP Vaccine", asset: "TR-01", temperature: 7.2, risk: "High", status: "Recovery planned", updated: "14:29" },
  { id: "B-002", name: "Insulin Aspart", asset: "WH-02", temperature: 4.8, risk: "Low", status: "Stable", updated: "14:31" },
  { id: "B-004", name: "Monoclonal Antibody", asset: "TR-03", temperature: 5.1, risk: "Low", status: "In transit", updated: "14:30" }
];

const temperatures = [
  { time: "13:30", tr1: 4.5, tr2: 4.7, tr3: 4.2 },
  { time: "13:40", tr1: 4.8, tr2: 5.1, tr3: 4.4 },
  { time: "13:50", tr1: 5.0, tr2: 7.4, tr3: 4.5 },
  { time: "14:00", tr1: 4.9, tr2: 9.2, tr3: 4.6 },
  { time: "14:10", tr1: 5.1, tr2: 10.0, tr3: 4.8 },
  { time: "14:20", tr1: 4.8, tr2: 8.5, tr3: 4.7 }
];

const nav = [
  ["Overview", LayoutDashboard],
  ["Batches", Package],
  ["Fleet", Truck],
  ["AI agents", Activity],
  ["Approvals", ClipboardCheck]
];

function Status({ children, tone = "neutral" }) {
  return <span className={`status status-${tone}`}>{children}</span>;
}

function Metric({ value, label, note }) {
  return <section className="metric">
    <div className="metric-value">{value}</div>
    <div className="metric-label">{label}</div>
    {note && <div className="metric-note">{note}</div>}
  </section>;
}

export default function App() {
  const [page, setPage] = useState("Overview");
  const [mobileNav, setMobileNav] = useState(false);
  const [apiStatus, setApiStatus] = useState("checking");
  const [selectedBatch, setSelectedBatch] = useState("B-003");
  const [riskFilter, setRiskFilter] = useState("All");
  const [threadId, setThreadId] = useState("");
  const [workflow, setWorkflow] = useState(null);
  const [workflowError, setWorkflowError] = useState("");
  const [decisionNote, setDecisionNote] = useState("Recovery plan reviewed and approved by operator");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then(r => { if (!r.ok) throw new Error("API unavailable"); return r.json(); })
      .then(() => setApiStatus("online"))
      .catch(() => setApiStatus("offline"));
  }, []);

  const filteredBatches = useMemo(
    () => batches.filter(b => riskFilter === "All" || b.risk === riskFilter),
    [riskFilter]
  );

  async function loadWorkflow() {
    if (!threadId.trim()) return;
    setBusy(true); setWorkflowError(""); setWorkflow(null);
    try {
      const response = await fetch(`${API_BASE}/api/v1/workflows/${encodeURIComponent(threadId.trim())}`);
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Could not load workflow");
      setWorkflow(body);
    } catch (err) {
      setWorkflowError(err.message || "Unable to reach the API");
    } finally { setBusy(false); }
  }

  async function submitDecision(approved) {
    if (!threadId.trim()) return;
    setBusy(true); setWorkflowError("");
    try {
      const response = await fetch(`${API_BASE}/api/v1/workflows/${encodeURIComponent(threadId.trim())}/decision`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approved, note: decisionNote })
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Decision could not be submitted");
      setWorkflow(body);
    } catch (err) {
      setWorkflowError(err.message || "Unable to submit decision");
    } finally { setBusy(false); }
  }

  return <div className="app-shell">
    <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
      <div className="brand">
        <div className="brand-mark"><Warehouse size={19} /></div>
        <div><strong>ColdChain Guardian</strong><small>PHARMACEUTICAL LOGISTICS</small></div>
        <button className="mobile-close" onClick={() => setMobileNav(false)}><X size={18}/></button>
      </div>
      <div className="nav-caption">WORKSPACE</div>
      <nav>
        {nav.map(([label, Icon]) => <button key={label} className={`nav-item ${page === label ? "active" : ""}`}
          onClick={() => { setPage(label); setMobileNav(false); }}>
          <Icon size={17}/><span>{label}</span>{page === label && <ChevronRight size={15} className="nav-arrow"/>}
        </button>)}
      </nav>
      <div className="sidebar-bottom">
        <div className="connection-label"><span className={`connection-dot ${apiStatus}`}/><span>Backend {apiStatus === "checking" ? "checking" : apiStatus}</span></div>
        <small>ColdChain Guardian · v0.1</small>
      </div>
    </aside>

    <main className="main-content">
      <header className="topbar">
        <button className="menu-button" onClick={() => setMobileNav(true)}><Menu size={20}/></button>
        <div className="breadcrumb">Operations <span>/</span> {page}</div>
        <div className="topbar-right"><span className="environment-label">SIMULATION</span><button className="icon-button" aria-label="Notifications"><Bell size={18}/></button></div>
      </header>

      <div className="page-content">
        <div className="page-heading">
          <div><div className="eyebrow">SUNDAY, 27 DECEMBER 2026</div><h1>{page === "AI agents" ? "Agent activity" : page === "Approvals" ? "Operator approvals" : page}</h1>
            <p>{page === "Overview" ? "A current view of your pharmaceutical cold-chain network." : page === "Batches" ? "Review inventory condition, risk and delivery status." : page === "Fleet" ? "Monitor refrigerated vehicles and active routes." : page === "AI agents" ? "Follow each stage of the multi-agent decision workflow." : "Review and respond to proposed recovery actions."}</p>
          </div>
          <Status tone="success">Simulation environment</Status>
        </div>

        {page === "Overview" && <>
          <div className="metric-grid">
            <Metric value="06" label="Active batches" note="Across the network"/>
            <Metric value="02" label="Need attention" note="Risk review required"/>
            <Metric value="03" label="Vehicles running" note="All routes simulated"/>
            <Metric value="02" label="Warehouse sites" note="WH-01 and WH-02"/>
          </div>
          <section className="panel chart-panel">
            <div className="panel-heading"><div><h2>Temperature history</h2><p>Vehicle telemetry · Last 60 minutes</p></div><span className="range-label">Target range: 2–8°C</span></div>
            <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%">
              <LineChart data={temperatures} margin={{ top: 8, right: 12, bottom: 0, left: -18 }}>
                <CartesianGrid stroke="#ECEDE9" vertical={false}/>
                <XAxis dataKey="time" tick={{ fill: "#858B8E", fontSize: 11 }} axisLine={false} tickLine={false}/>
                <YAxis domain={[0, 12]} tick={{ fill: "#858B8E", fontSize: 11 }} axisLine={false} tickLine={false}/>
                <Tooltip contentStyle={{ border: "1px solid #E4E5E1", borderRadius: 8, fontSize: 12 }}/>
                <Line type="monotone" dataKey="tr1" name="TR-01" stroke="#657E8B" strokeWidth={2} dot={false}/>
                <Line type="monotone" dataKey="tr2" name="TR-02" stroke="#C27A48" strokeWidth={2.5} dot={false}/>
                <Line type="monotone" dataKey="tr3" name="TR-03" stroke="#789783" strokeWidth={2} dot={false}/>
              </LineChart>
            </ResponsiveContainer></div>
            <div className="chart-legend"><span><i className="legend-blue"/>TR-01</span><span><i className="legend-orange"/>TR-02</span><span><i className="legend-green"/>TR-03</span><span className="muted">Illustrative sample telemetry</span></div>
          </section>
          <section className="panel">
            <div className="panel-heading"><div><h2>Recent incidents</h2><p>Events requiring operational awareness</p></div><button className="text-button" onClick={() => setPage("Batches")}>View batches</button></div>
            <div className="incident-row"><div className="incident-icon warning"><AlertTriangle size={17}/></div><div className="incident-copy"><strong>Temperature above threshold</strong><span>TR-02 · B-003 · Simulated excursion</span></div><time>14:20</time><Status tone="warning">Review</Status></div>
            <div className="incident-row"><div className="incident-icon neutral"><Warehouse size={17}/></div><div className="incident-copy"><strong>Warehouse monitoring cycle completed</strong><span>WH-02 · Routine sensor update</span></div><time>14:12</time><Status tone="success">Recorded</Status></div>
          </section>
        </>}

        {page === "Batches" && <section className="panel">
          <div className="panel-heading"><div><h2>Batch register</h2><p>Illustrative batch records for the prototype</p></div>
            <select value={riskFilter} onChange={e => setRiskFilter(e.target.value)}><option>All</option><option>Critical</option><option>High</option><option>Low</option></select>
          </div>
          <div className="table-scroll"><table><thead><tr><th>Batch</th><th>Product</th><th>Asset</th><th>Temperature</th><th>Risk</th><th>Status</th><th>Updated</th></tr></thead>
            <tbody>{filteredBatches.map(b => <tr key={b.id} className={selectedBatch === b.id ? "selected-row" : ""} onClick={() => setSelectedBatch(b.id)}>
              <td><strong>{b.id}</strong></td><td>{b.name}</td><td>{b.asset}</td><td>{b.temperature.toFixed(1)}°C</td><td><Status tone={b.risk === "Critical" ? "warning" : b.risk === "High" ? "high" : "success"}>{b.risk}</Status></td><td>{b.status}</td><td>{b.updated}</td>
            </tr>)}</tbody></table></div>
          <div className="selected-detail"><strong>Selected batch: {selectedBatch}</strong><span>Batch detail panel is planned for the next frontend iteration.</span></div>
        </section>}

        {page === "Fleet" && <section className="panel"><div className="panel-heading"><div><h2>Vehicle register</h2><p>Refrigerated fleet status</p></div></div>
          {[["TR-01","WH-01 → DL-02","7.2°C","Operational","success"],["TR-02","WH-01 → DL-05","10.0°C","Temperature alert","warning"],["TR-03","WH-02 → DL-04","5.1°C","Operational","success"]].map(v => <div className="fleet-row" key={v[0]}><div className="fleet-symbol"><Truck size={19}/></div><div className="fleet-copy"><strong>{v[0]}</strong><span>{v[1]}</span></div><strong className="fleet-temp">{v[2]}</strong><Status tone={v[4]}>{v[3]}</Status></div>)}
        </section>}

        {page === "AI agents" && <section className="panel"><div className="panel-heading"><div><h2>Workflow stages</h2><p>LangGraph multi-agent pipeline</p></div></div>
          {["Monitoring Agent","Temperature Risk Assessment","Inventory Prioritisation","Recovery Planning","Execution & Verification"].map((name, i) => <div className="agent-row" key={name}><span className="agent-number">0{i+1}</span><div className="agent-copy"><strong>{name}</strong><span>{["Collects sensor telemetry","Evaluates batch risk and exposure","Ranks vulnerable inventory","Checks recovery options and constraints","Runs approved recovery and verifies readings"][i]}</span></div><Status tone={i === 4 ? "warning" : "success"}>{i === 4 ? "Approval gated" : "Implemented"}</Status></div>)}
        </section>}

        {page === "Approvals" && <section className="panel approval-panel">
          <div className="panel-heading"><div><h2>Recovery decision</h2><p>Connect to an existing paused workflow by its thread ID.</p></div><Status tone="warning">Operator action</Status></div>
          <label className="field-label" htmlFor="thread">Workflow thread ID</label>
          <div className="lookup-row"><input id="thread" value={threadId} onChange={e => setThreadId(e.target.value)} placeholder="e.g. batch-demo-18-real"/><button className="primary-button" onClick={loadWorkflow} disabled={busy || !threadId.trim()}><RefreshCw size={15}/> Load workflow</button></div>
          {workflowError && <div className="error-message">{workflowError}</div>}
          {workflow && <div className="workflow-result"><div className="result-heading"><strong>Workflow response</strong><Status tone="success">Loaded</Status></div><pre>{JSON.stringify(workflow, null, 2)}</pre></div>}
          <div className="approval-note"><strong>API connection</strong><span>Approval actions call the Day 18 endpoint and require a valid paused workflow thread. No demo approval is sent automatically.</span></div>
          <label className="field-label" htmlFor="note">Decision note</label>
          <textarea id="note" value={decisionNote} onChange={e => setDecisionNote(e.target.value)} rows={3}/>
          <div className="decision-actions"><button className="primary-button" disabled={busy || !threadId.trim()} onClick={() => submitDecision(true)}><CheckCircle2 size={16}/> Approve recovery</button><button className="secondary-button" disabled={busy || !threadId.trim()} onClick={() => submitDecision(false)}>Reject recovery</button></div>
          <p className="help-text">Only use this with a workflow that is currently waiting for an operator decision.</p>
        </section>}
        <footer>ColdChain Guardian <span>·</span> Prototype build · Sample dashboard values are illustrative</footer>
      </div>
    </main>
  </div>;
}