import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Camera,
  Compass,
  Radio,
  Bell,
  BarChart2,
  Cpu,
  Activity,
  Smartphone,
  Upload,
  MapPin,
  Clock,
  X
} from 'lucide-react';

const Sidebar = ({ isOpen = false, onClose = () => {} }) => {
  const handleNavClick = () => {
    if (typeof onClose === 'function') onClose();
  };

  return (
    <>
      <div
        className={`sidebar-backdrop ${isOpen ? 'open' : ''}`}
        onClick={handleNavClick}
        aria-hidden="true"
      />
      <aside className={`sidebar ${isOpen ? 'open' : ''}`} aria-label="System Navigation">
        <div className="brand-header">
          <div className="brand-header-main">
            <div className="brand-logo-box">
              <Activity size={20} />
            </div>
            <div>
              <h1 className="brand-title">STMS Control</h1>
              <span className="brand-subtitle">Smart Traffic Management</span>
            </div>
          </div>
          <button
            type="button"
            className="sidebar-close-btn"
            onClick={handleNavClick}
            aria-label="Close navigation menu"
          >
            <X size={18} />
          </button>
        </div>

        <nav aria-label="Main Menu" className="sidebar-nav" onClick={(e) => { if (e.target.closest('a')) handleNavClick(); }}>
        <div className="nav-group-title">CORE OPERATIONS</div>
        <ul className="nav-list">
          <li className="nav-item">
            <NavLink to="/" end className={({ isActive }) => (isActive ? 'active' : '')}>
              <LayoutDashboard size={17} />
              <span>Main Dashboard</span>
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/control-room" className={({ isActive }) => (isActive ? 'active' : '')}>
              <Radio size={17} />
              <span>Live Control Room</span>
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/phone-streams" className={({ isActive }) => (isActive ? 'active' : '')}>
              <Smartphone size={17} />
              <span>Live Streams</span>
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/cameras" className={({ isActive }) => (isActive ? 'active' : '')}>
              <Camera size={17} />
              <span>Camera Setup</span>
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/sumo-simulation" className={({ isActive }) => (isActive ? 'active' : '')}>
              <Cpu size={17} />
              <span>SUMO Simulation</span>
            </NavLink>
          </li>
        </ul>

        <div className="nav-group-title">ANALYTICS &amp; SYSTEM</div>
        <ul className="nav-list">
          <li className="nav-item">
            <NavLink to="/analysis" className={({ isActive }) => (isActive ? 'active' : '')}>
              <Upload size={17} />
              <span>Video Analysis</span>
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/analytics" className={({ isActive }) => (isActive ? 'active' : '')}>
              <BarChart2 size={17} />
              <span>Analytics & Reports</span>
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/history" className={({ isActive }) => (isActive ? 'active' : '')}>
              <Clock size={17} />
              <span>Analysis History</span>
            </NavLink>
          </li>
          <li className="nav-item">
            <NavLink to="/system" className={({ isActive }) => (isActive ? 'active' : '')}>
              <Cpu size={17} />
              <span>System Health</span>
            </NavLink>
          </li>
        </ul>
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-footer-title">
          STMS Operations Portal
        </div>
        <div className="sidebar-footer-desc">
          Computer Vision &amp; SUMO Twin
        </div>
      </div>
    </aside>
    </>
  );
};

export default Sidebar;
