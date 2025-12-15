import React, { FormEvent, useEffect, useState } from "react";
import { ToolRegistry } from "./components/ToolRegistry";
import { UserGuide } from "./components/UserGuide";

type WorkflowDefinition = {
  id: string;
  name: string;
  owner_team: string;
  description?: string | null;
  risk_tier?: string | null;
  tags: string[];
};

const apiBase = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export default function App() {
  const [items, setItems] = useState<WorkflowDefinition[]>([]);
  const [runs, setRuns] = useState<any[]>([]);
  const [approvals, setApprovals] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [runSubmitting, setRunSubmitting] = useState(false);
  const [form, setForm] = useState({
    name: "",
    owner_team: "",
    description: "",
    risk_tier: "",
    tags: "",
  });
  const [runForm, setRunForm] = useState({
    definition_id: "",
    version: "1",
    params: "{}",
    scope: "{}",
  });
  const [scheduleForm, setScheduleForm] = useState({
    name: "",
    definition_id: "",
    version: "1",
    type: "one_time",
    overlap_policy: "skip",
    params: "{}",
    scope: "{}",
    cron_expr: "",
    interval_seconds: "",
  });

  const fetchWorkflows = async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(`${apiBase}/api/workflows`);
      if (!resp.ok) throw new Error(`Failed to load (${resp.status})`);
      const data = await resp.json();
      setItems(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const fetchRuns = async () => {
    try {
      const resp = await fetch(`${apiBase}/api/runs`);
      if (!resp.ok) throw new Error(`Failed to load runs (${resp.status})`);
      const data = await resp.json();
      setRuns(data);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const fetchApprovals = async () => {
    try {
      const resp = await fetch(`${apiBase}/api/approvals`);
      if (!resp.ok) throw new Error(`Failed to load approvals (${resp.status})`);
      const data = await resp.json();
      setApprovals(data);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const fetchSchedules = async () => {
    try {
      const resp = await fetch(`${apiBase}/api/schedules`);
      if (!resp.ok) throw new Error(`Failed to load schedules (${resp.status})`);
      const data = await resp.json();
      setSchedules(data);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        name: form.name,
        owner_team: form.owner_team,
        description: form.description || null,
        risk_tier: form.risk_tier || null,
        tags: form.tags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      };
      const resp = await fetch(`${apiBase}/api/workflows`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) throw new Error(`Create failed (${resp.status})`);
      setForm({ name: "", owner_team: "", description: "", risk_tier: "", tags: "" });
      await fetchWorkflows();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleRunSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setRunSubmitting(true);
    setError(null);
    try {
      const scope = runForm.scope ? JSON.parse(runForm.scope) : {};
      const params = runForm.params ? JSON.parse(runForm.params) : {};
      const versionNumber = Number(runForm.version || "1");
      const respVersions = await fetch(`${apiBase}/api/workflows/${runForm.definition_id}/versions/${versionNumber}`);
      if (!respVersions.ok) throw new Error(`Version lookup failed (${respVersions.status})`);
      const versionBody = await respVersions.json();
      const resp = await fetch(`${apiBase}/api/runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          workflow_definition_id: runForm.definition_id,
          workflow_version_id: versionBody.id,
          scope,
          params,
        }),
      });
      if (!resp.ok) throw new Error(`Run create failed (${resp.status})`);
      await fetchRuns();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setRunSubmitting(false);
    }
  };

  const handleScheduleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const scope = scheduleForm.scope ? JSON.parse(scheduleForm.scope) : {};
      const params = scheduleForm.params ? JSON.parse(scheduleForm.params) : {};
      const versionNumber = Number(scheduleForm.version || "1");
      const versionResp = await fetch(
        `${apiBase}/api/workflows/${scheduleForm.definition_id}/versions/${versionNumber}`
      );
      if (!versionResp.ok) throw new Error(`Version lookup failed (${versionResp.status})`);
      const versionBody = await versionResp.json();
      const resp = await fetch(`${apiBase}/api/schedules`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: scheduleForm.name,
          owner_team: undefined,
          workflow_definition_id: scheduleForm.definition_id,
          workflow_version_id: versionBody.id,
          scope,
          params,
          type: scheduleForm.type,
          overlap_policy: scheduleForm.overlap_policy,
          cron_expr: scheduleForm.cron_expr || null,
          interval_seconds: scheduleForm.interval_seconds ? Number(scheduleForm.interval_seconds) : null,
        }),
      });
      if (!resp.ok) throw new Error(`Schedule create failed (${resp.status})`);
      setScheduleForm({
        name: "",
        definition_id: "",
        version: "1",
        type: "one_time",
        overlap_policy: "skip",
        params: "{}",
        scope: "{}",
        cron_expr: "",
        interval_seconds: "",
      });
      await fetchSchedules();
    } catch (err: any) {
      setError(err.message);
    }
  };

  useEffect(() => {
    fetchWorkflows();
    fetchRuns();
    fetchApprovals();
    fetchSchedules();
  }, []);

  return (
    <main style={{ padding: "1.5rem", fontFamily: "Inter, system-ui, sans-serif" }}>
      <h1>Workflow Catalog</h1>
      <p>Browse workflow definitions and their owners.</p>

      <section style={{ marginBottom: "1.5rem" }}>
        <h2>Create Workflow Definition</h2>
        <form onSubmit={handleSubmit} style={{ display: "grid", gap: "0.5rem", maxWidth: "480px" }}>
          <label>
            Name
            <input
              aria-label="name"
              required
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
            />
          </label>
          <label>
            Owner Team
            <input
              aria-label="owner_team"
              required
              value={form.owner_team}
              onChange={(e) => setForm((f) => ({ ...f, owner_team: e.target.value }))}
            />
          </label>
          <label>
            Description
            <input
              aria-label="description"
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
            />
          </label>
          <label>
            Risk Tier
            <input
              aria-label="risk_tier"
              value={form.risk_tier}
              onChange={(e) => setForm((f) => ({ ...f, risk_tier: e.target.value }))}
            />
          </label>
          <label>
            Tags (comma separated)
            <input
              aria-label="tags"
              value={form.tags}
              onChange={(e) => setForm((f) => ({ ...f, tags: e.target.value }))}
            />
          </label>
          <button type="submit" disabled={submitting}>
            {submitting ? "Saving..." : "Create"}
          </button>
        </form>
      </section>

      <button onClick={fetchWorkflows} disabled={loading} style={{ marginBottom: "1rem" }}>
        {loading ? "Refreshing..." : "Refresh"}
      </button>
      {error && <div style={{ color: "red" }}>Error: {error}</div>}
      {items.length === 0 && !loading && <div>No workflows yet.</div>}
      <ul>
        {items.map((wf) => (
          <li key={wf.id} style={{ marginBottom: "0.5rem" }}>
            <strong>{wf.name}</strong> — {wf.owner_team}
            {wf.risk_tier ? ` (risk: ${wf.risk_tier})` : ""} {wf.description ? `— ${wf.description}` : ""}
            {wf.tags?.length ? <span> — tags: {wf.tags.join(", ")}</span> : null}
          </li>
        ))}
      </ul>

      <section style={{ marginTop: "2rem" }}>
        <h2>Run Now</h2>
        <form onSubmit={handleRunSubmit} style={{ display: "grid", gap: "0.5rem", maxWidth: "480px" }}>
          <label>
            Workflow Definition ID
            <input
              aria-label="definition_id"
              required
              value={runForm.definition_id}
              onChange={(e) => setRunForm((f) => ({ ...f, definition_id: e.target.value }))}
            />
          </label>
          <label>
            Version
            <input
              aria-label="version"
              required
              value={runForm.version}
              onChange={(e) => setRunForm((f) => ({ ...f, version: e.target.value }))}
            />
          </label>
          <label>
            Scope (JSON)
            <textarea
              aria-label="scope"
              rows={3}
              value={runForm.scope}
              onChange={(e) => setRunForm((f) => ({ ...f, scope: e.target.value }))}
            />
          </label>
          <label>
            Params (JSON)
            <textarea
              aria-label="params"
              rows={3}
              value={runForm.params}
              onChange={(e) => setRunForm((f) => ({ ...f, params: e.target.value }))}
            />
          </label>
          <button type="submit" disabled={runSubmitting}>
            {runSubmitting ? "Submitting..." : "Start Run"}
          </button>
        </form>
        <div style={{ marginTop: "1rem" }}>
          <h3>Recent Runs</h3>
          {runs.length === 0 && <div>No runs yet.</div>}
          <ul>
            {runs.map((r) => (
              <li key={r.id}>
                {r.id} — status: {r.status}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section style={{ marginTop: "2rem" }}>
        <h2>Approvals Inbox</h2>
        {approvals.length === 0 && <div>No approvals.</div>}
        <ul>
          {approvals.map((a) => (
            <li key={a.id}>
              {a.gate_name} — status: {a.status} — run: {a.workflow_run_id}
            </li>
          ))}
        </ul>
      </section>

      <section style={{ marginTop: "2rem" }}>
        <h2>Schedules</h2>
        <form onSubmit={handleScheduleSubmit} style={{ display: "grid", gap: "0.5rem", maxWidth: "480px" }}>
          <label>
            Name
            <input
              aria-label="schedule_name"
              required
              value={scheduleForm.name}
              onChange={(e) => setScheduleForm((f) => ({ ...f, name: e.target.value }))}
            />
          </label>
          <label>
            Workflow Definition ID
            <input
              aria-label="schedule_definition_id"
              required
              value={scheduleForm.definition_id}
              onChange={(e) => setScheduleForm((f) => ({ ...f, definition_id: e.target.value }))}
            />
          </label>
          <label>
            Version
            <input
              aria-label="schedule_version"
              required
              value={scheduleForm.version}
              onChange={(e) => setScheduleForm((f) => ({ ...f, version: e.target.value }))}
            />
          </label>
          <label>
            Type
            <select
              aria-label="schedule_type"
              value={scheduleForm.type}
              onChange={(e) => setScheduleForm((f) => ({ ...f, type: e.target.value }))}
            >
              <option value="one_time">one_time</option>
              <option value="cron">cron</option>
              <option value="interval">interval</option>
            </select>
          </label>
          <label>
            Overlap Policy
            <select
              aria-label="schedule_overlap_policy"
              value={scheduleForm.overlap_policy}
              onChange={(e) => setScheduleForm((f) => ({ ...f, overlap_policy: e.target.value }))}
            >
              <option value="skip">skip</option>
              <option value="buffer">buffer</option>
              <option value="cancel_old">cancel_old</option>
              <option value="allow_all">allow_all</option>
            </select>
          </label>
          <label>
            Cron Expr (for cron)
            <input
              aria-label="schedule_cron"
              value={scheduleForm.cron_expr}
              onChange={(e) => setScheduleForm((f) => ({ ...f, cron_expr: e.target.value }))}
            />
          </label>
          <label>
            Interval Seconds (for interval)
            <input
              aria-label="schedule_interval"
              value={scheduleForm.interval_seconds}
              onChange={(e) => setScheduleForm((f) => ({ ...f, interval_seconds: e.target.value }))}
            />
          </label>
          <label>
            Scope (JSON)
            <textarea
              aria-label="schedule_scope"
              rows={3}
              value={scheduleForm.scope}
              onChange={(e) => setScheduleForm((f) => ({ ...f, scope: e.target.value }))}
            />
          </label>
          <label>
            Params (JSON)
            <textarea
              aria-label="schedule_params"
              rows={3}
              value={scheduleForm.params}
              onChange={(e) => setScheduleForm((f) => ({ ...f, params: e.target.value }))}
            />
          </label>
          <button type="submit">Create Schedule</button>
        </form>
        <div style={{ marginTop: "1rem" }}>
          {schedules.length === 0 && <div>No schedules.</div>}
          <ul>
            {schedules.map((s) => (
              <li key={s.id}>
                {s.name} — {s.type} — state: {s.state}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <ToolRegistry />
      <UserGuide />
    </main>
  );
}

