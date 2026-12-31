import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import ApiClient from '../api/client';
import { ShieldCheck, FileCode, CheckCircle, AlertTriangle, ArrowLeft, Download, RotateCcw } from 'lucide-react';

export const ApplicationReviewView = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [application, setApplication] = useState(null);
  const [answers, setAnswers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');

  const loadData = async () => {
    try {
      const appData = await ApiClient.getApplication(id);
      setApplication(appData);
      const answersData = await ApiClient.request(`/api/v1/applications/${id}/answers`);
      setAnswers(answersData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const handleApprove = async () => {
    setMsg('Granting candidate approval for local runner submission...');
    try {
      const approved = await ApiClient.request(`/api/v1/applications/${id}/approve`, { method: 'POST' });
      setApplication(approved);
      setMsg('Application approved! Local runner can now execute task.');
    } catch (err) {
      setMsg(`Approval Error: ${err.message}`);
    }
  };

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading application package review...</div>;
  }

  if (!application) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Application not found.</div>;
  }

  return (
    <div>
      <button onClick={() => navigate('/applications')} className="btn btn-secondary" style={{ marginBottom: '1.5rem', padding: '0.4rem 0.8rem', fontSize: '0.82rem' }}>
        <ArrowLeft size={14} /> Back to Applications
      </button>

      <div style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Application Package Review</h1>
          <span className={`badge ${application.is_approved ? 'badge-online' : 'badge-warning'}`}>
            {application.is_approved ? 'USER APPROVED' : 'NEEDS APPROVAL'}
          </span>
        </div>
        <p style={{ color: 'var(--text-muted)' }}>Explicit candidate verification gate before local runner execution</p>
      </div>

      {msg && (
        <div className="card" style={{ padding: '0.85rem 1.25rem', borderLeft: '4px solid var(--primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
          {msg}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
        {/* Left Column: Job & Resume Package */}
        <div>
          <div className="card">
            <h3 className="card-title">Target Role & Employer</h3>
            <div style={{ fontSize: '1.2rem', fontWeight: 700, marginTop: '0.5rem' }}>{application.role_title}</div>
            <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>{application.company_name}</div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-subtle)', marginTop: '0.25rem' }}>Location: {application.location || 'Remote'}</div>
            
            <div style={{ marginTop: '1rem', paddingTop: '1rem', borderTop: '1px solid var(--border-subtle)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: 600 }}>Fit Score:</span>
              <span style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--primary)' }}>
                {application.snapshot?.match_score != null ? `${application.snapshot.match_score}%` : 'N/A'}
              </span>
            </div>
          </div>

          <div className="card">
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <FileCode color="var(--primary)" size={20} /> Tailored Resume PDF Artifact
            </h3>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '1rem' }}>
              Evidence-grounded PDF document generated for this target position.
            </p>
            {application.resume_artifact_id ? (
              <button
                type="button"
                onClick={() => ApiClient.downloadArtifact(application.resume_artifact_id, 'tailored_resume.pdf').catch((err) => setMsg(`Download Error: ${err.message}`))}
                className="btn btn-secondary"
                style={{ width: '100%' }}
              >
                <Download size={14} /> Download PDF Package
              </button>
            ) : (
              <div style={{ color: 'var(--warning)', fontSize: '0.85rem' }}>No PDF artifact rendered.</div>
            )}
          </div>
        </div>

        {/* Right Column: Proposed Answers & Approval Button */}
        <div>
          <div className="card">
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <ShieldCheck color="var(--success)" size={20} /> Proposed Evidence-Grounded Answers
            </h3>

            {answers.length === 0 ? (
              <div style={{ color: 'var(--text-muted)', fontSize: '0.88rem' }}>No custom application form answers generated.</div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '1rem' }}>
                {answers.map((ans) => (
                  <div key={ans.id} style={{ padding: '0.85rem', background: 'rgba(15, 23, 42, 0.8)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
                    <div style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-muted)' }}>{ans.question}</div>
                    <div style={{ fontSize: '0.92rem', color: 'var(--text-main)', marginTop: '0.25rem', fontWeight: 500 }}>{ans.answer}</div>
                    <div style={{ marginTop: '0.4rem', display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem' }}>
                      <span style={{ color: ans.verified ? 'var(--success)' : 'var(--warning)' }}>
                        {ans.verified ? '✓ Verified Evidence' : '⚠ Requires Human Review'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div style={{ marginTop: '2rem', paddingTop: '1rem', borderTop: '1px solid var(--border-subtle)' }}>
              {!application.is_approved ? (
                <button onClick={handleApprove} className="btn btn-primary" style={{ width: '100%', padding: '0.85rem', fontSize: '1rem' }}>
                  <CheckCircle size={18} /> Approve Application & Enable Runner
                </button>
              ) : (
                <div style={{ background: 'rgba(52, 211, 153, 0.12)', border: '1px solid rgba(52, 211, 153, 0.3)', padding: '1rem', borderRadius: 'var(--radius-sm)', textAlign: 'center' }}>
                  <div style={{ color: 'var(--success)', fontWeight: 700, fontSize: '1rem' }}>Application Candidate Approved</div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                    Local workstation runner is authorized to execute this application workflow.
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
