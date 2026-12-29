import React, { useEffect, useMemo, useState } from "react";
import "./day20.css";
import "./day21.css";
import {
  Activity, AlertTriangle, Bell, CheckCircle2, ChevronRight, ClipboardCheck,
  LayoutDashboard, Menu, Package, RefreshCw, Truck, Warehouse, X, Play,
  Thermometer, MapPin, Clock3
} from "lucide-react";
import {
  CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis
} from "recharts";
import "./day27.css";
import "./day28.css";
import ContextIntelligence from "./components/ContextIntelligence";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const payload = {
  batch_id: "BATCH-API-20",
  batch_context: {
    quantity: 20, temperature_class: "CHILLED", delivery_deadline_min: 120,
    current_location: "WH-01", delivery_location: "DL-05", available_quantity: 20,
    required_quantity: 20, expiry_remaining_min: 3000, anomaly_probability: .82,
    additional_exposure_c_min: 0, additional_excursion_duration_min: 0
  },
  sensor_readings: [
    { temperature_c: 10, dt_min: 2 }, { temperature_c: 9.5, dt_min: 2 },
    { temperature_c: 8.5, dt_min: 2 }
  ],
  recovery_options: [
    {
      resource_id: "TR-01", action: "REROUTE", available_capacity: 30,
      estimated_duration_min: 60, estimated_cost: 10, estimated_risk_reduction: 80,
      compatible_temperature_classes: ["CHILLED"], available: true,
      origin: "WH-01", destination: "DL-05"
    },
    {
      resource_id: "TR-02", action: "TRANSFER", available_capacity: 15,
      estimated_duration_min: 30, estimated_cost: 5, estimated_risk_reduction: 70,
      compatible_temperature_classes: ["CHILLED"], available: true,
      origin: "WH-01", destination: "DL-05"
    }
  ],
  post_action_readings: [
    { temperature_c: 7.5 }, { temperature_c: 6.8 }, { temperature_c: 6.2 }
  ]
};

const nav = [
  ["Overview", LayoutDashboard], ["Batches", Package], ["Fleet", Truck],
  ["Warehouses", Warehouse], ["AI agents", Activity], ["Approvals", ClipboardCheck],["Context Intelligence", MapPin]
];
const tone = value =>
  /CRITICAL|HIGH|REQUIRED|ALERT|EXCURSION|FAILURE/i.test(value || "") ? "warning" :
  /LOW|VERIFIED|COMPLETE|STABLE|NORMAL|DELIVERED/i.test(value || "") ? "success" : "neutral";

function Tag({ children, kind = "neutral" }) {
  return <span className={`status status-${kind}`}>{children}</span>;
}
function Metric({ v, l, n }) {
  return <section className="metric"><div className="metric-value">{v ?? "—"}</div><div className="metric-label">{l}</div><div className="metric-note">{n || ""}</div></section>;
}
function DataTable({ headers, rows, empty }) {
  return <div className="table-scroll"><table><thead><tr>{headers.map(h => <th key={h}>{h}</th>)}</tr></thead>
    <tbody>{rows.length ? rows : <tr><td colSpan={headers.length}>{empty}</td></tr>}</tbody></table></div>;
}

