import React, { useState, useEffect } from 'react';
import { BarChart2, TrendingUp, Gauge, Zap, AlertTriangle, RefreshCw } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar, Legend, CartesianGrid } from 'recharts';
import { useTheme } from '../context/ThemeContext';
import { getTrafficReadings } from '../services/api';
import StatusBadge from '../components/StatusBadge';

const VEHICLE_COLORS_LIGHT = {
  cars: '#0F766E',        // Primary Teal
  bikes: '#0D9488',       // Secondary Teal
  buses: '#D97706',       // Warning Amber
  trucks: '#64748B'       // Slate Gray
};

const VEHICLE_COLORS_DARK = {
  cars: '#14B8A6',        // Teal Accent
  bikes: '#5EEAD4',       // Soft Teal
  buses: '#FBBF24',       // Amber Accent
  trucks: '#94A3B8'       // Muted Slate
};

const TrafficAnalytics = () => {
  const { theme } = useTheme();
  const [readings, setReadings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [intervalSec, setIntervalSec] = useState(5); // Default 5-second aggregation

  const vehicleColors = theme === 'dark' ? VEHICLE_COLORS_DARK : VEHICLE_COLORS_LIGHT;

  const fetchReadings = async (isManual = false) => {
    try {
      if (isManual) setRefreshing(true);
      else setLoading(true);
      const res = await getTrafficReadings({ limit: 100 });
      if (res.success && res.data) {
        setReadings(res.data);
      }
    } catch (err) {
      console.error('Failed to fetch analytics readings:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchReadings();
  }, []);

  // Aggregate observations into intervalSec (default 5s) buckets.
  // Only emits buckets with real observations: preserves genuine 0-vehicle observations
  // and never fabricates artificial zero records for missing intervals.
  const timeSeriesData = React.useMemo(() => {
    if (!readings || readings.length === 0) return [];
    const bucketMs = intervalSec * 1000;
    const buckets = new Map();

    const sorted = [...readings].sort(
      (a, b) => new Date(a.timestamp || 0).getTime() - new Date(b.timestamp || 0).getTime()
    );

    sorted.forEach((r, idx) => {
      const tsMs = r.timestamp ? new Date(r.timestamp).getTime() : idx * bucketMs;
      if (Number.isNaN(tsMs)) return;
      const bStart = Math.floor(tsMs / bucketMs) * bucketMs;
      const counts = r.corridorCounts || r.vehicleCounts || {};
      const cars = Number(counts.cars || 0);
      const bikes = Number(counts.motorcycles || 0);
      const buses = Number(counts.buses || 0);
      const trucks = Number(counts.trucks || 0);
      const total = Number(counts.total ?? (cars + bikes + buses + trucks));

      if (!buckets.has(bStart)) {
        const d1 = new Date(bStart);
        const d2 = new Date(bStart + bucketMs);
        const fmt = (d) => d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
        buckets.set(bStart, {
          bucketStart: bStart,
          time: `${fmt(d1)}–${fmt(d2)}`,
          cars: 0,
          bikes: 0,
          buses: 0,
          trucks: 0,
          totalVehicles: 0,
          speedSum: 0,
          flowSum: 0,
          obsCount: 0,
          congestion: r.congestionLevel || 'LOW'
        });
      }
      const b = buckets.get(bStart);
      b.cars += cars;
      b.bikes += bikes;
      b.buses += buses;
      b.trucks += trucks;
      b.totalVehicles += total;
      b.speedSum += Number(r.averageSpeedKmh || 0);
      b.flowSum += Number(r.trafficFlowVehiclesPerHour || 0);
      b.obsCount += 1;
      b.congestion = r.congestionLevel || b.congestion;
    });

    return Array.from(buckets.values())
      .sort((a, b) => a.bucketStart - b.bucketStart)
      .map((b) => ({
        time: b.time,
        cars: b.cars,
        bikes: b.bikes,
        buses: b.buses,
        trucks: b.trucks,
        totalVehicles: b.totalVehicles,
        speed: Number((b.speedSum / b.obsCount).toFixed(1)),
        flow: Math.round(b.flowSum / b.obsCount),
        observations: b.obsCount,
        congestion: b.congestion
      }));
  }, [readings, intervalSec]);

  if (loading) {
    return (
      <div className="loading-box" role="status">
        <div className="spinner" aria-hidden="true"></div>
        <p>Loading Historical Traffic Analytics...</p>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2 className="page-title">Corridor Traffic Analytics</h2>
          <p className="page-subtitle">
            Historical time-series telemetry of vehicle classifications, speed trends, volume flow rates, and density indicators.
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
          <div style={{ display: 'inline-flex', gap: '0.25rem', background: 'var(--bg-surface-elevated)', padding: '0.2rem', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
            {[5, 10, 30, 60].map((sec) => (
              <button
                key={sec}
                type="button"
                onClick={() => setIntervalSec(sec)}
                className={intervalSec === sec ? 'btn-primary' : 'btn-secondary'}
                style={{ padding: '0.25rem 0.55rem', fontSize: '0.74rem' }}
              >
                {sec === 60 ? '1m' : `${sec}s`}
              </button>
            ))}
          </div>
          <button
            onClick={() => fetchReadings(true)}
            disabled={refreshing}
            className="btn-secondary"
          >
            <RefreshCw size={14} className={refreshing ? 'animate-spin' : ''} />
            <span>{refreshing ? 'Updating...' : 'Refresh Records'}</span>
          </button>
        </div>
      </div>

      {readings.length === 0 ? (
        <div className="glass-panel empty-box">
          <AlertTriangle size={32} color="var(--status-mod-text)" />
          <p>No historical traffic readings recorded in database yet. Run an analysis on a video to populate telemetry.</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          
          {/* Corridor Traffic Alerts / Total Vehicles (5-Second Interval Aggregation) */}
          <div className="glass-panel">
            <h3 style={{ fontSize: '0.95rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <BarChart2 size={15} color="var(--brand-primary)" />
              <span>Corridor Traffic Alerts — Vehicles per {intervalSec === 60 ? '1-Minute' : `${intervalSec}-Second`} Interval</span>
            </h3>
            <div style={{ height: '240px' }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={timeSeriesData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                  <XAxis dataKey="time" stroke="var(--text-subtle)" fontSize={10.5} tickLine={false} />
                  <YAxis stroke="var(--text-subtle)" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-surface)',
                      borderColor: 'var(--border-subtle)',
                      borderRadius: '8px',
                      fontSize: '12px',
                      color: 'var(--text-primary)',
                      boxShadow: 'var(--shadow-md)'
                    }}
                  />
                  <Bar dataKey="totalVehicles" name="Total Vehicles" fill="var(--brand-primary)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Stacked Classification Area Chart */}
          <div className="glass-panel">
            <h3 style={{ fontSize: '0.95rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <TrendingUp size={15} color="var(--brand-primary)" />
              <span>Vehicle Classification Distribution Over Time</span>
            </h3>
            <div style={{ height: '260px' }}>
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={timeSeriesData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                  <XAxis dataKey="time" stroke="var(--text-subtle)" fontSize={11} tickLine={false} />
                  <YAxis stroke="var(--text-subtle)" fontSize={11} tickLine={false} />
                  <Tooltip 
                    contentStyle={{ 
                      backgroundColor: 'var(--bg-surface)', 
                      borderColor: 'var(--border-subtle)', 
                      borderRadius: '8px',
                      fontSize: '12px',
                      color: 'var(--text-primary)',
                      boxShadow: 'var(--shadow-md)'
                    }} 
                  />
                  <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '8px', color: 'var(--text-secondary)' }} />
                  <Area type="monotone" dataKey="cars" name="Cars" stackId="1" stroke={vehicleColors.cars} fill={vehicleColors.cars} fillOpacity={0.35} />
                  <Area type="monotone" dataKey="bikes" name="Motorcycles" stackId="1" stroke={vehicleColors.bikes} fill={vehicleColors.bikes} fillOpacity={0.35} />
                  <Area type="monotone" dataKey="buses" name="Buses" stackId="1" stroke={vehicleColors.buses} fill={vehicleColors.buses} fillOpacity={0.35} />
                  <Area type="monotone" dataKey="trucks" name="Trucks" stackId="1" stroke={vehicleColors.trucks} fill={vehicleColors.trucks} fillOpacity={0.35} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Average Speed & Hourly Flow Rate Grid */}
          <div className="grid-2-responsive">
            <div className="glass-panel">
              <h3 style={{ fontSize: '0.95rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                <Gauge size={15} color="var(--brand-teal)" />
                <span>Calibrated Average Speed (km/h)</span>
              </h3>
              <div style={{ height: '200px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={timeSeriesData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis dataKey="time" stroke="var(--text-subtle)" fontSize={11} tickLine={false} />
                    <YAxis stroke="var(--text-subtle)" fontSize={11} tickLine={false} />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'var(--bg-surface)', 
                        borderColor: 'var(--border-subtle)', 
                        borderRadius: '8px',
                        fontSize: '12px',
                        color: 'var(--text-primary)',
                        boxShadow: 'var(--shadow-md)'
                      }} 
                    />
                    <Bar dataKey="speed" name="Speed (km/h)" fill="var(--brand-teal)" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="glass-panel">
              <h3 style={{ fontSize: '0.95rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                <Zap size={15} color="var(--brand-saffron)" />
                <span>Calculated Volume Flow Rate (veh/h)</span>
              </h3>
              <div style={{ height: '200px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={timeSeriesData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid stroke="var(--border-subtle)" strokeDasharray="3 3" />
                    <XAxis dataKey="time" stroke="var(--text-subtle)" fontSize={11} tickLine={false} />
                    <YAxis stroke="var(--text-subtle)" fontSize={11} tickLine={false} />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'var(--bg-surface)', 
                        borderColor: 'var(--border-subtle)', 
                        borderRadius: '8px',
                        fontSize: '12px',
                        color: 'var(--text-primary)',
                        boxShadow: 'var(--shadow-md)'
                      }} 
                    />
                    <Bar dataKey="flow" name="Flow (veh/h)" fill="var(--brand-saffron)" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Historical Readings Log Table */}
          <div className="glass-panel">
            <h3 style={{ fontSize: '0.95rem', fontWeight: '700', color: 'var(--text-primary)', marginBottom: '0.85rem' }}>
              Aggregated Window Readings Log ({readings.length})
            </h3>
            <div className="table-wrapper">
              <table className="custom-table">
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>Corridor / Camera</th>
                    <th>Total Count</th>
                    <th>Class Breakdown</th>
                    <th>Speed (km/h)</th>
                    <th>Flow (veh/h)</th>
                    <th>Congestion</th>
                  </tr>
                </thead>
                <tbody>
                  {readings.slice(-15).reverse().map((r, i) => {
                    const counts = r.corridorCounts || r.vehicleCounts || {};
                    return (
                      <tr key={r._id || i}>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem' }}>
                          {r.timestamp ? new Date(r.timestamp).toLocaleString() : `T${i}`}
                        </td>
                        <td>
                          <span style={{ fontWeight: '600', color: 'var(--text-primary)' }}>{r.roadId}</span>
                          <span style={{ display: 'block', fontSize: '0.725rem', color: 'var(--text-subtle)' }}>{r.cameraId}</span>
                        </td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontWeight: '700', color: 'var(--brand-primary)' }}>
                          {counts.total || 0}
                        </td>
                        <td style={{ fontSize: '0.775rem', color: 'var(--text-muted)' }}>
                          C:{counts.cars || 0} | M:{counts.motorcycles || 0} | B:{counts.buses || 0} | T:{counts.trucks || 0}
                        </td>
                        <td style={{ fontFamily: 'var(--font-mono)' }}>
                          {r.averageSpeedKmh || 0}
                        </td>
                        <td style={{ fontFamily: 'var(--font-mono)' }}>
                          {r.trafficFlowVehiclesPerHour || 0}
                        </td>
                        <td>
                          <StatusBadge level={r.congestionLevel || 'LOW'} />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

        </div>
      )}
    </div>
  );
};

export default TrafficAnalytics;
