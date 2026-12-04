import React, { memo, useEffect, useMemo, useRef, useState } from 'react';
import { RefreshCw, AlertTriangle, Loader2, WifiOff, Clock } from 'lucide-react';
import { withTicket } from '../services/api';

function appendCacheBuster(rawUrl, epoch) {
  if (!rawUrl) return '';
  const sep = rawUrl.includes('?') ? '&' : '?';
  return `${rawUrl}${sep}_t=${epoch}`;
}

/**
 * Low-latency MJPEG stream player for multipart/x-mixed-replace <img> feeds.
 * - Memoized to avoid unnecessary React re-renders on 1s telemetry ticks.
 * - Explicitly aborts the underlying HTTP stream on unmount/source change.
 * - Distinguishes fresh LIVE frames, STALLED (stale frames), CONNECTING/RECONNECTING, and OFFLINE.
 */
const MjpegStreamPlayer = memo(({
  src,
  ticket = null,
  status = 'LIVE',
  lastError = null,
  lastFrameAt = null,
  frameAgeMs = null,
  staleThresholdMs = 5000,
  alt = 'Live AI annotated stream',
  style = {},
  className = '',
  compact = false
}) => {
  const imgRef = useRef(null);
  const prevStatusRef = useRef(status);
  const hasErrorRef = useRef(false);
  const [epoch, setEpoch] = useState(() => Date.now());
  const [isLoaded, setIsLoaded] = useState(false);
  const [hasError, setHasError] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());

  useEffect(() => {
    hasErrorRef.current = hasError;
  }, [hasError]);

  // Tick once per second only while active to detect stale frames client-side
  useEffect(() => {
    if (status === 'STOPPED') return undefined;
    const timer = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [status]);

  // Re-establish MJPEG connection when recovering from STOPPED/OFFLINE/ERROR or from a prior img error
  useEffect(() => {
    const prev = prevStatusRef.current;
    prevStatusRef.current = status;
    const wasDown = prev === 'STOPPED' || prev === 'OFFLINE' || prev === 'ERROR';
    if ((status === 'LIVE' && (wasDown || hasErrorRef.current)) || (status === 'CONNECTING' && wasDown)) {
      setHasError(false);
      setIsLoaded(false);
      setEpoch(Date.now());
    }
  }, [status]);

  const effectiveUrl = useMemo(() => {
    if (!src) return '';
    return appendCacheBuster(withTicket(src, ticket), epoch);
  }, [src, ticket, epoch]);

  useEffect(() => {
    setHasError(false);
    setIsLoaded(false);
  }, [effectiveUrl]);

  // Symmetric setup + cleanup so React 18 StrictMode remounts and URL transitions
  // always restore img src, while unmounts immediately abort the open HTTP socket.
  useEffect(() => {
    const el = imgRef.current;
    if (!el || !effectiveUrl) return undefined;
    if (el.getAttribute('src') !== effectiveUrl) {
      el.setAttribute('src', effectiveUrl);
    }
    return () => {
      try {
        el.src = '';
        el.removeAttribute('src');
      } catch (e) {}
    };
  }, [effectiveUrl]);

  const computedAgeMs = useMemo(() => {
    if (typeof frameAgeMs === 'number' && Number.isFinite(frameAgeMs)) {
      return frameAgeMs;
    }
    if (lastFrameAt) {
      const parsed = Date.parse(lastFrameAt);
      if (Number.isFinite(parsed)) {
        return Math.max(0, nowMs - parsed);
      }
    }
    return null;
  }, [frameAgeMs, lastFrameAt, nowMs]);

  const isStale = status === 'STALLED' || (status === 'LIVE' && computedAgeMs !== null && computedAgeMs >= staleThresholdMs);
  const isOffline = status === 'OFFLINE';
  const isReconnecting = status === 'CONNECTING' || status === 'RETRYING';

  const handleRetry = (e) => {
    if (e) e.stopPropagation();
    setHasError(false);
    setIsLoaded(false);
    setEpoch(Date.now());
  };

  if (!effectiveUrl) {
    return null;
  }

  return (
    <div
      className={className}
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: '#0b1514',
        ...style
      }}
    >
      <img
        ref={imgRef}
        src={effectiveUrl}
        alt={alt}
        decoding="async"
        onLoad={() => {
          setIsLoaded(true);
          setHasError(false);
        }}
        onError={() => {
          setIsLoaded(false);
          setHasError(true);
        }}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'contain',
          display: hasError || isOffline ? 'none' : 'block',
          opacity: isStale ? 0.72 : 1
        }}
      />

      {!isLoaded && !hasError && !isOffline && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '0.45rem',
            background: 'rgba(11, 21, 20, 0.78)',
            color: '#cbd5e1',
            padding: '0.75rem',
            textAlign: 'center',
            pointerEvents: 'none'
          }}
        >
          <Loader2 size={compact ? 20 : 28} className="animate-spin" />
          <div style={{ fontSize: compact ? '0.72rem' : '0.82rem', fontWeight: 600 }}>
            {isReconnecting ? 'Connecting to Moto G32 Tailscale feed...' : 'Loading live video frames...'}
          </div>
          {!compact && lastError && (
            <div style={{ fontSize: '0.72rem', color: '#fbbf24', maxWidth: '340px' }}>
              {lastError}
            </div>
          )}
        </div>
      )}

      {isLoaded && !hasError && isStale && !isOffline && (
        <div
          style={{
            position: 'absolute',
            top: '8px',
            left: '8px',
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.35rem',
            background: 'rgba(180, 83, 9, 0.92)',
            color: '#fef3c7',
            padding: compact ? '2px 6px' : '4px 8px',
            borderRadius: '4px',
            fontSize: compact ? '0.65rem' : '0.72rem',
            fontWeight: 700,
            pointerEvents: 'none'
          }}
        >
          <Clock size={compact ? 11 : 13} />
          STALE FRAMES {computedAgeMs !== null ? `(${(computedAgeMs / 1000).toFixed(1)}s old)` : ''}
        </div>
      )}

      {(hasError || isOffline) && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '0.5rem',
            background: 'rgba(15, 23, 42, 0.88)',
            color: '#f8fafc',
            padding: compact ? '0.6rem' : '1.25rem',
            textAlign: 'center'
          }}
        >
          {isOffline ? (
            <WifiOff size={compact ? 20 : 28} color="#ef4444" />
          ) : (
            <AlertTriangle size={compact ? 20 : 28} color="#f59e0b" />
          )}
          <div style={{ fontSize: compact ? '0.74rem' : '0.86rem', fontWeight: 700 }}>
            {isOffline ? 'Camera offline — auto-reconnecting' : 'Live feed interrupted'}
          </div>
          {!compact && (
            <div style={{ fontSize: '0.74rem', color: '#cbd5e1', maxWidth: '360px' }}>
              {lastError || `Stream status: ${status}. Waiting for Moto G32 IP Webcam (100.104.29.10:8080) or click Reconnect.`}
            </div>
          )}
          <button
            type="button"
            className="btn-secondary"
            onClick={handleRetry}
            style={{
              padding: compact ? '0.25rem 0.55rem' : '0.4rem 0.85rem',
              fontSize: compact ? '0.7rem' : '0.78rem',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.35rem'
            }}
          >
            <RefreshCw size={compact ? 11 : 13} /> Reconnect
          </button>
        </div>
      )}
    </div>
  );
});

MjpegStreamPlayer.displayName = 'MjpegStreamPlayer';

export default MjpegStreamPlayer;
