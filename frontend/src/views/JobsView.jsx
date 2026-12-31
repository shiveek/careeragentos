import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { FileText, Target, FileCode, CheckCircle, AlertCircle, Download, Sparkles } from 'lucide-react';

export const JobsView = () => {
  const [jobs, setJobs] = useState([]);
  const [rawText, setRawText] = useState('');
  const [sourceUrl, setSourceUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedJob, setSelectedJob] = useState(null);
  const [matchResult, setMatchResult] = useState(null);
  const [tailoredResult, setTailoredResult] = useState(null);
  const [artifact, setArtifact] = useState(null);
  const [actionMessage, setActionMessage] = useState('');

  const fetchJobs = async () => {
    try {
      const data = await ApiClient.getJobs();
      setJobs(data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!rawText.trim()) return;
    setLoading(true);
    setActionMessage('Analyzing Job Description...');
    try {
      const newJob = await ApiClient.analyzeJob(rawText);
      setRawText('');
      setSourceUrl('');
      fetchJobs();
      setSelectedJob(newJob);
      setActionMessage('Job Description analyzed successfully!');
    } catch (err) {
      setActionMessage(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleComputeMatch = async (jobId) => {
    setLoading(true);
    setActionMessage('Computing semantic job fit...');
    try {
      const match = await ApiClient.computeMatch(jobId);
      setMatchResult(match);
      setActionMessage('Job match computed!');
    } catch (err) {
      setActionMessage(`Match Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleTailorResume = async (jobId) => {
    setLoading(true);
    setActionMessage('Generating evidence-grounded resume tailoring...');
    try {
      const resumes = await ApiClient.getResumes();
      if (!resumes || resumes.length === 0) {
        throw new Error('No master resume document found in candidate knowledge base.');
      }
      const masterResumeId = resumes[0].id;
      const match = matchResult && matchResult.job_description_id === jobId
        ? matchResult
        : await ApiClient.computeMatch(jobId);
      setMatchResult(match);
      const tail = await ApiClient.tailorResume(masterResumeId, jobId, match.id);
      setTailoredResult(tail);
      
      setActionMessage('Rendering ATS PDF Artifact...');
      const art = await ApiClient.renderArtifact(tail.id);
      setArtifact(art);
      setActionMessage('Resume tailored and PDF rendered!');
    } catch (err) {
      setActionMessage(`Tailoring Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Job Description & Tailoring Studio</h1>
        <p style={{ color: 'var(--text-muted)' }}>Analyze target roles, score fit, and produce evidence-grounded ATS resumes</p>
      </div>

      {actionMessage && (
        <div className="card" style={{ padding: '0.85rem 1.25rem', borderLeft: '4px solid var(--primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
          {actionMessage}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
        {/* Left Column: Submit New JD */}
        <div>
          <div className="card">
            <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <FileText color="var(--primary)" size={20} /> Analyze Job Description
            </h3>
            <form onSubmit={handleAnalyze}>
              <div className="form-group">
                <label className="form-label">Job Listing URL (Optional)</label>
                <input
                  type="url"
                  className="form-input"
                  value={sourceUrl}
                  onChange={(e) => setSourceUrl(e.target.value)}
                  placeholder="https://careers.company.com/job/123"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Job Raw Text / Requirements</label>
                <textarea
                  className="form-textarea"
                  rows={8}
                  value={rawText}
                  onChange={(e) => setRawText(e.target.value)}
                  placeholder="Paste complete job description requirements here..."
                  required
                />
              </div>

              <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={loading}>
                <Sparkles size={16} /> {loading ? 'Processing...' : 'Analyze Job Description'}
              </button>
            </form>
          </div>

          {/* List of Analyzed JDs */}
          <div className="card">
            <h3 className="card-title">Analyzed Job Listings</h3>
            {jobs.length === 0 ? (
              <div style={{ color: 'var(--text-muted)', fontSize: '0.88rem' }}>No job descriptions analyzed yet.</div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                {jobs.map((j) => (
                  <div
                    key={j.id}
                    onClick={() => { setSelectedJob(j); setMatchResult(null); setTailoredResult(null); setArtifact(null); }}
                    style={{
                      padding: '0.85rem',
                      borderRadius: 'var(--radius-sm)',
                      background: selectedJob?.id === j.id ? 'rgba(56, 189, 248, 0.12)' : 'rgba(255, 255, 255, 0.03)',
                      border: selectedJob?.id === j.id ? '1px solid var(--primary)' : '1px solid var(--border-subtle)',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ fontWeight: 600 }}>{j.role_title || 'Analyzed Job'}</div>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{j.company_name || 'Employer'}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Selected Job Details & Match Engine */}
        <div>
          {selectedJob ? (
            <div className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1rem' }}>
                <div>
                  <h2 style={{ fontSize: '1.3rem', fontWeight: 700 }}>{selectedJob.role_title || 'Job Details'}</h2>
                  <div style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>{selectedJob.company_name}</div>
                </div>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button onClick={() => handleComputeMatch(selectedJob.id)} className="btn btn-secondary" style={{ fontSize: '0.82rem' }}>
                    <Target size={14} /> Score Fit
                  </button>
                  <button onClick={() => handleTailorResume(selectedJob.id)} className="btn btn-primary" style={{ fontSize: '0.82rem' }}>
                    <Sparkles size={14} /> Tailor Resume
                  </button>
                </div>
              </div>

              {/* Match Results */}
              {matchResult && (
                <div style={{ background: 'rgba(15, 23, 42, 0.8)', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)', marginBottom: '1.25rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                    <span style={{ fontWeight: 600 }}>Overall Match Score:</span>
                    <span style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--primary)' }}>{matchResult.overall_score}%</span>
                  </div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>{matchResult.explanation}</div>
                </div>
              )}

              {/* Artifact Download */}
              {artifact && (
                <div style={{ background: 'rgba(52, 211, 153, 0.1)', padding: '1rem', borderRadius: 'var(--radius-sm)', border: '1px solid rgba(52, 211, 153, 0.3)', marginBottom: '1.25rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <div style={{ fontWeight: 600, color: 'var(--success)' }}>ATS Resume PDF Ready</div>
                      <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{artifact.file_name}</div>
                    </div>
                    <button
                      type="button"
                      onClick={() => ApiClient.downloadArtifact(artifact.id, artifact.file_name).catch((err) => setActionMessage(`Download Error: ${err.message}`))}
                      className="btn btn-primary"
                      style={{ padding: '0.45rem 0.85rem', fontSize: '0.82rem' }}
                    >
                      <Download size={14} /> Download PDF
                    </button>
                  </div>
                </div>
              )}

              <div style={{ fontSize: '0.85rem', color: 'var(--text-subtle)', whiteSpace: 'pre-wrap', maxHeight: '300px', overflowY: 'auto' }}>
                {selectedJob.raw_description}
              </div>
            </div>
          ) : (
            <div className="card" style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
              Select an analyzed job listing on the left to view details and tailor your resume.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
