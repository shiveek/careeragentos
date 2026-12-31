import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import { Navigation } from './components/Navigation';
import { LoginView } from './views/LoginView';
import { RegisterView } from './views/RegisterView';
import { DashboardView } from './views/DashboardView';
import { ProfileView } from './views/ProfileView';
import { JobsView } from './views/JobsView';
import { MatchesView } from './views/MatchesView';
import { ResumesView } from './views/ResumesView';
import { ApplicationsView } from './views/ApplicationsView';
import { RunnerView } from './views/RunnerView';
import { SettingsView } from './views/SettingsView';
import { JobSourcesView } from './views/JobSourcesView';
import { SearchProfileView } from './views/SearchProfileView';
import { RecommendedJobsView } from './views/RecommendedJobsView';
import { DiscoveryActivityView } from './views/DiscoveryActivityView';
import { ApplicationReviewView } from './views/ApplicationReviewView';

const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return <div style={{ display: 'flex', height: '100vh', alignItems: 'center', justifyContent: 'center' }}>Loading Session...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <Navigation>{children}</Navigation>;
};

export const App = () => {
  return (
    <Routes>
      <Route path="/login" element={<LoginView />} />
      <Route path="/register" element={<RegisterView />} />
      
      <Route path="/dashboard" element={<ProtectedRoute><DashboardView /></ProtectedRoute>} />
      <Route path="/profile" element={<ProtectedRoute><ProfileView /></ProtectedRoute>} />
      <Route path="/job-sources" element={<ProtectedRoute><JobSourcesView /></ProtectedRoute>} />
      <Route path="/search-profile" element={<ProtectedRoute><SearchProfileView /></ProtectedRoute>} />
      <Route path="/recommended-jobs" element={<ProtectedRoute><RecommendedJobsView /></ProtectedRoute>} />
      <Route path="/discovery-activity" element={<ProtectedRoute><DiscoveryActivityView /></ProtectedRoute>} />
      
      <Route path="/jobs" element={<ProtectedRoute><JobsView /></ProtectedRoute>} />
      <Route path="/matches" element={<ProtectedRoute><MatchesView /></ProtectedRoute>} />
      <Route path="/resumes" element={<ProtectedRoute><ResumesView /></ProtectedRoute>} />
      <Route path="/applications" element={<ProtectedRoute><ApplicationsView /></ProtectedRoute>} />
      <Route path="/applications/:id/review" element={<ProtectedRoute><ApplicationReviewView /></ProtectedRoute>} />
      <Route path="/runner" element={<ProtectedRoute><RunnerView /></ProtectedRoute>} />
      <Route path="/settings" element={<ProtectedRoute><SettingsView /></ProtectedRoute>} />

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
};
