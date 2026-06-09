import React, { useState, useEffect } from 'react';

function Dashboard({ user, onLogout }) {
  const [properties, setProperties] = useState([]);
  const [analytics, setAnalytics] = useState(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    const token = localStorage.getItem('access_token');
    try {
      const propertiesRes = await fetch('/api/properties', {
        headers: { 'Authorization': Bearer  }
      });
      const propertiesData = await propertiesRes.json();
      setProperties(propertiesData.properties || []);

      const analyticsRes = await fetch('/api/analytics/summary', {
        headers: { 'Authorization': Bearer  }
      });
      const analyticsData = await analyticsRes.json();
      setAnalytics(analyticsData);
    } catch (error) {
      console.error('Error:', error);
    }
  };

  return (
    <div className="dashboard-container">
      <nav className="navbar">
        <h1>Real Estate Analytics</h1>
        <div className="nav-links">
          <span>Welcome, {user?.first_name || user?.email}</span>
          <button onClick={() => window.location.href = '/analytics'}>Analytics</button>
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

      <div className="properties-table">
        <h3>Your Properties</h3>
        <table>
          <thead>
            <tr><th>Address</th><th>Price</th><th>Bedrooms</th><th>Bathrooms</th></tr>
          </thead>
          <tbody>
            {properties.map(prop => (
              <tr key={prop.id}>
                <td>{prop.address}</td>
                <td></td>
                <td>{prop.bedrooms || '-'}</td>
                <td>{prop.bathrooms || '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default Dashboard;
