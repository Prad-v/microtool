import { FormEvent, useEffect, useState } from "react";
import "./index.css";
import ScriptsPage from "./components/ScriptsPage";

type WorkflowDefinition = {
  id: string;
  name: string;
  owner_team: string;
  description?: string | null;
  risk_tier?: string | null;
  tags: string[];
  script_id?: string | null;
  script_name?: string | null;
};

type Script = {
  id: string;
  name: string;
  description?: string | null;
  language: string;
};

type WorkflowRun = {
  id: string;
  status: string;
  workflow_definition_id: string;
  created_at?: string;
};

type Approval = {
  id: string;
  gate_name: string;
  status: string;
  workflow_run_id: string;
};

type Schedule = {
  id: string;
  name: string;
  type: string;
  state: string;
};

const apiBase = import.meta.env.VITE_API_BASE || "http://localhost:8000";

export default function App() {
  const [activeTab, setActiveTab] = useState<"workflows" | "runs" | "schedules" | "scripts">("workflows");
  const [items, setItems] = useState<WorkflowDefinition[]>([]);
  const [scripts, setScripts] = useState<Script[]>([]);
  const [runs, setRuns] = useState<WorkflowRun[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [runSubmitting, setRunSubmitting] = useState(false);
  const [form, setForm] = useState({
    name: "",
    owner_team: "",
    description: "",
    risk_tier: "",
    tags: "",
    script_id: "",
  });
  const [editingWorkflow, setEditingWorkflow] = useState<WorkflowDefinition | null>(null);
  const [editForm, setEditForm] = useState({
    description: "",
    risk_tier: "",
    tags: "",
    script_id: "",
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
      if (!resp.ok) throw new Error(`Failed to load workflows (${resp.status})`);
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

  const fetchScripts = async () => {
    try {
      const resp = await fetch(`${apiBase}/api/scripts`);
      if (resp.ok) {
        setScripts(await resp.json());
      }
    } catch (err) {
      console.error('Failed to fetch scripts:', err);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setSuccess(null);
    try {
      const payload = {
        name: form.name,
        owner_team: form.owner_team,
        description: form.description || null,
        risk_tier: form.risk_tier || null,
        tags: form.tags.split(",").map((t) => t.trim()).filter(Boolean),
        script_id: form.script_id || null,
      };
      const resp = await fetch(`${apiBase}/api/workflows`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) throw new Error(`Create failed (${resp.status})`);
      setForm({ name: "", owner_team: "", description: "", risk_tier: "", tags: "", script_id: "" });
      setSuccess("Workflow created successfully!");
      await fetchWorkflows();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const startEditWorkflow = (wf: WorkflowDefinition) => {
    setEditingWorkflow(wf);
    setEditForm({
      description: wf.description || "",
      risk_tier: wf.risk_tier || "",
      tags: wf.tags?.join(", ") || "",
      script_id: wf.script_id || "",
    });
  };

  const handleEditSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!editingWorkflow) return;
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        description: editForm.description || null,
        risk_tier: editForm.risk_tier || null,
        tags: editForm.tags.split(",").map((t) => t.trim()).filter(Boolean),
        script_id: editForm.script_id || null,
      };
      const resp = await fetch(`${apiBase}/api/workflows/${editingWorkflow.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) throw new Error(`Update failed (${resp.status})`);
      setEditingWorkflow(null);
      setSuccess("Workflow updated successfully!");
      await fetchWorkflows();
      setTimeout(() => setSuccess(null), 3000);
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
      setSuccess("Run started successfully!");
      await fetchRuns();
      setTimeout(() => setSuccess(null), 3000);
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
      const versionResp = await fetch(`${apiBase}/api/workflows/${scheduleForm.definition_id}/versions/${versionNumber}`);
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
        name: "", definition_id: "", version: "1", type: "one_time",
        overlap_policy: "skip", params: "{}", scope: "{}", cron_expr: "", interval_seconds: "",
      });
      setSuccess("Schedule created successfully!");
      await fetchSchedules();
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setSuccess("Copied to clipboard!");
    setTimeout(() => setSuccess(null), 2000);
  };

  const getStatusBadge = (status: string) => {
    const statusMap: Record<string, string> = {
      pending: "badge-warning",
      running: "badge-info",
      completed: "badge-success",
      failed: "badge-danger",
      active: "badge-success",
      paused: "badge-warning",
    };
    return statusMap[status?.toLowerCase()] || "badge-neutral";
  };

  const getRiskBadge = (risk: string | null | undefined) => {
    if (!risk) return null;
    const riskMap: Record<string, string> = {
      low: "badge-success",
      medium: "badge-warning",
      high: "badge-danger",
      critical: "badge-danger",
    };
    return riskMap[risk.toLowerCase()] || "badge-neutral";
  };

  useEffect(() => {
    fetchWorkflows();
    fetchRuns();
    fetchApprovals();
    fetchSchedules();
    fetchScripts();
  }, []);

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <h1 className="app-title">⚡ Workflow Portal</h1>
        <p className="app-subtitle">Create, manage, and monitor your workflow automations</p>
      </header>

      {/* Stats */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{items.length}</div>
          <div className="stat-label">Workflows</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{runs.length}</div>
          <div className="stat-label">Runs</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{schedules.length}</div>
          <div className="stat-label">Schedules</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{approvals.length}</div>
          <div className="stat-label">Approvals</div>
        </div>
      </div>

      {/* Alerts */}
      {error && (
        <div className="alert alert-error">
          <span>⚠️</span>
          <span>{error}</span>
          <button className="copy-btn" onClick={() => setError(null)} style={{ marginLeft: "auto" }}>✕</button>
        </div>
      )}
      {success && (
        <div className="alert alert-success">
          <span>✓</span>
          <span>{success}</span>
        </div>
      )}

      {/* Edit Workflow Modal */}
      {editingWorkflow && (
        <div className="modal-overlay" onClick={() => setEditingWorkflow(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>✏️ Edit Workflow: {editingWorkflow.name}</h3>
              <button className="copy-btn" onClick={() => setEditingWorkflow(null)}>✕</button>
            </div>
            <form onSubmit={handleEditSubmit}>
              <div className="form-group">
                <label className="form-label">Description</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="What does this workflow do?"
                  value={editForm.description}
                  onChange={(e) => setEditForm((f) => ({ ...f, description: e.target.value }))}
                />
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Risk Tier</label>
                  <select
                    className="form-select"
                    value={editForm.risk_tier}
                    onChange={(e) => setEditForm((f) => ({ ...f, risk_tier: e.target.value }))}
                  >
                    <option value="">Select risk tier</option>
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Tags (comma separated)</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="automation, daily"
                    value={editForm.tags}
                    onChange={(e) => setEditForm((f) => ({ ...f, tags: e.target.value }))}
                  />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">🐍 Link Script</label>
                <select
                  className="form-select"
                  value={editForm.script_id}
                  onChange={(e) => setEditForm((f) => ({ ...f, script_id: e.target.value }))}
                >
                  <option value="">No script linked</option>
                  {scripts.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.language})
                    </option>
                  ))}
                </select>
              </div>
              <div style={{ display: "flex", gap: "0.5rem", marginTop: "1rem" }}>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? <><span className="spinner"></span> Saving...</> : "💾 Save Changes"}
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => setEditingWorkflow(null)}>
                  Cancel
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="tabs">
        <button className={`tab ${activeTab === "workflows" ? "active" : ""}`} onClick={() => setActiveTab("workflows")}>
          📋 Workflows
        </button>
        <button className={`tab ${activeTab === "runs" ? "active" : ""}`} onClick={() => setActiveTab("runs")}>
          ▶️ Runs
        </button>
        <button className={`tab ${activeTab === "schedules" ? "active" : ""}`} onClick={() => setActiveTab("schedules")}>
          📅 Schedules
        </button>
        <button className={`tab ${activeTab === "scripts" ? "active" : ""}`} onClick={() => setActiveTab("scripts")}>
          🐍 Scripts
        </button>
      </div>

      {/* Workflows Tab */}
      {activeTab === "workflows" && (
        <div className="dashboard-grid">
          {/* Create Workflow Card */}
          <div className="card">
            <div className="card-header">
              <div className="card-icon">📝</div>
              <h2 className="card-title">Create Workflow</h2>
            </div>
            <form onSubmit={handleSubmit}>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Name *</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="my-workflow"
                    aria-label="name"
                    required
                    value={form.name}
                    onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Owner Team *</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="platform-team"
                    aria-label="owner_team"
                    required
                    value={form.owner_team}
                    onChange={(e) => setForm((f) => ({ ...f, owner_team: e.target.value }))}
                  />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Description</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="What does this workflow do?"
                  aria-label="description"
                  value={form.description}
                  onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
                />
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Risk Tier</label>
                  <select
                    className="form-select"
                    aria-label="risk_tier"
                    value={form.risk_tier}
                    onChange={(e) => setForm((f) => ({ ...f, risk_tier: e.target.value }))}
                  >
                    <option value="">Select risk tier</option>
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Tags (comma separated)</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="automation, daily"
                    aria-label="tags"
                    value={form.tags}
                    onChange={(e) => setForm((f) => ({ ...f, tags: e.target.value }))}
                  />
                </div>
              </div>
              <div className="form-group" style={{ marginTop: "0.5rem" }}>
                <label className="form-label">🐍 Link Script (optional)</label>
                <select
                  className="form-select"
                  value={form.script_id}
                  onChange={(e) => setForm((f) => ({ ...f, script_id: e.target.value }))}
                >
                  <option value="">No script linked</option>
                  {scripts.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.language})
                    </option>
                  ))}
                </select>
              </div>
              <button type="submit" className="btn btn-primary" disabled={submitting} style={{ marginTop: "0.5rem" }}>
                {submitting ? <><span className="spinner"></span> Creating...</> : "✨ Create Workflow"}
              </button>
            </form>
          </div>

          {/* Workflow List Card */}
          <div className="card">
            <div className="card-header">
              <div className="card-icon">📋</div>
              <h2 className="card-title">Workflows</h2>
              <button className="btn btn-secondary btn-sm" onClick={fetchWorkflows} disabled={loading} style={{ marginLeft: "auto" }}>
                {loading ? <span className="spinner"></span> : "🔄 Refresh"}
              </button>
            </div>
            {items.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-icon">📭</div>
                <p className="empty-state-text">No workflows yet. Create your first one!</p>
              </div>
            ) : (
              <ul className="list">
                {items.map((wf) => (
                  <li key={wf.id} className="list-item">
                    <div className="list-item-content">
                      <div className="list-item-title">{wf.name}</div>
                      <div className="list-item-meta">
                        <span>👥 {wf.owner_team}</span>
                        {wf.risk_tier && <span className={`badge ${getRiskBadge(wf.risk_tier)}`}>{wf.risk_tier}</span>}
                        {wf.script_name && <span className="badge badge-python">🐍 {wf.script_name}</span>}
                      </div>
                      {wf.description && <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>{wf.description}</div>}
                      {wf.tags?.length > 0 && (
                        <div style={{ marginTop: "0.5rem" }}>
                          {wf.tags.map((tag) => <span key={tag} className="tag">{tag}</span>)}
                        </div>
                      )}
                    </div>
                    <div style={{ display: "flex", gap: "0.5rem" }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => startEditWorkflow(wf)}>✏️ Edit</button>
                      <button className="copy-btn" onClick={() => copyToClipboard(wf.id)}>Copy ID</button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )
      }

      {/* Runs Tab */}
      {
        activeTab === "runs" && (
          <div className="dashboard-grid">
            {/* Start Run Card */}
            <div className="card">
              <div className="card-header">
                <div className="card-icon">▶️</div>
                <h2 className="card-title">Start New Run</h2>
              </div>
              <form onSubmit={handleRunSubmit}>
                <div className="form-row">
                  <div className="form-group">
                    <label className="form-label">Workflow ID *</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="Enter workflow ID"
                      aria-label="definition_id"
                      required
                      value={runForm.definition_id}
                      onChange={(e) => setRunForm((f) => ({ ...f, definition_id: e.target.value }))}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Version</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="1"
                      aria-label="version"
                      value={runForm.version}
                      onChange={(e) => setRunForm((f) => ({ ...f, version: e.target.value }))}
                    />
                  </div>
                </div>
                <div className="form-group">
                  <label className="form-label">Scope (JSON)</label>
                  <textarea
                    className="form-textarea"
                    aria-label="scope"
                    rows={2}
                    value={runForm.scope}
                    onChange={(e) => setRunForm((f) => ({ ...f, scope: e.target.value }))}
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Params (JSON)</label>
                  <textarea
                    className="form-textarea"
                    aria-label="params"
                    rows={2}
                    value={runForm.params}
                    onChange={(e) => setRunForm((f) => ({ ...f, params: e.target.value }))}
                  />
                </div>
                <button type="submit" className="btn btn-primary" disabled={runSubmitting}>
                  {runSubmitting ? <><span className="spinner"></span> Starting...</> : "🚀 Start Run"}
                </button>
              </form>
            </div>

            {/* Recent Runs Card */}
            <div className="card">
              <div className="card-header">
                <div className="card-icon">📊</div>
                <h2 className="card-title">Recent Runs</h2>
                <button className="btn btn-secondary btn-sm" onClick={fetchRuns} style={{ marginLeft: "auto" }}>🔄 Refresh</button>
              </div>
              {runs.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-state-icon">🏃</div>
                  <p className="empty-state-text">No runs yet. Start your first run!</p>
                </div>
              ) : (
                <ul className="list">
                  {runs.map((run) => (
                    <li key={run.id} className="list-item">
                      <div className="list-item-content">
                        <div className="list-item-title" style={{ fontFamily: "monospace", fontSize: "0.8rem" }}>{run.id.slice(0, 8)}...</div>
                        <div className="list-item-meta">
                          <span className={`badge ${getStatusBadge(run.status)}`}>{run.status}</span>
                        </div>
                      </div>
                      <button className="copy-btn" onClick={() => copyToClipboard(run.id)}>Copy ID</button>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* Approvals Card */}
            <div className="card section-full">
              <div className="card-header">
                <div className="card-icon">✋</div>
                <h2 className="card-title">Approvals Inbox</h2>
              </div>
              {approvals.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-state-icon">✅</div>
                  <p className="empty-state-text">No pending approvals</p>
                </div>
              ) : (
                <ul className="list">
                  {approvals.map((a) => (
                    <li key={a.id} className="list-item">
                      <div className="list-item-content">
                        <div className="list-item-title">{a.gate_name}</div>
                        <div className="list-item-meta">
                          <span className={`badge ${getStatusBadge(a.status)}`}>{a.status}</span>
                          <span>Run: {a.workflow_run_id.slice(0, 8)}...</span>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )
      }

      {/* Schedules Tab */}
      {
        activeTab === "schedules" && (
          <div className="dashboard-grid">
            {/* Create Schedule Card */}
            <div className="card">
              <div className="card-header">
                <div className="card-icon">📅</div>
                <h2 className="card-title">Create Schedule</h2>
              </div>
              <form onSubmit={handleScheduleSubmit}>
                <div className="form-row">
                  <div className="form-group">
                    <label className="form-label">Name *</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="daily-sync"
                      aria-label="schedule_name"
                      required
                      value={scheduleForm.name}
                      onChange={(e) => setScheduleForm((f) => ({ ...f, name: e.target.value }))}
                    />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Workflow ID *</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="Enter workflow ID"
                      aria-label="schedule_definition_id"
                      required
                      value={scheduleForm.definition_id}
                      onChange={(e) => setScheduleForm((f) => ({ ...f, definition_id: e.target.value }))}
                    />
                  </div>
                </div>
                <div className="form-row">
                  <div className="form-group">
                    <label className="form-label">Type</label>
                    <select
                      className="form-select"
                      aria-label="schedule_type"
                      value={scheduleForm.type}
                      onChange={(e) => setScheduleForm((f) => ({ ...f, type: e.target.value }))}
                    >
                      <option value="one_time">One Time</option>
                      <option value="cron">Cron</option>
                      <option value="interval">Interval</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Overlap Policy</label>
                    <select
                      className="form-select"
                      aria-label="schedule_overlap_policy"
                      value={scheduleForm.overlap_policy}
                      onChange={(e) => setScheduleForm((f) => ({ ...f, overlap_policy: e.target.value }))}
                    >
                      <option value="skip">Skip</option>
                      <option value="buffer">Buffer</option>
                      <option value="cancel_old">Cancel Old</option>
                      <option value="allow_all">Allow All</option>
                    </select>
                  </div>
                </div>
                {scheduleForm.type === "cron" && (
                  <div className="form-group">
                    <label className="form-label">Cron Expression</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="0 9 * * *"
                      aria-label="schedule_cron"
                      value={scheduleForm.cron_expr}
                      onChange={(e) => setScheduleForm((f) => ({ ...f, cron_expr: e.target.value }))}
                    />
                  </div>
                )}
                {scheduleForm.type === "interval" && (
                  <div className="form-group">
                    <label className="form-label">Interval (seconds)</label>
                    <input
                      type="number"
                      className="form-input"
                      placeholder="3600"
                      aria-label="schedule_interval"
                      value={scheduleForm.interval_seconds}
                      onChange={(e) => setScheduleForm((f) => ({ ...f, interval_seconds: e.target.value }))}
                    />
                  </div>
                )}
                <button type="submit" className="btn btn-primary">📅 Create Schedule</button>
              </form>
            </div>

            {/* Schedules List Card */}
            <div className="card">
              <div className="card-header">
                <div className="card-icon">⏰</div>
                <h2 className="card-title">Active Schedules</h2>
                <button className="btn btn-secondary btn-sm" onClick={fetchSchedules} style={{ marginLeft: "auto" }}>🔄 Refresh</button>
              </div>
              {schedules.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-state-icon">📆</div>
                  <p className="empty-state-text">No schedules yet. Create one to automate runs!</p>
                </div>
              ) : (
                <ul className="list">
                  {schedules.map((s) => (
                    <li key={s.id} className="list-item">
                      <div className="list-item-content">
                        <div className="list-item-title">{s.name}</div>
                        <div className="list-item-meta">
                          <span className="badge badge-neutral">{s.type}</span>
                          <span className={`badge ${getStatusBadge(s.state)}`}>{s.state}</span>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* Workflows with Scripts */}
            <div className="card">
              <div className="card-header">
                <div className="card-icon">🐍</div>
                <h2 className="card-title">Workflows with Scripts</h2>
              </div>
              {items.filter(wf => wf.script_id).length === 0 ? (
                <div className="empty-state">
                  <div className="empty-state-icon">📝</div>
                  <p className="empty-state-text">No workflows with scripts yet. Link a script when creating a workflow!</p>
                </div>
              ) : (
                <ul className="list">
                  {items.filter(wf => wf.script_id).map((wf) => (
                    <li key={wf.id} className="list-item">
                      <div className="list-item-content">
                        <div className="list-item-title">{wf.name}</div>
                        <div className="list-item-meta">
                          <span className="badge badge-python">🐍 {wf.script_name}</span>
                          <span>👥 {wf.owner_team}</span>
                        </div>
                        {wf.description && <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>{wf.description}</div>}
                      </div>
                      <button className="copy-btn" onClick={() => {
                        setScheduleForm(f => ({ ...f, definition_id: wf.id }));
                        copyToClipboard(wf.id);
                      }}>
                        Use for Schedule
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )
      }

      {/* Scripts Tab */}
      {
        activeTab === "scripts" && (
          <ScriptsPage />
        )
      }
    </div >
  );
}
