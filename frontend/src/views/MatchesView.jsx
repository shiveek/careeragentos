import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { Target, CheckCircle2, AlertCircle } from 'lucide-react';

export const MatchesView = () => {
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchMatches = async () => {
      try {
        const data = await ApiClient.getMatches();
        setMatches(data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchMatches();
  }, []);

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading match evaluations...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Semantic Job Fit Engine</h1>
        <p style={{ color: 'var(--text-muted)' }}>Evidence-grounded scoring against candidate profile and job requirements</p>
      </div>

      <div className="card">
        {matches.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
            No job matches computed yet. Go to <a href="/jobs" style={{ color: 'var(--primary)' }}>Job Descriptions</a> to run scoring.
          </div>
        ) : (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Job Title</th>
                  <th>Overall Score</th>
                  <th>Skills Score</th>
                  <th>Evidence Score</th>
                  <th>Explanation</th>
                </tr>
              </thead>
              <tbody>
                {matches.map((m) => (
                  <tr key={m.id}>
                    <td style={{ fontWeight: 600 }}>{m.role_title || 'Job Requirements Match'}</td>
                    <td style={{ fontWeight: 800, color: 'var(--primary)', fontSize: '1.1rem' }}>
                      {m.overall_score}%
                    </td>
                    <td>{m.skills_score}%</td>
                    <td>{m.evidence_score}%</td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{m.explanation}</td>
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
