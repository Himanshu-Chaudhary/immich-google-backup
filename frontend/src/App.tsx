import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './components/Dashboard';
import PhotoScanner from './components/PhotoScanner';
import AuthStatus from './components/AuthStatus';
import JobManager from './components/JobManager';

function App() {
  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/scan" element={<PhotoScanner />} />
          <Route path="/auth" element={<AuthStatus />} />
          <Route path="/jobs" element={<JobManager />} />
        </Routes>
      </Layout>
    </Router>
  );
}

export default App; 