import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react';
import { startMultiAnalysis, getMultiBatchById, getLatestMultiBatch } from '../services/api';

const DEFAULT_DIRECTIONS = ['EAST', 'WEST', 'NORTH', 'SOUTH'];

const createInitialSlots = () =>
  DEFAULT_DIRECTIONS.map((dir) => ({
    direction: dir,
    file: null,
    samplePath: '',
    previewUrl: '',
    durationSec: null
  }));

const VideoAnalysisContext = createContext(null);

export const VideoAnalysisProvider = ({ children }) => {
  const [videoCount, setVideoCount] = useState(4);
  const [slots, setSlots] = useState(createInitialSlots);
  const [controllerType, setControllerType] = useState('adaptive');
  const [useGui, setUseGui] = useState(false);

  const [activeBatch, setActiveBatch] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const pollRef = useRef(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const startPollingBatch = useCallback((batchId) => {
    stopPolling();
    pollRef.current = setInterval(async () => {
      try {
        const poll = await getMultiBatchById(batchId);
        if (poll?.success && poll.data) {
          setActiveBatch(poll.data);
          if (poll.data.status === 'completed' || poll.data.status === 'failed') {
            stopPolling();
            setLoading(false);
          }
        }
      } catch (e) {
        // keep polling briefly
      }
    }, 1200);
  }, [stopPolling]);

  // Restore latest batch from backend on initial app load if available
  useEffect(() => {
    let mounted = true;
    getLatestMultiBatch()
      .then((res) => {
        if (!mounted || !res?.success || !res.data) return;
        setActiveBatch(res.data);
        if (res.data.status === 'processing' && res.data.batchId) {
          setLoading(true);
          startPollingBatch(res.data.batchId);
        }
      })
      .catch(() => {});

    return () => {
      mounted = false;
      stopPolling();
    };
  }, [startPollingBatch, stopPolling]);

  const updateSlot = useCallback((idx, patch) => {
    setSlots((prev) => prev.map((s, i) => (i === idx ? { ...s, ...patch } : s)));
  }, []);

  const submitBatch = useCallback(async (actionType) => {
    setError(null);
    const activeSlots = slots.slice(0, videoCount);
    for (let i = 0; i < activeSlots.length; i++) {
      const s = activeSlots[i];
      if (!s.file && !s.samplePath) {
        setError(`Please upload a traffic video (or select a sample) for Video ${i + 1} (${s.direction}).`);
        return;
      }
    }

    try {
      setLoading(true);
      stopPolling();

      const formData = new FormData();
      formData.append('action', actionType);
      formData.append('controllerType', controllerType);
      formData.append('useGui', String(useGui));

      const itemsMeta = [];
      let fileIdx = 0;
      activeSlots.forEach((s) => {
        if (s.file) {
          formData.append('videos', s.file);
          itemsMeta.push({ direction: s.direction, fileIndex: fileIdx });
          fileIdx += 1;
        } else {
          itemsMeta.push({ direction: s.direction, videoPath: s.samplePath });
        }
      });
      formData.append('items', JSON.stringify(itemsMeta));

      const res = await startMultiAnalysis(formData);
      if (!res?.success || !res?.data) {
        setError(res?.message || 'Failed to start multi-direction video processing');
        setLoading(false);
        return;
      }

      const created = res.data;
      setActiveBatch(created);
      startPollingBatch(created.batchId);
    } catch (err) {
      setError(err.response?.data?.message || err.message || 'Error starting video processing');
      setLoading(false);
    }
  }, [slots, videoCount, controllerType, useGui, stopPolling, startPollingBatch]);

  const resetBatch = useCallback(() => {
    stopPolling();
    setActiveBatch(null);
    setError(null);
    setLoading(false);
  }, [stopPolling]);

  return (
    <VideoAnalysisContext.Provider
      value={{
        videoCount,
        setVideoCount,
        slots,
        updateSlot,
        controllerType,
        setControllerType,
        useGui,
        setUseGui,
        activeBatch,
        loading,
        error,
        submitBatch,
        resetBatch
      }}
    >
      {children}
    </VideoAnalysisContext.Provider>
  );
};

export const useVideoAnalysis = () => {
  const ctx = useContext(VideoAnalysisContext);
  if (!ctx) {
    throw new Error('useVideoAnalysis must be used inside VideoAnalysisProvider');
  }
  return ctx;
};
