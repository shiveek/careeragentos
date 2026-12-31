import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import ApiClient from '../api/client';
import { Briefcase, UserCheck, FileText, Cpu, AlertTriangle, CheckCircle, Clock } from 'lucide-react';

export const DashboardView = () => {
  const [profile, setProfile] = useState(null);
  const [applications, setApplications] = useState([]);
  const [runners, setRunners] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [profData, appsData, runnerData] = await Promise.all([
          ApiClient.getCandidateProfile().catch(() => null),
          ApiClient.getApplications().catch(() => []),
          ApiClient.getRunners().catch(() => []),
        ]);
        setProfile(profData);
        setApplications(appsData);
        setRunners(runnerData);
      } catch (err) {
        console.error('Failed to load dashboard data:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading dashboard...</div>;
  }

  const activeRunner = runners.find(r => r.status === 'ONLINE');
  const needsActionCount = applications.filter(a => a.status === 'NEEDS_ACTION').length;
  const queuedCount = applications.filter(a => a.status === 'QUEUED' || a.status === 'ASSIGNED').length;
  const completedCount = applications.filter(a => a.status === 'APPLIED' || a.status === 'COMPLETED').length;

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Dashboard Overview</h1>
        <p style={{ color: 'var(--text-muted)' }}>CareerAgentOS Autonomous Career Command Center</p>
      </div>

      {/* Stats Summary */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Candidate Profile</div>
          <div className="stat-value" style={{ fontSize: '1.25rem', color: profile ? 'var(--success)' : 'var(--warning)' }}>
            {profile ? profile.headline || 'Profile Configured' : 'Incomplete'}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginTop: '0.25rem' }}>
            {profile ? `Location: ${profile.location || 'Remote'}` : 'Complete profile setup'}
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Total Applications</div>
          <div className="stat-value">{applications.length}</div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginTop: '0.25rem' }}>
            {completedCount} Completed / {queuedCount} Queued
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Action Required</div>
          <div className="stat-value" style={{ color: needsActionCount > 0 ? 'var(--warning)' : 'var(--text-muted)' }}>
            {needsActionCount}
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginTop: '0.25rem' }}>
            CAPTCHA/MFA Human Checkpoints
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Local Runner Status</div>
          <div className="stat-value" style={{ fontSize: '1.25rem' }}>
            <span className={`badge ${activeRunner ? 'badge-online' : 'badge-offline'}`}>
              {activeRunner ? 'Online' : 'Offline'}
            </span>
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', marginTop: '0.25rem' }}>
            {activeRunner ? activeRunner.name || 'Workstation Node' : 'No active runner'}
          </div>
        </div>
      </div>

      {/* Action Required Alert banner */}
      {needsActionCount > 0 && (
        <div className="card" style={{ borderLeft: '4px solid var(--warning)', background: 'rgba(251, 191, 36, 0.08)', marginBottom: '1.5rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <AlertTriangle color="var(--warning)" size={24} />
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600, color: 'var(--warning)' }}>Human Intervention Needed</div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                {needsActionCount} application task(s) hit a CAPTCHA/MFA checkpoint on the local browser runner.
              </div>
            </div>
            <Link to="/runner" className="btn btn-secondary" style={{ fontSize: '0.85rem' }}>
              View Checkpoints
            </Link>
          </div>
        </div>
      )}

      {/* Recent Applications Table */}
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h3 className="card-title">Recent Job Applications</h3>
          <Link to="/applications" style={{ fontSize: '0.85rem', color: 'var(--primary)', fontWeight: 600 }}>
            View All Applications →
          </Link>
        </div>

        {applications.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
            No applications submitted yet. <Link to="/jobs" style={{ color: 'var(--primary)' }}>Analyze a Job Description</Link> to start.
          </div>
        ) : (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Role</th>
                  <th>Company</th>
                  <th>Status</th>
                  <th>Match Score</th>
                  <th>Updated</th>
                </tr>
              </thead>
              <tbody>
                {applications.slice(0, 5).map(app => (
                  <tr key={app.id}>
                    <td style={{ fontWeight: 600 }}>{app.role_title || 'Software Engineer'}</td>
                    <td>{app.company_name || 'Target Employer'}</td>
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
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                      {new Date(app.updated_at || app.created_at).toLocaleDateString()}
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
