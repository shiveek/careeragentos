import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { Target, Save, ShieldAlert } from 'lucide-react';

export const SearchProfileView = () => {
  const [profile, setProfile] = useState({
    target_roles: [],
    target_locations: [],
    remote_preference: 'ANY',
    minimum_match_score: 70,
    required_keywords: [],
    preferred_keywords: [],
    excluded_keywords: [],
    excluded_companies: [],
  });
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    const loadData = async () => {
      try {
        const data = await ApiClient.getSearchProfile();
        if (data) setProfile(data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    loadData();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMsg('Updating search profile & matching policy...');
    try {
      const updated = await ApiClient.updateSearchProfile(profile);
      setProfile(updated);
      setMsg('Search profile updated successfully!');
    } catch (err) {
      setMsg(`Error: ${err.message}`);
    }
  };

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading search profile...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Candidate Search Profile & Criteria</h1>
        <p style={{ color: 'var(--text-muted)' }}>Configure automated job discovery preferences and match thresholds</p>
      </div>

      {msg && (
        <div className="card" style={{ padding: '0.85rem 1.25rem', borderLeft: '4px solid var(--primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
          {msg}
        </div>
      )}

      <div className="card" style={{ maxWidth: '800px' }}>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Target Roles (Comma-separated)</label>
            <input
              type="text"
              className="form-input"
              value={(profile.target_roles || []).join(', ')}
              onChange={(e) => setProfile({ ...profile, target_roles: e.target.value.split(',').map(s => s.trim()) })}
              placeholder="Software Engineer, Systems Engineer, Backend Architect"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Target Locations (Comma-separated)</label>
            <input
              type="text"
              className="form-input"
              value={(profile.target_locations || []).join(', ')}
              onChange={(e) => setProfile({ ...profile, target_locations: e.target.value.split(',').map(s => s.trim()) })}
              placeholder="Remote, Bengaluru, San Francisco"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Minimum Match Score Threshold (%)</label>
            <input
              type="number"
              className="form-input"
              value={profile.minimum_match_score || 70}
              onChange={(e) => setProfile({ ...profile, minimum_match_score: parseFloat(e.target.value) })}
              min="0"
              max="100"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Required Keywords (Comma-separated)</label>
            <input
              type="text"
              className="form-input"
              value={(profile.required_keywords || []).join(', ')}
              onChange={(e) => setProfile({ ...profile, required_keywords: e.target.value.split(',').map(s => s.trim()) })}
              placeholder="Python, PostgreSQL"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Preferred Keywords (Comma-separated)</label>
            <input
              type="text"
              className="form-input"
              value={(profile.preferred_keywords || []).join(', ')}
              onChange={(e) => setProfile({ ...profile, preferred_keywords: e.target.value.split(',').map(s => s.trim()) })}
              placeholder="FastAPI, Redis, Docker"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Excluded Companies (Comma-separated)</label>
            <input
              type="text"
              className="form-input"
              value={(profile.excluded_companies || []).join(', ')}
              onChange={(e) => setProfile({ ...profile, excluded_companies: e.target.value.split(',').map(s => s.trim()) })}
              placeholder="EvilCorp, SpamAgency"
            />
          </div>

          <button type="submit" className="btn btn-primary">
            <Save size={16} /> Save Search Profile
          </button>
        </form>
      </div>
    </div>
  );
};
