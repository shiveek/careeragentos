import React from 'react';
import { Settings, ShieldCheck, Server, Cpu } from 'lucide-react';

export const SettingsView = () => {
  const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

  return (
    <div>
      <div style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.75rem', fontWeight: 800 }}>System Settings & Architecture</h1>
        <p style={{ color: 'var(--text-muted)' }}>CareerAgentOS Production Cloud & Runner Configuration</p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Server color="var(--primary)" size={20} /> Cloud API Environment
          </h3>
          <div style={{ marginTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem', fontSize: '0.9rem' }}>
            <div>
              <span style={{ color: 'var(--text-muted)' }}>API Base URL: </span>
              <code style={{ background: '#000', padding: '0.2rem 0.5rem', borderRadius: '4px', color: 'var(--primary)' }}>
                {apiBaseUrl}
              </code>
            </div>
            <div>
              <span style={{ color: 'var(--text-muted)' }}>Authentication: </span>
              <span style={{ color: 'var(--success)', fontWeight: 600 }}>Argon2 + JWT (HS256)</span>
            </div>
            <div>
              <span style={{ color: 'var(--text-muted)' }}>Object Storage: </span>
              <span style={{ color: 'var(--text-main)' }}>S3 / Local Artifact Storage Abstraction</span>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="card-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <ShieldCheck color="var(--success)" size={20} /> Scope & Privacy Guarantees
          </h3>
          <div style={{ marginTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.5rem', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            <div>✓ Local Playwright Runner operates exclusively on candidate PC</div>
            <div>✓ Zero external job site passwords stored in cloud backend</div>
            <div>✓ No automated CAPTCHA or MFA bypass algorithms</div>
            <div>✓ Strict evidence-grounding: Zero AI qualification fabrication</div>
            <div>✓ Idempotent task lease claiming & crash recovery</div>
          </div>
        </div>
      </div>
    </div>
  );
};
