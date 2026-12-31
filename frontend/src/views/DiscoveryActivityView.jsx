import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { Activity, Clock, CheckCircle, AlertCircle } from 'lucide-react';

export const DiscoveryActivityView = () => {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchRuns = async () => {
      try {
        const res = await ApiClient.request('/api/v1/job-discovery-runs');
        setRuns(res);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchRuns();
  }, []);

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading discovery runs...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Job Discovery Activity Audit</h1>
        <p style={{ color: 'var(--text-muted)' }}>Real-time execution log of automated job ingestion and deduplication runs</p>
      </div>

      <div className="card">
        {runs.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
            No discovery runs recorded yet.
          </div>
        ) : (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Started At</th>
                  <th>Status</th>
                  <th>Jobs Seen</th>
                  <th>Created</th>
                  <th>Updated</th>
                  <th>Deduplicated</th>
                  <th>Failed</th>
                  <th>Error Notes</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 600 }}>{new Date(r.started_at).toLocaleString()}</td>
                    <td>
                      <span className={`badge ${r.status === 'COMPLETED' ? 'badge-online' : 'badge-offline'}`}>
                        {r.status}
                      </span>
                    </td>
                    <td>{r.jobs_seen}</td>
                    <td style={{ color: 'var(--success)', fontWeight: 600 }}>{r.jobs_created}</td>
                    <td style={{ color: 'var(--primary)' }}>{r.jobs_updated}</td>
                    <td style={{ color: 'var(--warning)' }}>{r.jobs_deduplicated}</td>
                    <td style={{ color: r.jobs_failed > 0 ? 'var(--danger)' : 'var(--text-subtle)' }}>
                      {r.jobs_failed}
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                      {r.error_summary || 'Clean Execution'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
