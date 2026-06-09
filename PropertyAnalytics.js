import React, { useState, useEffect } from 'react';

function PropertyAnalytics({ user, onLogout }) {
  const [analytics, setAnalytics] = useState(null);

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    const token = localStorage.getItem('access_token');
    try {
      const response = await fetch('/api/analytics/summary', {
        headers: { 'Authorization': Bearer  }
      });
      const data = await response.json();
      setAnalytics(data);
    } catch (error) {
      console.error('Error:', error);
    }
  };

  return (
    <div className="dashboard-container">
      <nav className="navbar">
        <h1>Property Analytics</h1>
        <div className="nav-links">
          <span>Welcome, {user?.first_name || user?.email}</span>
          <button onClick={() => window.location.href = '/dashboard'}>Dashboard</button>
          <button onClick={onLogout}>Logout</button>
        </div>
      </nav>
      <div className="stats-grid">
        <div className="stat-card">
          <h3>Total Properties</h3>
          <div className="stat-value">{analytics?.total_properties || 0}</div>
        </div>
        <div className="stat-card">
          <h3>Total Value</h3>
          <div className="stat-value">M</div>
        </div>
        <div className="stat-card">
          <h3>Average Price</h3>
          <div className="stat-value"></div>
        </div>
      </div>
    </div>
  );
}

export default PropertyAnalytics;
