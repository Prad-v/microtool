import { useState, useEffect } from 'react';
import Editor from '@monaco-editor/react';

const API = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

interface Script {
    id: string;
    name: string;
    description: string | null;
    language: string;
    code: string;
    input_schema: object | null;
    output_schema: object | null;
    owner_team: string | null;
    tags: string[];
    is_published: string;
    created_at: string;
    updated_at: string;
}

interface ScriptExecution {
    id: string;
    script_id: string;
    input_json: object | null;
    output_json: object | null;
    logs: string | null;
    status: string;
    error_message: string | null;
    started_at: string | null;
    completed_at: string | null;
}

interface InputField {
    id: string;
    key: string;
    value: string;
    type: 'string' | 'number' | 'boolean';
}

const DEFAULT_PYTHON_CODE = `def main(input):
    """
    Your script logic here.
    
    Args:
        input: dict with input parameters
    
    Returns:
        dict with output data
    """
    name = input.get("name", "World")
    return {"message": f"Hello, {name}!"}
`;

export default function ScriptsPage() {
    const [scripts, setScripts] = useState<Script[]>([]);
    const [selectedScript, setSelectedScript] = useState<Script | null>(null);
    const [code, setCode] = useState(DEFAULT_PYTHON_CODE);
    const [scriptName, setScriptName] = useState('');
    const [description, setDescription] = useState('');
    const [ownerTeam, setOwnerTeam] = useState('');
    const [inputFields, setInputFields] = useState<InputField[]>([
        { id: '1', key: 'name', value: 'World', type: 'string' }
    ]);
    const [inputMode, setInputMode] = useState<'form' | 'json'>('form');
    const [inputJson, setInputJson] = useState('{}');
    const [output, setOutput] = useState<ScriptExecution | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [success, setSuccess] = useState<string | null>(null);
    const [view, setView] = useState<'edit' | 'list'>('list');

    useEffect(() => {
        fetchScripts();
    }, []);

    const fetchScripts = async () => {
        try {
            const res = await fetch(`${API}/api/scripts`);
            if (res.ok) {
                setScripts(await res.json());
            }
        } catch (e) {
            console.error('Failed to fetch scripts:', e);
        }
    };

    const createScript = async () => {
        if (!scriptName.trim()) {
            setError('Script name is required');
            return;
        }
        setLoading(true);
        setError(null);
        try {
            const res = await fetch(`${API}/api/scripts`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name: scriptName,
                    code,
                    language: 'python',
                    description: description || null,
                    owner_team: ownerTeam || null,
                }),
            });
            if (res.ok) {
                const script = await res.json();
                setSuccess(`Script "${script.name}" created!`);
                setSelectedScript(script);
                fetchScripts();
                setTimeout(() => setSuccess(null), 3000);
            } else {
                const err = await res.json();
                setError(err.detail || 'Failed to create script');
            }
        } catch (e) {
            setError('Failed to create script');
        }
        setLoading(false);
    };

    const updateScript = async () => {
        if (!selectedScript) return;
        setLoading(true);
        setError(null);
        try {
            const res = await fetch(`${API}/api/scripts/${selectedScript.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    code,
                    description: description || null,
                }),
            });
            if (res.ok) {
                setSuccess('Script saved!');
                fetchScripts();
                setTimeout(() => setSuccess(null), 3000);
            } else {
                setError('Failed to save script');
            }
        } catch (e) {
            setError('Failed to save script');
        }
        setLoading(false);
    };

    // Form builder helper functions
    const addInputField = () => {
        const newId = String(Date.now());
        setInputFields([...inputFields, { id: newId, key: '', value: '', type: 'string' }]);
    };

    const removeInputField = (id: string) => {
        setInputFields(inputFields.filter(f => f.id !== id));
    };

    const updateInputField = (id: string, field: Partial<InputField>) => {
        setInputFields(inputFields.map(f => f.id === id ? { ...f, ...field } : f));
    };

    const buildInputFromFields = (): Record<string, any> => {
        const result: Record<string, any> = {};
        for (const field of inputFields) {
            if (!field.key.trim()) continue;
            let value: any = field.value;
            if (field.type === 'number') {
                value = Number(field.value) || 0;
            } else if (field.type === 'boolean') {
                value = field.value.toLowerCase() === 'true';
            }
            result[field.key] = value;
        }
        return result;
    };

    const runScript = async () => {
        if (!selectedScript) return;
        setLoading(true);
        setError(null);
        setOutput(null);
        try {
            let parsedInput = {};
            if (inputMode === 'form') {
                parsedInput = buildInputFromFields();
            } else {
                try {
                    parsedInput = JSON.parse(inputJson);
                } catch {
                    setError('Invalid JSON input');
                    setLoading(false);
                    return;
                }
            }
            const res = await fetch(`${API}/api/scripts/${selectedScript.id}/run-sync`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ input: parsedInput }),
            });
            if (res.ok) {
                const execution = await res.json();
                setOutput(execution);
                if (execution.status === 'completed') {
                    setSuccess('Script executed successfully!');
                }
                setTimeout(() => setSuccess(null), 3000);
            } else {
                setError('Failed to run script');
            }
        } catch (e) {
            setError('Failed to run script');
        }
        setLoading(false);
    };

    const selectScript = (script: Script) => {
        setSelectedScript(script);
        setCode(script.code);
        setScriptName(script.name);
        setDescription(script.description || '');
        setOwnerTeam(script.owner_team || '');
        setOutput(null);
        setView('edit');
    };

    const newScript = () => {
        setSelectedScript(null);
        setCode(DEFAULT_PYTHON_CODE);
        setScriptName('');
        setDescription('');
        setOwnerTeam('');
        setOutput(null);
        setView('edit');
    };

    const deleteScript = async (id: string) => {
        if (!confirm('Delete this script?')) return;
        try {
            await fetch(`${API}/api/scripts/${id}`, { method: 'DELETE' });
            fetchScripts();
            if (selectedScript?.id === id) {
                setSelectedScript(null);
                setView('list');
            }
        } catch (e) {
            setError('Failed to delete script');
        }
    };

    return (
        <div className="scripts-page">
            {error && (
                <div className="alert alert-error">
                    <span>⚠️</span>
                    <span>{error}</span>
                    <button onClick={() => setError(null)}>✕</button>
                </div>
            )}
            {success && (
                <div className="alert alert-success">
                    <span>✓</span>
                    <span>{success}</span>
                    <button onClick={() => setSuccess(null)}>✕</button>
                </div>
            )}

            <div className="scripts-header">
                <div className="scripts-nav">
                    <button
                        className={`tab ${view === 'list' ? 'active' : ''}`}
                        onClick={() => setView('list')}
                    >
                        📚 Scripts
                    </button>
                    <button
                        className={`tab ${view === 'edit' ? 'active' : ''}`}
                        onClick={() => setView('edit')}
                    >
                        ✏️ Editor
                    </button>
                </div>
                <button className="btn btn-primary" onClick={newScript}>
                    ➕ New Script
                </button>
            </div>

            {view === 'list' ? (
                <div className="scripts-list">
                    {scripts.length === 0 ? (
                        <div className="empty-state">
                            <span className="empty-icon">📝</span>
                            <p>No scripts yet. Create your first one!</p>
                        </div>
                    ) : (
                        scripts.map((script) => (
                            <div key={script.id} className="script-card" onClick={() => selectScript(script)}>
                                <div className="script-card-header">
                                    <h3>{script.name}</h3>
                                    <span className={`badge badge-${script.language}`}>{script.language}</span>
                                </div>
                                {script.description && <p className="script-description">{script.description}</p>}
                                <div className="script-meta">
                                    <span>📁 {script.owner_team || 'No team'}</span>
                                    <span>🕐 {new Date(script.updated_at).toLocaleDateString()}</span>
                                    <button
                                        className="btn-icon danger"
                                        onClick={(e) => { e.stopPropagation(); deleteScript(script.id); }}
                                    >
                                        🗑️
                                    </button>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            ) : (
                <div className="editor-container">
                    <div className="editor-sidebar">
                        <div className="form-group">
                            <label>Script Name *</label>
                            <input
                                type="text"
                                value={scriptName}
                                onChange={(e) => setScriptName(e.target.value)}
                                placeholder="my-script"
                                disabled={!!selectedScript}
                            />
                        </div>
                        <div className="form-group">
                            <label>Description</label>
                            <textarea
                                value={description}
                                onChange={(e) => setDescription(e.target.value)}
                                placeholder="What does this script do?"
                                rows={2}
                            />
                        </div>
                        <div className="form-group">
                            <label>Owner Team</label>
                            <input
                                type="text"
                                value={ownerTeam}
                                onChange={(e) => setOwnerTeam(e.target.value)}
                                placeholder="platform-team"
                            />
                        </div>
                        <div className="form-group">
                            <div className="input-builder-header">
                                <label>Script Input</label>
                                <div className="input-mode-toggle">
                                    <button
                                        className={`toggle-btn ${inputMode === 'form' ? 'active' : ''}`}
                                        onClick={() => setInputMode('form')}
                                    >
                                        📝 Form
                                    </button>
                                    <button
                                        className={`toggle-btn ${inputMode === 'json' ? 'active' : ''}`}
                                        onClick={() => setInputMode('json')}
                                    >
                                        { } JSON
                                    </button>
                                </div>
                            </div>

                            {inputMode === 'form' ? (
                                <div className="input-fields-builder">
                                    {inputFields.map((field) => (
                                        <div key={field.id} className="input-field-row">
                                            <input
                                                type="text"
                                                placeholder="key"
                                                value={field.key}
                                                onChange={(e) => updateInputField(field.id, { key: e.target.value })}
                                                className="input-key"
                                            />
                                            <select
                                                value={field.type}
                                                onChange={(e) => updateInputField(field.id, { type: e.target.value as any })}
                                                className="input-type"
                                            >
                                                <option value="string">String</option>
                                                <option value="number">Number</option>
                                                <option value="boolean">Boolean</option>
                                            </select>
                                            {field.type === 'boolean' ? (
                                                <select
                                                    value={field.value}
                                                    onChange={(e) => updateInputField(field.id, { value: e.target.value })}
                                                    className="input-value"
                                                >
                                                    <option value="true">true</option>
                                                    <option value="false">false</option>
                                                </select>
                                            ) : (
                                                <input
                                                    type={field.type === 'number' ? 'number' : 'text'}
                                                    placeholder="value"
                                                    value={field.value}
                                                    onChange={(e) => updateInputField(field.id, { value: e.target.value })}
                                                    className="input-value"
                                                />
                                            )}
                                            <button
                                                className="btn-icon danger"
                                                onClick={() => removeInputField(field.id)}
                                                title="Remove field"
                                            >
                                                ✕
                                            </button>
                                        </div>
                                    ))}
                                    <button className="btn btn-sm btn-secondary add-field-btn" onClick={addInputField}>
                                        ➕ Add Field
                                    </button>
                                    <div className="input-preview">
                                        <small>Preview:</small>
                                        <code>{JSON.stringify(buildInputFromFields(), null, 2)}</code>
                                    </div>
                                </div>
                            ) : (
                                <textarea
                                    value={inputJson}
                                    onChange={(e) => setInputJson(e.target.value)}
                                    placeholder='{"name": "World"}'
                                    rows={4}
                                    className="code-input"
                                />
                            )}
                        </div>
                        <div className="editor-actions">
                            {selectedScript ? (
                                <>
                                    <button className="btn btn-primary" onClick={updateScript} disabled={loading}>
                                        {loading ? '💾 Saving...' : '💾 Save'}
                                    </button>
                                    <button className="btn btn-success" onClick={runScript} disabled={loading}>
                                        {loading ? '▶️ Running...' : '▶️ Run'}
                                    </button>
                                </>
                            ) : (
                                <button className="btn btn-primary" onClick={createScript} disabled={loading}>
                                    {loading ? '✨ Creating...' : '✨ Create Script'}
                                </button>
                            )}
                        </div>

                        {output && (
                            <div className="output-panel">
                                <h4>
                                    Output
                                    <span className={`badge badge-${output.status}`}>{output.status}</span>
                                </h4>
                                {output.output_json && (
                                    <pre className="output-json">{JSON.stringify(output.output_json, null, 2)}</pre>
                                )}
                                {output.logs && (
                                    <div className="output-logs">
                                        <strong>Logs:</strong>
                                        <pre>{output.logs}</pre>
                                    </div>
                                )}
                                {output.error_message && (
                                    <div className="output-error">
                                        <strong>Error:</strong>
                                        <pre>{output.error_message}</pre>
                                    </div>
                                )}
                            </div>
                        )}
                    </div>

                    <div className="code-editor">
                        <Editor
                            height="100%"
                            defaultLanguage="python"
                            theme="vs-dark"
                            value={code}
                            onChange={(value) => setCode(value || '')}
                            options={{
                                minimap: { enabled: false },
                                fontSize: 14,
                                lineNumbers: 'on',
                                scrollBeyondLastLine: false,
                                automaticLayout: true,
                                tabSize: 4,
                            }}
                        />
                    </div>
                </div>
            )}
        </div>
    );
}
