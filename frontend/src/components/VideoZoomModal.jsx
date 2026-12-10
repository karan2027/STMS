import React, { useRef, useState, useEffect } from 'react';
import {
  X,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Maximize2,
  Play,
  Pause,
  Volume2,
  VolumeX,
  ArrowLeft
} from 'lucide-react';
import StatusBadge from './StatusBadge';

/**
 * Full-screen & zoomable individual directional video inspector modal.
 * Preserves the parent video grid and analysis results while inspecting one stream.
 */
const VideoZoomModal = ({ directionItem, onClose }) => {
  const modalRef = useRef(null);
  const videoRef = useRef(null);

  const [zoom, setZoom] = useState(1);
  const [fitMode, setFitMode] = useState('contain'); // 'contain' | 'cover'
  const [playing, setPlaying] = useState(true);
  const [muted, setMuted] = useState(true);
  const [volume, setVolume] = useState(0.7);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(directionItem?.videoDurationSec || 0);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  if (!directionItem) return null;

  const videoUrl =
    directionItem.annotatedVideoUrl ||
    (directionItem.processedVideoFilename
      ? `/outputs/${encodeURIComponent(directionItem.processedVideoFilename)}`
      : directionItem.filename
        ? `/videos/${encodeURIComponent(directionItem.filename)}`
        : '');

  const togglePlay = () => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) {
      v.play().catch(() => {});
      setPlaying(true);
    } else {
      v.pause();
      setPlaying(false);
    }
  };

  const toggleMute = () => {
    const v = videoRef.current;
    if (!v) return;
    const next = !muted;
    v.muted = next;
    setMuted(next);
  };

  const handleVolumeChange = (e) => {
    const val = Number(e.target.value);
    setVolume(val);
    if (videoRef.current) {
      videoRef.current.volume = val;
      videoRef.current.muted = val === 0;
      setMuted(val === 0);
    }
  };

  const handleSeek = (e) => {
    const t = Number(e.target.value);
    setCurrentTime(t);
    if (videoRef.current) {
      videoRef.current.currentTime = t;
    }
  };

  const handleFullscreen = () => {
    const el = modalRef.current;
    if (!el) return;
    if (!document.fullscreenElement && el.requestFullscreen) {
      el.requestFullscreen().catch(() => {});
    } else if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  };

  const counts = directionItem.counts || {};
  const density = directionItem.densityLevel || directionItem.traffic?.densityLevel || 'LOW';

  return (
    <div
      ref={modalRef}
      role="dialog"
      aria-modal="true"
      aria-label={`${directionItem.direction} Video Inspector`}
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 9999,
        background: 'rgba(6, 12, 18, 0.92)',
        display: 'flex',
        flexDirection: 'column',
        padding: '1rem',
        gap: '0.75rem'
      }}
    >
      {/* Top Bar */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '0.6rem',
          background: '#0F1E28',
          padding: '0.65rem 1rem',
          borderRadius: '10px',
          border: '1px solid #1E3A4C'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <button type="button" className="btn-secondary" onClick={onClose} style={{ fontSize: '0.78rem' }}>
            <ArrowLeft size={14} /> Return to Video Grid
          </button>
          <span style={{ fontWeight: 800, fontSize: '1rem', color: '#F8FAFC' }}>
            {directionItem.direction} ROAD
          </span>
          <span style={{ fontSize: '0.78rem', color: '#94A3B8', fontFamily: 'var(--font-mono)' }}>
            {directionItem.filename}
          </span>
          <StatusBadge level={density} label={density} />
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', flexWrap: 'wrap' }}>
          <button type="button" className="btn-secondary" onClick={() => setZoom((z) => Math.min(3, Number((z + 0.25).toFixed(2))))} title="Zoom In">
            <ZoomIn size={14} /> Zoom In
          </button>
          <button type="button" className="btn-secondary" onClick={() => setZoom((z) => Math.max(0.5, Number((z - 0.25).toFixed(2))))} title="Zoom Out">
            <ZoomOut size={14} /> Zoom Out
          </button>
          <button type="button" className="btn-secondary" onClick={() => { setFitMode((m) => (m === 'contain' ? 'cover' : 'contain')); setZoom(1); }} title="Fit to Screen">
            Fit-to-Screen
          </button>
          <button type="button" className="btn-secondary" onClick={() => { setZoom(1); setFitMode('contain'); }} title="Reset Zoom">
            <RotateCcw size={14} /> Reset ({Math.round(zoom * 100)}%)
          </button>
          <button type="button" className="btn-primary" onClick={handleFullscreen} title="Toggle Browser Fullscreen">
            <Maximize2 size={14} /> Fullscreen
          </button>
          <button type="button" className="btn-secondary" onClick={onClose} aria-label="Close modal">
            <X size={16} />
          </button>
        </div>
      </div>

      {/* Synchronized Stats Strip */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(6, minmax(0, 1fr))',
          gap: '0.5rem',
          background: '#0F1E28',
          padding: '0.55rem 0.85rem',
          borderRadius: '10px',
          border: '1px solid #1E3A4C',
          color: '#E2E8F0',
          fontSize: '0.78rem'
        }}
      >
        <div>Total: <strong style={{ color: '#14B8A6' }}>{counts.total ?? 0}</strong></div>
        <div>Cars: <strong>{counts.cars ?? 0}</strong></div>
        <div>Bikes/Scooty: <strong>{counts.motorcycles ?? 0}</strong></div>
        <div>Buses: <strong>{counts.buses ?? 0}</strong></div>
        <div>Trucks: <strong>{counts.trucks ?? 0}</strong></div>
        <div>Rate: <strong>{directionItem.vehiclesPerMinute ?? 0} veh/min</strong></div>
      </div>

      {/* Zoomable Video Viewport */}
      <div
        style={{
          flex: 1,
          minHeight: 0,
          background: '#000',
          borderRadius: '10px',
          border: '1px solid #1E3A4C',
          overflow: 'auto',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center'
        }}
      >
        {videoUrl ? (
          <video
            ref={videoRef}
            src={videoUrl}
            autoPlay
            loop
            muted={muted}
            playsInline
            onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
            onLoadedMetadata={(e) => {
              if (e.currentTarget.duration) setDuration(e.currentTarget.duration);
            }}
            onPlay={() => setPlaying(true)}
            onPause={() => setPlaying(false)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: fitMode,
              transform: `scale(${zoom})`,
              transformOrigin: 'center center',
              transition: 'transform 0.15s ease'
            }}
          />
        ) : (
          <p style={{ color: '#94A3B8' }}>Video source unavailable.</p>
        )}
      </div>

      {/* Playback Controls Bar */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '0.75rem',
          background: '#0F1E28',
          padding: '0.6rem 1rem',
          borderRadius: '10px',
          border: '1px solid #1E3A4C',
          color: '#E2E8F0'
        }}
      >
        <button type="button" className="btn-primary" onClick={togglePlay} style={{ padding: '0.35rem 0.65rem' }}>
          {playing ? <Pause size={15} /> : <Play size={15} />}
          <span>{playing ? 'Pause' : 'Play'}</span>
        </button>

        <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', minWidth: '85px' }}>
          {currentTime.toFixed(1)}s / {Number(duration || 0).toFixed(1)}s
        </span>

        <input
          type="range"
          min={0}
          max={duration || 1}
          step={0.1}
          value={currentTime}
          onChange={handleSeek}
          style={{ flex: 1, accentColor: '#14B8A6' }}
          aria-label="Seek video timeline"
        />

        <button type="button" className="btn-secondary" onClick={toggleMute} style={{ padding: '0.35rem 0.5rem' }}>
          {muted ? <VolumeX size={15} /> : <Volume2 size={15} />}
        </button>
        <input
          type="range"
          min={0}
          max={1}
          step={0.05}
          value={muted ? 0 : volume}
          onChange={handleVolumeChange}
          style={{ width: '80px', accentColor: '#14B8A6' }}
          aria-label="Volume"
        />
      </div>
    </div>
  );
};

export default VideoZoomModal;