export default function App() {
  const [page, setPage] = useState("Overview");
  const [mobile, setMobile] = useState(false);
  const [api, setApi] = useState("checking");
  const [thread, setThread] = useState("batch-demo-20");
  const [wf, setWf] = useState(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("Recovery plan reviewed and approved by operator");
  const [busy, setBusy] = useState(false);
  const [simStatus, setSimStatus] = useState(null);
  const [fleet, setFleet] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [batches, setBatches] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [truckReadings, setTruckReadings] = useState([]);

  async function request(path, options) {
    const response = await fetch(API + path, options);
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = Array.isArray(body.detail) ? body.detail.map(x => x.msg).join("; ") : body.detail;
      throw new Error(detail || `Request failed (${response.status})`);
    }
    return body;
  }

  async function loadSimulationData() {
    const [status, fleetData, warehouseData, batchData, incidentData, telemetryData] =
      await Promise.all([
        request("/api/v1/simulation/status"),
        request("/api/v1/fleet"),
        request("/api/v1/warehouses"),
        request("/api/v1/batches"),
        request("/api/v1/incidents"),
        request("/api/v1/telemetry/trucks?limit=5000")
      ]);
    setSimStatus(status);
    setFleet(fleetData.items || []);
    setWarehouses(warehouseData.items || []);
    setBatches(batchData.items || []);
    setIncidents(incidentData.items || []);
    setTruckReadings(telemetryData.items || []);
  }

  useEffect(() => {
    request("/health").then(() => {
      setApi("online");
      return loadSimulationData();
    }).catch(() => setApi("offline"));
  }, []);

  const d = wf?.data || {};
  const risk = d.risk_assessment || {};
  const priority = d.prioritisation?.[0];
  const plan = d.recovery_plan || {};
  const choice = plan.selected_option;
  const alternatives = plan.alternatives || [];
  const status = wf?.workflow_status || d.workflow_status || "No workflow loaded";
  const waiting = status === "AWAITING_OPERATOR_APPROVAL";

  const chartData = useMemo(() => {
    const byTime = new Map();
    for (const row of truckReadings) {
      const key = row.time_min;
      if (!byTime.has(key)) byTime.set(key, { time: `${Number(key).toFixed(0)} min` });
      byTime.get(key)[row.truck_id] = row.temperature_c;
    }
    return [...byTime.values()].sort((a, b) =>
      Number.parseFloat(a.time) - Number.parseFloat(b.time)
    );
  }, [truckReadings]);

  async function runWorkflow(kind, approved) {
    setBusy(true); setError("");
    try {
      if (!thread.trim()) throw new Error("Enter a workflow thread ID.");
      let body;
      if (kind === "start") {
        body = await request(`/api/v1/workflows/${encodeURIComponent(thread)}/start`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
      } else if (kind === "load") {
        body = await request(`/api/v1/workflows/${encodeURIComponent(thread)}`);
      } else {
        body = await request(`/api/v1/workflows/${encodeURIComponent(thread)}/decision`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ approved, note })
        });
      }
      setWf(body);
      if (kind === "start") setPage("Overview");
    } catch (e) {
      setError(e.message || "API request failed");
    } finally {
      setBusy(false);
    }
  }

  async function startSimulation() {
    setBusy(true); setError("");
    try {
      await request("/api/v1/simulation/start", { method: "POST" });
      await loadSimulationData();
    } catch (e) {
      setError(e.message || "Simulation could not start");
    } finally {
      setBusy(false);
    }
  }

  async function refreshSimulation() {
    setBusy(true); setError("");
    try { await loadSimulationData(); }
    catch (e) { setError(e.message || "Could not refresh simulation data"); }
    finally { setBusy(false); }
  }

  const pageDescription = {
    Overview: "Operational summary backed by recorded SimPy telemetry.",
    Batches: "All simulated pharmaceutical batches and their exposure history.",
    Fleet: "Three refrigerated vehicles and their recorded telemetry.",
    Warehouses: "Warehouse temperature, refrigeration and capacity monitoring.",
    "AI agents": "Agent workflow trace from the human-approved recovery workflow.",
    Approvals: "Start or load a workflow and review its recovery decision.",
    "Context Intelligence":"Weather, route and environmental context for Bengaluru cold-chain operations.",
  };

  return <div className="app-shell">
    <aside className={`sidebar ${mobile ? "sidebar-open" : ""}`}>
      <div className="brand">
        <div className="brand-mark"><Warehouse size={19} /></div>
        <div><strong>ColdChain Guardian</strong><small>PHARMACEUTICAL LOGISTICS</small></div>
        <button className="mobile-close" onClick={() => setMobile(false)}><X size={18} /></button>
      </div>
      <div className="nav-caption">WORKSPACE</div>
      <nav>{nav.map(([name, Icon]) =>
        <button key={name} className={`nav-item ${page === name ? "active" : ""}`}
          onClick={() => { setPage(name); setMobile(false); }}>
          <Icon size={17} /><span>{name}</span>{page === name && <ChevronRight size={15} className="nav-arrow" />}
        </button>)}</nav>
      <div className="sidebar-bottom">
        <div className="connection-label"><span className={`connection-dot ${api}`} />Backend {api}</div>
        <small>ColdChain Guardian · Day 27</small>
      </div>
    </aside>

    <main className="main-content">
      <header className="topbar">
        <button className="menu-button" onClick={() => setMobile(true)}><Menu size={20} /></button>
        <div className="breadcrumb">Operations <span>/</span> {page}</div>
        <div className="topbar-right"><span className="environment-label">SIMULATION</span><Bell size={18} /></div>
      </header>

      <div className="page-content">
        <div className="page-heading">
          <div><div className="eyebrow">COLD-CHAIN OPERATIONS</div><h1>{page}</h1><p>{pageDescription[page]}</p></div>
          <Tag kind={api === "online" ? "success" : "neutral"}>{api === "online" ? "API connected" : `API ${api}`}</Tag>
        </div>

        {page === "Overview" && <section className="day21-toolbar panel">
          <div className="day21-sim-copy">
            <strong>Simulation control</strong>
            <span>{simStatus?.completed
              ? `Completed · ${simStatus.simulated_time_min} simulated minutes · ${simStatus.truck_readings} truck readings`
              : simStatus?.started ? "Simulation is running." : "No telemetry run has been generated in this API session."}</span>
          </div>
          <div className="day21-actions">
            <button className="primary-button" disabled={busy || api !== "online" || simStatus?.completed}
              onClick={startSimulation}><Play size={15} /> Run simulation</button>
            <button className="secondary-button" disabled={busy || api !== "online"}
              onClick={refreshSimulation}><RefreshCw size={15} /> Refresh data</button>
          </div>
        </section>}
        {error && <div className="error-message day21-error">{error}</div>}

        {page === "Overview" && <>
          <div className="metric-grid">
            <Metric v={fleet.length || "—"} l="Refrigerated trucks" n="Configured fleet" />
            <Metric v={warehouses.length || "—"} l="Warehouses" n="Configured facilities" />
            <Metric v={batches.length || "—"} l="Tracked batches" n="Seeded simulation inventory" />
            <Metric v={incidents.length} l="Recorded incidents" n="From simulation event log" />
          </div>
          <section className="panel">
            <div className="panel-heading"><div><h2>Fleet temperature trace</h2>
              <p>{simStatus?.completed ? "Recorded SimPy sensor readings · simulated time" : "Run the simulation to populate this chart with recorded sensor readings."}</p></div>
              <span className="range-label">Illustrative chilled range: 2–8°C</span></div>
            <div className="chart-wrap">
              {chartData.length ? <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}><CartesianGrid stroke="#ECEDE9" vertical={false} />
                  <XAxis dataKey="time" /><YAxis domain={["auto", "auto"]} /><Tooltip />
                  <Line dataKey="TR-01" name="TR-01" stroke="#657e8b" dot={false} connectNulls />
                  <Line dataKey="TR-02" name="TR-02" stroke="#c27a48" dot={false} connectNulls />
                  <Line dataKey="TR-03" name="TR-03" stroke="#789783" dot={false} connectNulls />
                </LineChart></ResponsiveContainer> : <div className="day21-empty"><Thermometer size={22} /><span>No recorded temperature readings yet.</span></div>}
            </div>
          </section>
          <section className="panel">
            <div className="panel-heading"><div><h2>Recent incidents</h2><p>Faults and excursions from the simulation event log.</p></div></div>
            {incidents.length ? incidents.slice(-6).reverse().map((item, i) =>
              <div className="day21-incident" key={`${item.time_min}-${item.entity_id}-${i}`}>
                <AlertTriangle size={16} /><div><strong>{item.event_type.replaceAll("_", " ")}</strong>
                  <span>{item.entity_id} · {item.details}</span></div>
                <small>{item.time_min} min</small>
              </div>) : <p className="day21-muted">No incident records yet. Run the simulation to generate its event log.</p>}
          </section>
          {wf && <section className="panel">
            <div className="panel-heading"><div><h2>Recovery workflow</h2><p>Existing Day 18 operator workflow data.</p></div><Tag kind={tone(status)}>{status.replaceAll("_", " ")}</Tag></div>
            <div className="metric-grid"><Metric v={risk.risk_score?.toFixed?.(1)} l="Risk score" n={risk.risk_level} />
              <Metric v={priority?.priority_score?.toFixed?.(1)} l="Inventory priority" n={priority?.priority_band} />
              <Metric v={choice?.resource_id} l="Proposed resource" n={choice?.action} />
              <Metric v={choice?.estimated_duration_min != null ? `${choice.estimated_duration_min} min` : null} l="Estimated recovery" n={choice?.destination} /></div>
          </section>}
        </>}

        {page === "Fleet" && <section className="panel">
          <div className="panel-heading"><div><h2>Vehicle status</h2><p>Latest recorded reading for each configured truck.</p></div><Tag kind={simStatus?.completed ? "success" : "neutral"}>{simStatus?.completed ? "Run complete" : "Awaiting simulation"}</Tag></div>
          <DataTable headers={["Truck", "Current location", "Temperature", "Cooling", "Door", "Cargo", "Status"]}
            rows={fleet.map(t => <tr key={t.truck_id}><td><strong>{t.truck_id}</strong><small className="day21-cell-sub">{t.name}</small></td>
              <td><MapPin size={13} className="day21-inline-icon" />{t.location}</td>
              <td>{Number(t.temperature_c).toFixed(2)}°C</td><td><Tag kind={t.cooling_on ? "success" : "warning"}>{t.cooling_on ? "ON" : "OFF"}</Tag></td>
              <td>{t.door_open ? "Open" : "Closed"}</td><td>{t.load_units}/{t.capacity_units} units</td><td><Tag kind={tone(t.status)}>{t.status}</Tag></td></tr>)}
            empty="Run the simulation to load fleet telemetry." />
        </section>}

        {page === "Warehouses" && <section className="panel">
          <div className="panel-heading"><div><h2>Warehouse status</h2><p>Recorded temperature and inventory capacity.</p></div></div>
          <div className="day21-card-grid">{warehouses.map(w =>
            <article className="day21-data-card" key={w.warehouse_id}>
              <div className="day21-card-top"><Warehouse size={19} /><Tag kind={tone(w.status)}>{w.status}</Tag></div>
              <h3>{w.name}</h3><p>{w.warehouse_id} · {w.location}</p>
              <div className="day21-big-value">{Number(w.temperature_c).toFixed(2)}°C</div>
              <div className="day21-card-stats"><span>Capacity<strong>{w.used_capacity}/{w.capacity_units}</strong></span>
                <span>Available<strong>{w.available_capacity}</strong></span>
                <span>Refrigeration<strong>{w.refrigeration_on ? "ON" : "OFF"}</strong></span></div>
            </article>)}</div>
          {!warehouses.length && <p className="day21-muted">Run the simulation to load warehouse readings.</p>}
        </section>}

        {page === "Batches" && <section className="panel">
          <div className="panel-heading"><div><h2>Batch inventory</h2><p>All seeded batches, including delivered batches, with recorded exposure.</p></div></div>
          <DataTable headers={["Batch", "Product", "Qty", "Destination", "Status", "Exposure", "Excursion"]}
            rows={batches.map(b => <tr key={b.batch_id}><td><strong>{b.batch_id}</strong></td><td>{b.product_type}</td>
              <td>{b.quantity}</td><td>{b.destination_id}</td><td><Tag kind={tone(b.status)}>{b.status}</Tag></td>
              <td>{Number(b.cumulative_exposure_c_min).toFixed(2)} °C·min</td>
              <td>{Number(b.excursion_minutes).toFixed(1)} min</td></tr>)}
            empty="Run the simulation to load batch data." />
        </section>}

        {page === "AI agents" && <section className="panel">
          <div className="panel-heading"><div><h2>Workflow execution trace</h2><p>Stages reported by LangGraph.</p></div></div>
          {wf ? (wf.trace || d.trace || []).map((stage, i) =>
            <div className="agent-row" key={`${stage}-${i}`}><span className="agent-number">0{i + 1}</span>
              <div className="agent-copy"><strong>{stage.replaceAll("_", " ")}</strong><span>Reported by backend workflow</span></div>
              <Tag kind="success">Completed</Tag></div>) : <p>Load a workflow from Approvals to display its execution trace.</p>}
        </section>}

        {page === "Approvals" && <section className="panel approval-panel">
          <div className="panel-heading"><div><h2>Workflow controls</h2><p>Start the sample scenario or load a workflow by thread ID.</p></div>
            <Tag kind={waiting ? "warning" : "neutral"}>{waiting ? "Decision required" : "Workflow control"}</Tag></div>
          <label className="field-label" htmlFor="thread">Workflow thread ID</label>
          <input id="thread" value={thread} onChange={e => setThread(e.target.value)} placeholder="e.g. batch-demo-20" />
          <div className="decision-actions">
            <button className="primary-button" disabled={busy || api !== "online"} onClick={() => runWorkflow("start")}><Activity size={15} /> Start sample workflow</button>
            <button className="secondary-button" disabled={busy || api !== "online"} onClick={() => runWorkflow("load")}><RefreshCw size={15} /> Load existing</button>
          </div>
          {wf && <div className="workflow-result">
            <div className="result-heading"><strong>{d.batch_id || wf.thread_id}</strong><Tag kind={tone(status)}>{status.replaceAll("_", " ")}</Tag></div>
            {choice && <div className="approval-summary">{[
              ["Proposed action", `${choice.action} · ${choice.resource_id}`],
              ["Destination", choice.destination], ["Estimated duration", `${choice.estimated_duration_min} min`],
              ["Risk reduction estimate", choice.risk_reduction_score]
            ].map(([label, value]) => <div key={label}><span>{label}</span><strong>{value ?? "—"}</strong></div>)}</div>}
            {alternatives.map((alternative, i) => <div className="alternative-row" key={i}>
              <span>{alternative.resource_id} · {alternative.action}</span><Tag kind={alternative.feasible ? "success" : "warning"}>{alternative.feasible ? "Feasible" : "Rejected"}</Tag>
              <small>{(alternative.reasons || []).join(" ")}</small></div>)}
          </div>}
          <label className="field-label" htmlFor="note">Decision note</label>
          <textarea id="note" rows={3} value={note} onChange={e => setNote(e.target.value)} />
          <div className="decision-actions">
            <button className="primary-button" disabled={busy || !wf || !waiting} onClick={() => runWorkflow("decision", true)}><CheckCircle2 size={16} /> Approve recovery</button>
            <button className="secondary-button" disabled={busy || !wf || !waiting} onClick={() => runWorkflow("decision", false)}>Reject recovery</button>
          </div>
          <p className="help-text">Approval resumes the paused simulated workflow. It does not control real refrigeration equipment or release/discard pharmaceutical stock.</p>
        </section>}

        {page === "Context Intelligence" && <ContextIntelligence />}

        <footer>ColdChain Guardian · Day 27 · Recorded data from the SimPy software simulation; no physical sensors are connected.</footer>
      </div>
    </main>
  </div>;
}
