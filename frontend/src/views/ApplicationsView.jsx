import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { Briefcase, Clock, AlertTriangle, CheckCircle2, RotateCcw } from 'lucide-react';

export const ApplicationsView = () => {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState('');

  const fetchApplications = async () => {
    try {
      const data = await ApiClient.getApplications();
      setApplications(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchApplications();
  }, []);

  const handleResumeTask = async (taskId) => {
    setActionMsg('Resuming task after human checkpoint...');
    try {
      await ApiClient.resumeTask(taskId);
      setActionMsg('Task queued for execution on local runner!');
      fetchApplications();
    } catch (err) {
      setActionMsg(`Resume error: ${err.message}`);
    }
  };

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading applications...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Job Applications</h1>
        <p style={{ color: 'var(--text-muted)' }}>Track target roles, task leases, and runner execution state</p>
      </div>

      {actionMsg && (
        <div className="card" style={{ padding: '0.85rem 1.25rem', borderLeft: '4px solid var(--primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
          {actionMsg}
        </div>
      )}

      <div className="card">
        {applications.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
            No applications recorded yet.
          </div>
        ) : (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Role</th>
                  <th>Company</th>
                  <th>Location</th>
                  <th>Source URL</th>
                  <th>Status</th>
                  <th>Match Score</th>
                  <th>Priority</th>
                  <th>Created Date</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {applications.map((app) => (
                  <tr key={app.id}>
                    <td style={{ fontWeight: 600 }}>{app.role_title || 'Software Engineer'}</td>
                    <td>{app.company_name || 'Employer'}</td>
                    <td style={{ color: 'var(--text-muted)' }}>{app.location || 'Remote'}</td>
                    <td>
                      {app.source_url ? (
                        <a href={app.source_url} target="_blank" rel="noreferrer" style={{ color: 'var(--primary)', fontSize: '0.82rem' }}>
                          Link
                        </a>
                      ) : (
                        <span style={{ color: 'var(--text-subtle)' }}>Direct</span>
                      )}
                    </td>
                    <td>
                      <span className={`badge ${
                        app.status === 'APPLIED' || app.status === 'COMPLETED' ? 'badge-online' :
                        app.status === 'NEEDS_ACTION' ? 'badge-warning' : 'badge-offline'
                      }`}>
                        {app.status}
                      </span>
                    </td>
                    <td style={{ fontWeight: 600, color: 'var(--primary)' }}>
                      {app.match_score ? `${app.match_score}%` : 'N/A'}
                    </td>
                    <td>
                      <span style={{ textTransform: 'capitalize', fontSize: '0.85rem' }}>
                        {app.priority || 'Medium'}
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                      {new Date(app.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      {app.status === 'NEEDS_ACTION' && app.latest_task_id && (
                        <button
                          onClick={() => handleResumeTask(app.latest_task_id)}
                          className="btn btn-primary"
                          style={{ padding: '0.35rem 0.65rem', fontSize: '0.8rem' }}
                        >
                          <RotateCcw size={12} /> Resume
                        </button>
                      )}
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
