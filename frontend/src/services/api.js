import axios from 'axios';

const API_URL = `${process.env.REACT_APP_BACKEND_URL}/api`;

const getAuthHeader = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

export const api = {
  // Logs
  uploadLogs: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await axios.post(`${API_URL}/logs/upload`, formData, {
      headers: {
        ...getAuthHeader(),
        'Content-Type': 'multipart/form-data'
      }
    });
    return response.data;
  },

  getLogs: async (limit = 100, threatType = null) => {
    const params = { limit };
    if (threatType) params.threat_type = threatType;
    
    const response = await axios.get(`${API_URL}/logs`, {
      headers: getAuthHeader(),
      params
    });
    return response.data;
  },

  getLog: async (logId) => {
    const response = await axios.get(`${API_URL}/logs/${logId}`, {
      headers: getAuthHeader()
    });
    return response.data;
  },

  // Alerts
  getAlerts: async (status = null, severity = null, limit = 100) => {
    const params = { limit };
    if (status) params.status = status;
    if (severity) params.severity = severity;
    
    const response = await axios.get(`${API_URL}/alerts`, {
      headers: getAuthHeader(),
      params
    });
    return response.data;
  },

  updateAlertFeedback: async (alertId, feedback, comment) => {
    const response = await axios.put(
      `${API_URL}/alerts/${alertId}/feedback`,
      { feedback, comment },
      { headers: getAuthHeader() }
    );
    return response.data;
  },

  // Dashboard
  getDashboardStats: async () => {
    const response = await axios.get(`${API_URL}/dashboard/stats`, {
      headers: getAuthHeader()
    });
    return response.data;
  },

  getNetworkActivity: async () => {
    const response = await axios.get(`${API_URL}/dashboard/network-activity`, {
      headers: getAuthHeader()
    });
    return response.data;
  }
};
