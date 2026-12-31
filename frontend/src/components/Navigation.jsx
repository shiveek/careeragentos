import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import ApiClient from '../api/client';
import { 
  LayoutDashboard, 
  User, 
  FileText, 
  Target, 
  FileCode, 
  Briefcase, 
  Cpu, 
  Settings, 
  LogOut 
} from 'lucide-react';

export const Navigation = ({ children }) => {
  const { user, logout } = useAuth();
  const [runnerOnline, setRunnerOnline] = useState(false);

  useEffect(() => {
    const checkRunners = async () => {
      try {
        const runners = await ApiClient.getRunners();
        const active = runners.some(r => r.status === 'ONLINE');
        setRunnerOnline(active);
      } catch (e) {
        setRunnerOnline(false);
      }
    };

    if (user) {
      checkRunners();
      const interval = setInterval(checkRunners, 15000);
      return () => clearInterval(interval);
    }
  }, [user]);

  if (!user) return children;

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">CA</div>
          <div>
            <div className="brand-title">CareerAgentOS</div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-subtle)' }}>Production Cloud v0.1.0</div>
          </div>
        </div>

        <nav className="nav-menu">
          <NavLink to="/dashboard" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <LayoutDashboard size={18} /> Dashboard
          </NavLink>
          <NavLink to="/profile" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <User size={18} /> Profile & Skills
          </NavLink>

          <NavLink to="/job-sources" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Settings size={18} /> Job Sources
          </NavLink>
          <NavLink to="/recommended-jobs" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Target size={18} /> Discovered Jobs
          </NavLink>
          <NavLink to="/search-profile" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <User size={18} /> Discovery Criteria
          </NavLink>

          <NavLink to="/jobs" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <FileText size={18} /> Manual JDs
          </NavLink>
          <NavLink to="/matches" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Target size={18} /> Job Fit Engine
          </NavLink>
          <NavLink to="/resumes" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <FileCode size={18} /> Resumes & PDFs
          </NavLink>
          <NavLink to="/applications" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Briefcase size={18} /> Applications
          </NavLink>
          <NavLink to="/discovery-activity" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Cpu size={18} /> Discovery Log
          </NavLink>
          <NavLink to="/runner" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <Cpu size={18} /> Local Runner
          </NavLink>
        </nav>

        <div style={{ padding: '1rem 0.5rem', borderTop: '1px solid var(--border-subtle)', marginTop: 'auto' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Local Runner:</span>
            <span className={`badge ${runnerOnline ? 'badge-online' : 'badge-offline'}`}>
              {runnerOnline ? 'Online' : 'Offline'}
            </span>
          </div>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-main)', fontWeight: 600, marginBottom: '0.5rem' }}>
            {user.full_name || user.email}
          </div>
          <button onClick={logout} className="btn btn-secondary" style={{ width: '100%', padding: '0.45rem' }}>
            <LogOut size={15} /> Sign Out
          </button>
        </div>
      </aside>

      <main className="main-content">
        {children}
      </main>
    </div>
  );
};
