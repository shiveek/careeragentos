import React, { useState, useEffect } from 'react';
import ApiClient from '../api/client';
import { FileCode, Download, CheckCircle } from 'lucide-react';

export const ResumesView = () => {
  const [artifacts, setArtifacts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchArtifacts = async () => {
      try {
        const data = await ApiClient.getArtifacts();
        setArtifacts(data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchArtifacts();
  }, []);

  if (loading) {
    return <div style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-muted)' }}>Loading resume artifacts...</div>;
  }

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>Tailored Resumes & PDF Artifacts</h1>
        <p style={{ color: 'var(--text-muted)' }}>Generated ATS-optimized PDF documents backed by persistent artifact storage</p>
      </div>

      <div className="card">
        {artifacts.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
            No PDF artifacts rendered yet. Go to <a href="/jobs" style={{ color: 'var(--primary)' }}>Job Descriptions</a> to tailor a resume.
          </div>
        ) : (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>File Name</th>
                  <th>Storage Type</th>
                  <th>Status</th>
                  <th>Created Date</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {artifacts.map((art) => (
                  <tr key={art.id}>
                    <td style={{ fontWeight: 600 }}>{art.file_name}</td>
                    <td style={{ textTransform: 'uppercase', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                      {art.storage_type || 'S3'}
                    </td>
                    <td>
                      <span className="badge badge-online">{art.status}</span>
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                      {new Date(art.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <button
                        type="button"
                        onClick={() => ApiClient.downloadArtifact(art.id, art.file_name).catch((err) => alert(`Download failed: ${err.message}`))}
                        className="btn btn-secondary"
                        style={{ padding: '0.35rem 0.65rem', fontSize: '0.8rem' }}
                      >
                        <Download size={13} /> Download
                      </button>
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
