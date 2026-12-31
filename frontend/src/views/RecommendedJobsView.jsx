import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { Sparkles, CheckCircle2, AlertCircle, ArrowUpRight } from 'lucide-react';

export const RecommendedJobsView = () => {
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchRecs = async () => {
      try {
        const data = await ApiClient.getRecommendations();
        setRecommendations(data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchRecs();
  }, []);

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading job recommendations...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Discovered & Recommended Jobs</h1>
        <p style={{ color: 'var(--text-muted)' }}>Ranked compatibility engine results based on candidate KB and application policy</p>
      </div>

      <div className="card">
        {recommendations.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
            No discovered job recommendations yet. Configure job sources and run discovery sync.
          </div>
        ) : (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Role</th>
                  <th>Company</th>
                  <th>Location</th>
                  <th>Fit Score</th>
                  <th>Rank Score</th>
                  <th>Eligibility</th>
                  <th>Why it Matches</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {recommendations.map((rec, idx) => (
                  <tr key={idx}>
                    <td style={{ fontWeight: 600 }}>{rec.listing.title}</td>
                    <td>{rec.listing.company_name}</td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{rec.listing.location || 'Remote'}</td>
                    <td style={{ fontWeight: 700, color: 'var(--primary)' }}>{rec.match_score}%</td>
                    <td style={{ fontWeight: 800, color: 'var(--accent)' }}>{rec.rank_score}</td>
                    <td>
                      <span className={`badge ${rec.eligible ? 'badge-online' : 'badge-offline'}`}>
                        {rec.eligible ? 'ELIGIBLE' : 'INELIGIBLE'}
                      </span>
                    </td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      {(rec.rank_explanation || []).slice(0, 2).join(' | ')}
                    </td>
                    <td>
                      {rec.listing.apply_url || rec.listing.canonical_url ? (
                        <a
                          href={rec.listing.apply_url || rec.listing.canonical_url}
                          target="_blank"
                          rel="noreferrer"
                          className="btn btn-secondary"
                          style={{ padding: '0.35rem 0.65rem', fontSize: '0.8rem' }}
                        >
                          <ArrowUpRight size={13} /> View Listing
                        </a>
                      ) : (
                        <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>Saved</span>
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
