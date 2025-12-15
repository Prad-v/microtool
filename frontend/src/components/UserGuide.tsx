import React from "react";

export function UserGuide() {
  return (
    <section style={{ marginTop: "2rem" }}>
      <h2>User Guide</h2>
      <p>This portal exposes the core flows of the microtool engine.</p>
      <ul>
        <li>Catalog: create workflow definitions with owner, risk tier, tags.</li>
        <li>Run Now: start runs by definition/version with params/scope; see recent runs.</li>
        <li>Approvals: view pending approvals and their status.</li>
        <li>Schedules: create one_time/cron/interval schedules with overlap policy; list all schedules.</li>
        <li>Tools: view registered tools (name, image, description).</li>
      </ul>
      <p>
        Backend endpoints: /api/workflows, /api/runs, /api/approvals, /api/schedules, /api/tools, /api/audit. Health:
        /healthz. Metrics: /metrics.
      </p>
    </section>
  );
}

