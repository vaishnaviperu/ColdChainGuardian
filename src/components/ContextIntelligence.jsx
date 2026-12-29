import React, { useEffect, useState } from "react";
import {
  CloudSun, Droplets, Wind, CloudRain, MapPin,
  Route, RefreshCw, Clock3, Thermometer, Activity,
  ShieldAlert, CheckCircle2, AlertCircle, Gauge
} from "lucide-react";
import BengaluruMap from "./BengaluruMap";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const warehouses = [
  { id: "WH-01", name: "North-West Cold Store · Yeshwanthpur" },
  { id: "WH-02", name: "East Cold Store · Whitefield" },
];

const deliveries = [
  { id: "DL-01", name: "North Medical Centre · Hebbal" },
  { id: "DL-02", name: "East Medical Centre · Indiranagar" },
  { id: "DL-03", name: "South Medical Centre · Jayanagar" },
  { id: "DL-04", name: "Central Medical Centre · Koramangala" },
  { id: "DL-05", name: "South-East Medical Centre · Electronic City" },
];

const initialReading = {
  batch_id: "BATCH-DEMO-01",
  asset_id: "TR-01",
  temperature: "7.5",
  excursion_duration_min: "0",
  cumulative_exposure_c_min: "0",
  temperature_rate: "0",
  anomaly_probability: "0.2",
  cooling_on: true,
  door_open: false,
};

function WeatherMetric({ icon: Icon, label, value, unit }) {
  return (
    <article className="context-weather-card">
      <div className="context-weather-icon"><Icon size={19} /></div>
      <span>{label}</span>
      <strong>{value ?? "—"}{value != null ? unit : ""}</strong>
    </article>
  );
}

function RiskMetric({ label, score, level, maximum, description }) {
  const safeScore = Number.isFinite(Number(score)) ? Number(score) : 0;
  return (
    <article className="risk-metric-card">
      <div className="risk-metric-top">
        <span>{label}</span>
        <strong>{level || "—"}</strong>
      </div>
      <div className="risk-score-line">
        <strong>{score ?? "—"}</strong>
        <span> / {maximum}</span>
      </div>
      <div className="risk-meter">
        <div style={{ width: `${Math.max(0, Math.min(100, safeScore / maximum * 100))}%` }} />
      </div>
      <p>{description}</p>
    </article>
  );
}

function humanizeReason(value) {
  return String(value || "")
    .toLowerCase()
    .replaceAll("_", " ")
    .replace(/\b\w/g, letter => letter.toUpperCase());
}

