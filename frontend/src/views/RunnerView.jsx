import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { Cpu, RefreshCw, KeyRound, AlertCircle, CheckCircle, Trash2 } from 'lucide-react';

export const RunnerView = () => {
  const [runners, setRunners] = useState([]);
  const [enrollmentCode, setEnrollmentCode] = useState(null);
  const [deviceLabel, setDeviceLabel] = useState('My Workstation Runner');
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState('');

  const fetchRunners = async () => {
    try {
      const data = await ApiClient.getRunners();
      setRunners(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRunners();
    const interval = setInterval(fetchRunners, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleGenerateCode = async (e) => {
    e.preventDefault();
    setActionMsg('Generating short-lived runner enrollment code...');
    try {
      const res = await ApiClient.enrollRunner(deviceLabel);
      setEnrollmentCode(res.enrollment_code);
      setActionMsg('Enrollment code generated! Code expires in 15 minutes.');
      fetchRunners();
    } catch (err) {
      setActionMsg(`Enrollment Error: ${err.message}`);
    }
  };

  const handleRevoke = async (runnerId) => {
    if (!window.confirm('Are you sure you want to revoke this runner node?')) return;
    try {
      await ApiClient.revokeRunner(runnerId);
      setActionMsg('Runner node revoked.');
      fetchRunners();
    } catch (err) {
      setActionMsg(`Revoke Error: ${err.message}`);
    }
  };

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading runners...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Local Browser Runner Nodes</h1>
        <p style={{ color: 'var(--text-muted)' }}>Manage workstation browser runners and enrollment codes</p>
      </div>

      {actionMsg && (
        <div className="card" style={{ padding: '0.85rem 1.25rem', borderLeft: '4px solid var(--primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
          {actionMsg}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
        {/* Enroll New Runner */}
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <KeyRound color="var(--primary)" size={20} /> Enroll Workstation Runner
          </h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', marginBottom: '1.25rem' }}>
            Generate a short-lived enrollment code to connect your local browser runner executable.
          </p>

          <form onSubmit={handleGenerateCode}>
            <div className="form-group">
              <label className="form-label">Device / Workstation Label</label>
              <input
                type="text"
                className="form-input"
                value={deviceLabel}
                onChange={(e) => setDeviceLabel(e.target.value)}
                placeholder="e.g. Workstation PC"
                required
              />
            </div>
            <button type="submit" className="btn btn-primary" style={{ width: '100%' }}>
              Generate Enrollment Code
            </button>
          </form>

          {enrollmentCode && (
            <div style={{ marginTop: '1.5rem', padding: '1.25rem', background: 'rgba(56, 189, 248, 0.12)', border: '1px border var(--primary)', borderRadius: 'var(--radius-sm)' }}>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '0.25rem' }}>
                One-Time Enrollment Code:
              </div>
              <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--primary)', fontFamily: 'var(--font-mono)', letterSpacing: '0.05em' }}>
                {enrollmentCode}
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginTop: '0.5rem' }}>
                Run local runner CLI: <code style={{ color: 'var(--text-main)', background: '#000', padding: '0.2rem 0.4rem', borderRadius: '4px' }}>python -m runner.app.main --enroll {enrollmentCode}</code>
              </div>
            </div>
          )}
        </div>

        {/* Enrolled Runners List */}
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Cpu color="var(--accent)" size={20} /> Active & Enrolled Runners
          </h3>
          {runners.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
              No runner nodes enrolled. Generate a code on the left to pair your local runner.
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {runners.map((r) => (
                <div
                  key={r.id}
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
                      {r.name || 'Runner Node'}
                      <span className={`badge ${r.status === 'ONLINE' ? 'badge-online' : 'badge-offline'}`}>
                        {r.status}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                      Platform: {r.platform || 'Unknown'} | Host: {r.hostname || 'Local'}
                    </div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-subtle)', marginTop: '0.15rem' }}>
                      Last Heartbeat: {r.last_seen_at ? new Date(r.last_seen_at).toLocaleTimeString() : 'Never'}
                    </div>
                  </div>
                  <button onClick={() => handleRevoke(r.id)} className="btn btn-danger" style={{ padding: '0.35rem 0.65rem' }}>
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
