import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { User, Save, Sparkles } from 'lucide-react';

export const ProfileView = () => {
  const [profile, setProfile] = useState({ headline: '', summary: '', location: '' });
  const [hasProfile, setHasProfile] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    const loadProfile = async () => {
      try {
        const data = await ApiClient.getCandidateProfile();
        if (data) {
          setProfile(data);
          setHasProfile(true);
        }
      } catch (e) {
        console.log('Profile empty, ready for creation.');
      } finally {
        setLoading(false);
      }
    };
    loadProfile();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMsg('Saving candidate profile...');
    try {
      const updated = await ApiClient.updateCandidateProfile(profile, hasProfile);
      setProfile(updated);
      setHasProfile(true);
      setMsg('Profile updated successfully!');
    } catch (err) {
      setMsg(`Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading candidate profile...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Candidate Profile & Knowledge Base</h1>
        <p style={{ color: 'var(--text-muted)' }}>Grounding information for AI resume tailoring and verification</p>
      </div>

      {msg && (
        <div className="card" style={{ padding: '0.85rem 1.25rem', borderLeft: '4px solid var(--primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
          {msg}
        </div>
      )}

      <div className="card" style={{ maxWidth: '800px' }}>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Professional Headline</label>
            <input
              type="text"
              className="form-input"
              value={profile.headline || ''}
              onChange={(e) => setProfile({ ...profile, headline: e.target.value })}
              placeholder="Senior Systems & Automation Engineer"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label">Location / Work Authorization</label>
            <input
              type="text"
              className="form-input"
              value={profile.location || ''}
              onChange={(e) => setProfile({ ...profile, location: e.target.value })}
              placeholder="San Francisco, CA / US Citizen"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Executive Summary & Grounded Credentials</label>
            <textarea
              className="form-textarea"
              rows={8}
              value={profile.summary || ''}
              onChange={(e) => setProfile({ ...profile, summary: e.target.value })}
              placeholder="Detailed candidate career history, key achievements, and verified technologies..."
              required
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Save size={16} /> {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </form>
      </div>
    </div>
  );
};
