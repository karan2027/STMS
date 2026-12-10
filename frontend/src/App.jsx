import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { VideoAnalysisProvider } from './context/VideoAnalysisContext';
import Sidebar from './components/Sidebar';
import Navbar from './components/Navbar';

// Core Pages
import Dashboard from './pages/Dashboard';
import LiveControlRoom from './pages/LiveControlRoom';
import PhoneStreams from './pages/PhoneStreams';
import CameraManagement from './pages/CameraManagement';
import SumoSimulation from './pages/SumoSimulation';

// Analytics & System
import TrafficAnalytics from './pages/TrafficAnalytics';
import VideoAnalysis from './pages/VideoAnalysis';
import AnalysisHistory from './pages/AnalysisHistory';
import SystemHealth from './pages/SystemHealth';

function App() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setMobileNavOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  return (
    <ThemeProvider>
      <VideoAnalysisProvider>
      <Router>
        <div className="app-container">
          <Sidebar isOpen={mobileNavOpen} onClose={() => setMobileNavOpen(false)} />
          <div className="main-wrapper">
            <Navbar
              selectedRoad="ROAD001"
              selectedCamera="CAM001"
              onToggleMenu={() => setMobileNavOpen((prev) => !prev)}
              isMenuOpen={mobileNavOpen}
            />
            <main className="page-content">
              <Routes>
                {/* Core Operations */}
                <Route path="/" element={<Dashboard />} />
                <Route path="/control-room" element={<LiveControlRoom />} />
                <Route path="/phone-streams" element={<PhoneStreams />} />
                <Route path="/live" element={<PhoneStreams />} />
                <Route path="/cameras" element={<CameraManagement />} />
                <Route path="/sumo-simulation" element={<SumoSimulation />} />

                {/* Analytics & System */}
                <Route path="/analysis" element={<VideoAnalysis />} />
                <Route path="/analytics" element={<TrafficAnalytics />} />
                <Route path="/history" element={<AnalysisHistory />} />
                <Route path="/system" element={<SystemHealth />} />
              </Routes>
            </main>
          </div>
        </div>
      </Router>
      </VideoAnalysisProvider>
    </ThemeProvider>
  );
}

export default App;
