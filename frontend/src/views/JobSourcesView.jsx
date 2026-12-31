import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { Database, Plus, RefreshCw, Trash2, CheckCircle, AlertCircle } from 'lucide-react';

export const JobSourcesView = () => {
  const [sources, setSources] = useState([]);
  const [name, setName] = useState('');
  const [sourceType, setSourceType] = useState('ASHBY');
  const [baseUrl, setBaseUrl] = useState('');
  const [configJson, setConfigJson] = useState('{\n  "board_name": "example"\n}');
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState('');

  const fetchSources = async () => {
    try {
      const data = await ApiClient.getJobSources();
      setSources(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSources();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setActionMsg('Adding job discovery source...');
    try {
      let parsedConfig = {};
      try {
        parsedConfig = JSON.parse(configJson);
      } catch (err) {
        throw new Error('Invalid JSON in source configuration');
      }

      await ApiClient.createJobSource({
        name,
        source_type: sourceType,
        base_url: baseUrl || null,
        configuration_json: parsedConfig,
        enabled: true,
      });

      setName('');
      setBaseUrl('');
      setActionMsg('Job source created!');
      fetchSources();
    } catch (err) {
      setActionMsg(`Error: ${err.message}`);
    }
  };

  const handleSync = async (sourceId) => {
    setActionMsg('Syncing job discovery source...');
    try {
      await ApiClient.syncJobSource(sourceId);
      setActionMsg('Sync completed successfully!');
      fetchSources();
    } catch (err) {
      setActionMsg(`Sync Error: ${err.message}`);
    }
  };

  const handleDelete = async (sourceId) => {
    if (!window.confirm('Delete this job discovery source?')) return;
    try {
      await ApiClient.deleteJobSource(sourceId);
      setActionMsg('Source deleted.');
      fetchSources();
    } catch (err) {
      setActionMsg(`Delete Error: ${err.message}`);
    }
  };

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading job sources...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Configured Job Discovery Sources</h1>
        <p style={{ color: 'var(--text-muted)' }}>Connect Ashby, Lever, Greenhouse, RSS feeds, and Generic JSON endpoints</p>
      </div>

      {actionMsg && (
        <div className="card" style={{ padding: '0.85rem 1.25rem', borderLeft: '4px solid var(--primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
          {actionMsg}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
        {/* Add Source Form */}
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Plus color="var(--primary)" size={20} /> Add Job Source
          </h3>
          <form onSubmit={handleCreate}>
            <div className="form-group">
              <label className="form-label">Source Name</label>
              <input
                type="text"
                className="form-input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Stripe Ashby Board"
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">Source Type Provider</label>
              <select className="form-select" value={sourceType} onChange={(e) => setSourceType(e.target.value)}>
                <option value="ASHBY">Ashby Public API</option>
                <option value="LEVER">Lever Postings API</option>
                <option value="GREENHOUSE">Greenhouse Boards API</option>
                <option value="RSS">RSS / Atom Feed</option>
                <option value="GENERIC_JSON">Generic JSON Endpoint</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Base URL (Optional override)</label>
              <input
                type="url"
                className="form-input"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                placeholder="https://api.ashbyhq.com/posting-api/job-board/example"
              />
            </div>

            <div className="form-group">
              <label className="form-label">JSON Configuration</label>
              <textarea
                className="form-textarea"
                rows={4}
                value={configJson}
                onChange={(e) => setConfigJson(e.target.value)}
              />
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }}>
              Add Discovery Source
            </button>
          </form>
        </div>

        {/* Existing Sources List */}
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Database color="var(--accent)" size={20} /> Active Sources ({sources.length})
          </h3>

          {sources.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
              No job discovery sources configured.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {sources.map((s) => (
                <div
                  key={s.id}
                  style={{
                    padding: '1rem',
                    background: 'rgba(15, 23, 42, 0.8)',
                    borderRadius: 'var(--radius-sm)',
                    border: '1px solid var(--border-subtle)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      {s.name}
                      <span className="badge badge-online">{s.source_type}</span>
                    </div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                      Status: {s.last_sync_status || 'Never Synced'} | Last Sync: {s.last_sync_at ? new Date(s.last_sync_at).toLocaleTimeString() : 'Never'}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <button onClick={() => handleSync(s.id)} className="btn btn-primary" style={{ padding: '0.35rem 0.65rem', fontSize: '0.8rem' }}>
                      <RefreshCw size={13} /> Sync
                    </button>
                    <button onClick={() => handleDelete(s.id)} className="btn btn-danger" style={{ padding: '0.35rem 0.65rem', fontSize: '0.8rem' }}>
                      <Trash2 size={13} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