export default function ContextIntelligence() {
  const [weather, setWeather] = useState(null);
  const [route, setRoute] = useState(null);
  const [origin, setOrigin] = useState("WH-01");
  const [destination, setDestination] = useState("DL-01");
  const [weatherLoading, setWeatherLoading] = useState(false);
  const [routeLoading, setRouteLoading] = useState(false);
  const [weatherError, setWeatherError] = useState("");
  const [routeError, setRouteError] = useState("");

  const [reading, setReading] = useState(initialReading);
  const [assessment, setAssessment] = useState(null);
  const [assessmentLoading, setAssessmentLoading] = useState(false);
  const [assessmentError, setAssessmentError] = useState("");

  async function loadWeather() {
    setWeatherLoading(true);
    setWeatherError("");
    try {
      const response = await fetch(`${API}/api/v1/context/weather`);
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Weather request failed");
      setWeather(body);
    } catch (error) {
      setWeatherError(error.message || "Weather request failed");
    } finally {
      setWeatherLoading(false);
    }
  }

  async function loadRoute() {
    setRouteLoading(true);
    setRouteError("");
    try {
      const params = new URLSearchParams({ origin, destination });
      const response = await fetch(`${API}/api/v1/context/route?${params}`);
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail || "Route request failed");
      setRoute(body);
    } catch (error) {
      setRouteError(error.message || "Route request failed");
      setRoute(null);
    } finally {
      setRouteLoading(false);
    }
  }

  useEffect(() => {
    loadWeather();
  }, []);

  useEffect(() => {
    loadRoute();
  }, [origin, destination]);

  function updateReading(field, value) {
    setReading(current => ({ ...current, [field]: value }));
  }

  async function runAssessment(event) {
    event.preventDefault();
    setAssessmentLoading(true);
    setAssessmentError("");
    setAssessment(null);

    const numericFields = [
      "temperature",
      "excursion_duration_min",
      "cumulative_exposure_c_min",
      "temperature_rate",
      "anomaly_probability",
    ];

    const sensorReading = {
      batch_id: reading.batch_id.trim(),
      asset_id: reading.asset_id.trim(),
      cooling_on: reading.cooling_on,
      door_open: reading.door_open,
    };

    for (const field of numericFields) {
      sensorReading[field] = Number(reading[field]);
    }

    try {
      const response = await fetch(`${API}/api/v1/context/assess`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          reading: sensorReading,
          origin,
          destination,
        }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = typeof body.detail === "string"
          ? body.detail
          : Array.isArray(body.detail)
            ? body.detail.map(item => item.msg).join("; ")
            : "Context assessment request failed";
        throw new Error(detail);
      }
      setAssessment(body);
    } catch (error) {
      setAssessmentError(error.message || "Could not complete assessment");
    } finally {
      setAssessmentLoading(false);
    }
  }

  const selectedOrigin = warehouses.find(item => item.id === origin);
  const selectedDestination = deliveries.find(item => item.id === destination);
  const sensor = assessment?.sensor_assessment;
  const context = assessment?.context_assessment;
  const sensorReasons = sensor?.reason_codes || [];
  const contextReasons = context?.reason_codes || [];

  return (
    <div className="context-page">
      <section className="context-intro">
        <div>
          <div className="context-section-label">EXTERNAL OPERATIONAL CONTEXT</div>
          <h2>Bengaluru Network Intelligence</h2>
          <p>
            Weather forecasts and road-network estimates supporting
            simulated cold-chain planning.
          </p>
        </div>
        <span className="context-source-tag">
          <Activity size={14} /> External context enabled
        </span>
      </section>

      <section className="context-section">
        <div className="context-section-heading">
          <div>
            <h2><CloudSun size={18} /> Weather intelligence</h2>
            <p>Next available forecast record from Open-Meteo.</p>
          </div>
          <button className="secondary-button" onClick={loadWeather} disabled={weatherLoading}>
            <RefreshCw size={14} />
            {weatherLoading ? "Loading..." : "Refresh"}
          </button>
        </div>

        {weatherError && <div className="error-message">{weatherError}</div>}
        {weather && (
          <>
            <div className="context-weather-grid">
              <WeatherMetric icon={Thermometer} label="Ambient temperature" value={weather.temperature_2m} unit="°C" />
              <WeatherMetric icon={Droplets} label="Relative humidity" value={weather.relative_humidity_2m} unit="%" />
              <WeatherMetric icon={CloudRain} label="Precipitation" value={weather.precipitation} unit=" mm" />
              <WeatherMetric icon={Wind} label="Wind speed" value={weather.wind_speed_10m} unit=" km/h" />
            </div>
            <div className="context-data-note">
              <span>Forecast time: {weather.time?.replace("T", " ")}</span>
              <span>Source: {weather.source}</span>
              <span>Forecast, not a live sensor observation</span>
            </div>
          </>
        )}
        {!weather && !weatherError && <p className="context-empty">Loading weather forecast...</p>}
      </section>

      <section className="context-section">
        <div className="context-section-heading">
          <div>
            <h2><MapPin size={18} /> Bengaluru logistics network</h2>
            <p>Representative simulated warehouses and delivery locations.</p>
          </div>
          <span className="context-source-tag">7 network locations</span>
        </div>
        <div className="context-map-legend">
          <span><i className="map-dot warehouse-dot" /> Warehouses</span>
          <span><i className="map-dot delivery-dot" /> Delivery locations</span>
        </div>
        <BengaluruMap />
        <p className="context-map-note">
          Map tiles © OpenStreetMap contributors. Network points represent
          simulated locations, not verified facilities.
        </p>
      </section>

      <section className="context-section">
        <div className="context-section-heading">
          <div>
            <h2><Route size={18} /> Route intelligence</h2>
            <p>Estimated road distance and duration from OSRM.</p>
          </div>
          <span className="context-source-tag">OpenStreetMap · OSRM</span>
        </div>

        <div className="context-route-controls">
          <label>
            Origin warehouse
            <select value={origin} onChange={event => setOrigin(event.target.value)}>
              {warehouses.map(item => (
                <option key={item.id} value={item.id}>{item.id} · {item.name}</option>
              ))}
            </select>
          </label>
          <label>
            Delivery destination
            <select value={destination} onChange={event => setDestination(event.target.value)}>
              {deliveries.map(item => (
                <option key={item.id} value={item.id}>{item.id} · {item.name}</option>
              ))}
            </select>
          </label>
        </div>

        {routeError && <div className="error-message">{routeError}</div>}
        {routeLoading ? (
          <p className="context-empty">Calculating route estimate...</p>
        ) : route && (
          <div className="context-route-result">
            <div className="context-route-endpoints">
              <div><small>ORIGIN</small><strong>{selectedOrigin?.name}</strong></div>
              <Route size={20} />
              <div><small>DESTINATION</small><strong>{selectedDestination?.name}</strong></div>
            </div>
            <div className="context-route-metrics">
              <div><span>Road distance</span><strong>{route.distance_km} km</strong></div>
              <div><span>Estimated duration</span><strong><Clock3 size={16} /> {route.travel_minutes} min</strong></div>
            </div>
            <p className="context-data-note">
              OSRM routing estimate. Live traffic conditions are not included.
            </p>
          </div>
        )}
      </section>

      <section className="context-section">
        <div className="context-section-heading">
          <div>
            <h2><ShieldAlert size={18} /> Context-aware risk assessment</h2>
            <p>Assess a sensor snapshot alongside the selected weather forecast and route.</p>
          </div>
          <span className="context-source-tag">Experimental simulation</span>
        </div>

        <form className="risk-assessment-form" onSubmit={runAssessment}>
          <div className="risk-form-note">
            <AlertCircle size={16} />
            Enter a simulated sensor snapshot. These fields are not automatically read from a physical sensor.
          </div>

          <div className="risk-form-grid">
            <label>
              Batch ID
              <input required value={reading.batch_id} onChange={event => updateReading("batch_id", event.target.value)} />
            </label>
            <label>
              Asset ID
              <input required value={reading.asset_id} onChange={event => updateReading("asset_id", event.target.value)} />
            </label>
            <label>
              Temperature (°C)
              <input required type="number" step="0.1" value={reading.temperature} onChange={event => updateReading("temperature", event.target.value)} />
            </label>
            <label>
              Excursion duration (min)
              <input required type="number" min="0" step="0.1" value={reading.excursion_duration_min} onChange={event => updateReading("excursion_duration_min", event.target.value)} />
            </label>
            <label>
              Cumulative exposure (°C·min)
              <input required type="number" min="0" step="0.1" value={reading.cumulative_exposure_c_min} onChange={event => updateReading("cumulative_exposure_c_min", event.target.value)} />
            </label>
            <label>
              Temperature rate (°C/min)
              <input required type="number" step="0.01" value={reading.temperature_rate} onChange={event => updateReading("temperature_rate", event.target.value)} />
            </label>
            <label>
              ML anomaly probability (0–1)
              <input required type="number" min="0" max="1" step="0.01" value={reading.anomaly_probability} onChange={event => updateReading("anomaly_probability", event.target.value)} />
            </label>
          </div>

          <div className="risk-toggle-row">
            <label><input type="checkbox" checked={reading.cooling_on} onChange={event => updateReading("cooling_on", event.target.checked)} /> Refrigeration running</label>
            <label><input type="checkbox" checked={reading.door_open} onChange={event => updateReading("door_open", event.target.checked)} /> Door open</label>
          </div>

          <div className="risk-assessment-actions">
            <button className="primary-button" type="submit" disabled={assessmentLoading || routeLoading}>
              <Gauge size={15} />
              {assessmentLoading ? "Assessing..." : "Run context assessment"}
            </button>
            <span>Route: {origin} → {destination}</span>
          </div>
        </form>

        {assessmentError && <div className="error-message">{assessmentError}</div>}

        {assessment && (
          <div className="risk-results">
            <div className="risk-results-heading">
              <div>
                <h3>Assessment result · {assessment.batch_id}</h3>
                <p>Sensor condition and operational context are evaluated independently.</p>
              </div>
              <span className="context-source-tag"><CheckCircle2 size={14} /> Assessment complete</span>
            </div>

            <div className="risk-results-grid">
              <RiskMetric
                label="Sensor risk"
                score={sensor?.risk_score}
                level={sensor?.risk_level}
                maximum={100}
                description="Deterministic score from the submitted sensor and exposure fields."
              />
              <RiskMetric
                label="Operational context"
                score={context?.context_score}
                level={context?.context_level}
                maximum={50}
                description="Experimental indicator from ambient weather and estimated route duration."
              />
            </div>

            <div className="risk-result-details">
              <div>
                <h4>Sensor assessment</h4>
                <p className="risk-action-text">{humanizeReason(sensor?.recommended_action)}</p>
                <ul>
                  {sensorReasons.map(reason => <li key={reason}>{humanizeReason(reason)}</li>)}
                </ul>
              </div>
              <div>
                <h4>Operational context factors</h4>
                <ul>
                  {contextReasons.map(reason => <li key={reason}>{humanizeReason(reason)}</li>)}
                </ul>
                <p className="risk-context-summary">
                  Weather: {assessment.weather_context?.ambient_temperature_c ?? "—"}°C ambient ·{" "}
                  {assessment.weather_context?.relative_humidity_percent ?? "—"}% humidity
                  <br />
                  Route: {assessment.route_context?.distance_km ?? "—"} km ·{" "}
                  {assessment.route_context?.estimated_duration_minutes ?? "—"} min estimated
                </p>
              </div>
            </div>

            <div className="risk-interpretation">
              <AlertCircle size={16} />
              <span>{assessment.interpretation}</span>
            </div>
            <p className="context-data-note">
              Weather source: forecast · Route source: OSRM · Live traffic: unavailable
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
