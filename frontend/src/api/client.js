const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

class ApiClient {
  static getAuthToken() {
    return localStorage.getItem('ca_token');
  }

  static setAuthToken(token) {
    if (token) {
      localStorage.setItem('ca_token', token);
    } else {
      localStorage.removeItem('ca_token');
    }
  }

  static async request(endpoint, options = {}) {
    const token = this.getAuthToken();
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const config = {
      ...options,
      headers,
    };

    const response = await fetch(`${API_BASE_URL}${endpoint}`, config);

    if (response.status === 401) {
      this.setAuthToken(null);
      if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
        window.location.href = '/login';
      }
    }

    if (response.status === 204) {
      return null;
    }

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      let errorMsg = `Request failed with status ${response.status}`;
      if (typeof data.detail === 'string') {
        errorMsg = data.detail;
      } else if (Array.isArray(data.detail)) {
        errorMsg = data.detail.map((e) => `${(e.loc || []).slice(-1)[0] || 'field'}: ${e.msg}`).join('; ');
      } else if (data.message) {
        errorMsg = data.message;
      }
      throw new Error(errorMsg);
    }

    return data;
  }

  // Auth Endpoints
  static async login(email, password) {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const response = await fetch(`${API_BASE_URL}/api/v1/auth/token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: formData.toString(),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || 'Login failed');
    }

    this.setAuthToken(data.access_token);
    return data;
  }

  static async register(email, password, fullName) {
    return this.request('/api/v1/users', {
      method: 'POST',
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
  }

  static async getCurrentUser() {
    return this.request('/api/v1/users/me');
  }

  // Candidate Profile
  static async getCandidateProfile() {
    return this.request('/api/v1/candidate-profile');
  }

  static async updateCandidateProfile(profileData, isExisting = false) {
    const payload = {
      headline: profileData.headline,
      summary: profileData.summary,
      location: profileData.location,
      graduation_year: profileData.graduation_year || null,
      preferred_roles: profileData.preferred_roles || null,
    };
    return this.request('/api/v1/candidate-profile', {
      method: isExisting ? 'PUT' : 'POST',
      body: JSON.stringify(payload),
    });
  }

  // Job Descriptions
  static async getJobs() {
    return this.request('/api/v1/jd');
  }

  static async getJob(id) {
    return this.request(`/api/v1/jd/${id}`);
  }

  static async analyzeJob(description) {
    return this.request('/api/v1/jd/analyze', {
      method: 'POST',
      body: JSON.stringify({ description }),
    });
  }

  // Job Matches
  static async getMatches() {
    return this.request('/api/v1/matches');
  }

  static async getMatch(id) {
    return this.request(`/api/v1/matches/${id}`);
  }

  static async computeMatch(jdId) {
    return this.request(`/api/v1/matches/${jdId}`, {
      method: 'POST',
    });
  }

  // Resumes
  static async getResumes() {
    return this.request('/api/v1/resumes');
  }

  static async createResume(title, rawText) {
    return this.request('/api/v1/resumes', {
      method: 'POST',
      body: JSON.stringify({ title, raw_text: rawText }),
    });
  }

  static async getResume(id) {
    return this.request(`/api/v1/resumes/${id}`);
  }

  static async tailorResume(masterResumeId, jobDescriptionId, matchId) {
    return this.request('/api/v1/resume-tailoring', {
      method: 'POST',
      body: JSON.stringify({
        master_resume_id: masterResumeId,
        job_description_id: jobDescriptionId,
        match_id: matchId,
      }),
    });
  }

  static async renderArtifact(tailoringId) {
    return this.request(`/api/v1/resume-artifacts/render/${tailoringId}`, {
      method: 'POST',
    });
  }

  static async getArtifacts() {
    return this.request('/api/v1/resume-artifacts');
  }

  static async downloadArtifact(artifactId, fileName = 'resume.pdf') {
    const token = this.getAuthToken();
    const response = await fetch(`${API_BASE_URL}/api/v1/resume-artifacts/${artifactId}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) {
      throw new Error(`Download failed with status ${response.status}`);
    }
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  }

  // Applications & Tasks
  static async getApplications() {
    return this.request('/api/v1/applications');
  }

  static async getApplication(id) {
    return this.request(`/api/v1/applications/${id}`);
  }

  static async getTasks() {
    return this.request('/api/v1/application-tasks');
  }

  static async resumeTask(taskId) {
    return this.request(`/api/v1/application-tasks/${taskId}/resume`, {
      method: 'POST',
    });
  }

  // Runners
  static async getRunners() {
    return this.request('/api/v1/runners');
  }

  static async enrollRunner(name = 'My Local Runner') {
    return this.request('/api/v1/runners/enroll', {
      method: 'POST',
      body: JSON.stringify({ name }),
    });
  }

  static async revokeRunner(runnerId) {
    return this.request(`/api/v1/runners/${runnerId}/revoke`, {
      method: 'POST',
    });
  }

  // Job Discovery & Scheduling
  static async getJobSources() {
    return this.request('/api/v1/job-sources');
  }

  static async createJobSource(data) {
    return this.request('/api/v1/job-sources', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  static async syncJobSource(sourceId) {
    return this.request(`/api/v1/job-sources/${sourceId}/sync`, {
      method: 'POST',
    });
  }

  static async deleteJobSource(sourceId) {
    return this.request(`/api/v1/job-sources/${sourceId}`, {
      method: 'DELETE',
    });
  }

  static async getJobListings() {
    return this.request('/api/v1/job-listings');
  }

  static async getSearchProfile() {
    return this.request('/api/v1/job-search-profiles');
  }

  static async updateSearchProfile(data) {
    return this.request('/api/v1/job-search-profiles', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  static async getApplicationPolicy() {
    return this.request('/api/v1/job-application-policies');
  }

  static async updateApplicationPolicy(data) {
    return this.request('/api/v1/job-application-policies', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  static async getRecommendations() {
    return this.request('/api/v1/job-recommendations');
  }

  static async getJobSchedules() {
    return this.request('/api/v1/job-schedules');
  }

  static async createJobSchedule(data) {
    return this.request('/api/v1/job-schedules', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }
}

export default ApiClient;
