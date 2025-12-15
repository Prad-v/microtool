import React, { useEffect, useState } from "react";

const apiBase = import.meta.env.VITE_API_BASE || "http://localhost:8000";

type Tool = {
  id: string;
  name: string;
  image: string;
  description?: string | null;
};

export function ToolRegistry() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchTools = async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(`${apiBase}/api/tools`);
      if (!resp.ok) throw new Error(`Failed to load tools (${resp.status})`);
      const data = await resp.json();
      setTools(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTools();
  }, []);

  return (
    <section style={{ marginTop: "2rem" }}>
      <h2>Tool Registry</h2>
      {error && <div style={{ color: "red" }}>Error: {error}</div>}
      {tools.length === 0 && !loading && <div>No tools registered.</div>}
      <ul>
        {tools.map((t) => (
          <li key={t.id}>
            <strong>{t.name}</strong> — {t.image} {t.description ? `— ${t.description}` : ""}
          </li>
        ))}
      </ul>
    </section>
  );
}

