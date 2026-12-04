import { useCallback, useEffect, useRef, useState } from 'react';
import {
  API_BASE,
  buildLiveWebSocketUrl,
  fetchStreamTicket,
  getLiveOverview,
  withTicket
} from '../services/api';

/**
 * Shared real-time telemetry subscription hook for LiveCameras & LiveControlRoom.
 * Handles WebSocket primary transport, SSE fallback, clean unmount teardown,
 * and automatic backoff reconnection if the socket drops mid-session.
 */
export function useLiveRealtime({ fallbackLabels = { ws: 'WS LIVE', sse: 'SSE LIVE' } } = {}) {
  const [overview, setOverview] = useState(null);
  const [streamTicket, setStreamTicket] = useState(null);
  const [transport, setTransport] = useState('CONNECTING');
  const [connected, setConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');

  const isMountedRef = useRef(true);
  const ticketRef = useRef(null);

  const loadSnapshot = useCallback(async () => {
    try {
      const ovRes = await getLiveOverview();
      if (!isMountedRef.current) return null;
      if (ovRes?.success && ovRes.data) {
        setOverview(ovRes.data);
        setErrorMsg('');
      }
      return ovRes?.data || null;
    } catch (err) {
      if (!isMountedRef.current) return null;
      if (err?.response?.status === 401) {
        setErrorMsg('Authentication required: enter your Stream API Token in Phone Streams.');
      } else {
        setErrorMsg(err?.response?.data?.message || err?.message || 'Unable to reach live backend.');
      }
      return null;
    } finally {
      if (isMountedRef.current) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    isMountedRef.current = true;
    let ws = null;
    let es = null;
    let reconnectTimer = null;
    let reconnectDelayMs = 1500;

    const cleanupTransports = () => {
      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
      if (ws) {
        try { ws.onopen = null; ws.onmessage = null; ws.onerror = null; ws.onclose = null; ws.close(); } catch (e) {}
        ws = null;
      }
      if (es) {
        try { es.onopen = null; es.onmessage = null; es.onerror = null; es.close(); } catch (e) {}
        es = null;
      }
    };

    const scheduleReconnect = () => {
      if (!isMountedRef.current || reconnectTimer) return;
      const delay = reconnectDelayMs;
      reconnectDelayMs = Math.min(8000, Math.round(reconnectDelayMs * 1.5));
      reconnectTimer = setTimeout(() => {
        reconnectTimer = null;
        if (isMountedRef.current) {
          connect(ticketRef.current);
        }
      }, delay);
    };

    const startSseFallback = (ticket) => {
      if (!isMountedRef.current) return;
      cleanupTransports();
      es = new EventSource(withTicket(`${API_BASE}/live/events`, ticket));
      es.onopen = () => {
        if (isMountedRef.current) {
          setConnected(true);
          setTransport(fallbackLabels.sse);
        }
      };
      es.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (isMountedRef.current && msg?.data) {
            setOverview(msg.data);
            setLoading(false);
          }
        } catch (e) {}
      };
      es.onerror = () => {
        if (isMountedRef.current) {
          setConnected(false);
          setTransport('RECONNECTING');
        }
      };
    };

    const connect = (ticket) => {
      if (!isMountedRef.current) return;
      cleanupTransports();
      try {
        ws = new WebSocket(buildLiveWebSocketUrl(ticket));
        let opened = false;
        ws.onopen = () => {
          opened = true;
          reconnectDelayMs = 1500;
          if (isMountedRef.current) {
            setConnected(true);
            setTransport(fallbackLabels.ws);
          }
        };
        ws.onmessage = (evt) => {
          try {
            const msg = JSON.parse(evt.data);
            if (isMountedRef.current && msg?.data) {
              setOverview(msg.data);
              setLoading(false);
            }
          } catch (e) {}
        };
        ws.onerror = () => {
          if (!opened && isMountedRef.current) {
            startSseFallback(ticket);
          }
        };
        ws.onclose = () => {
          if (isMountedRef.current && opened) {
            setConnected(false);
            setTransport('RECONNECTING');
            scheduleReconnect();
          }
        };
      } catch (e) {
        startSseFallback(ticket);
      }
    };

    const init = async () => {
      let ticket = null;
      try {
        ticket = await fetchStreamTicket();
      } catch (e) {}
      if (!isMountedRef.current) return;
      ticketRef.current = ticket;
      setStreamTicket(ticket);

      await loadSnapshot();
      if (!isMountedRef.current) return;
      connect(ticket);
    };

    init();

    return () => {
      isMountedRef.current = false;
      cleanupTransports();
    };
  }, [loadSnapshot, fallbackLabels.ws, fallbackLabels.sse]);

  return {
    overview,
    setOverview,
    streamTicket,
    transport,
    connected,
    loading,
    errorMsg,
    setErrorMsg,
    loadSnapshot
  };
}
