import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

const repoRoot = process.cwd();

function readRepoFile(relPath) {
  return readFileSync(path.resolve(repoRoot, relPath), 'utf-8');
}

describe('Low-Latency Tailscale Streaming UI & Config Contracts', () => {
  it('PhoneStreams.jsx defaults to Moto G32 Tailscale IP Webcam and removes alternative live sources', () => {
    const src = readRepoFile('frontend/src/pages/PhoneStreams.jsx');
    expect(src).toContain('http://100.104.29.10:8080/video');
    expect(src).toContain('100.104.29.10');
    expect(src).not.toMatch(/DroidCam|Larix|MediaMTX|youtube_live|rtmp_mediamtx|192\.168\.1\.105/i);
    expect(src).not.toContain('value="rtsp"');
    expect(src).not.toContain('value="rtsps"');
  });

  it('CameraManagement.jsx defaults to Tailscale IP Webcam and removes RTSP/Larix/YouTube UI', () => {
    const src = readRepoFile('frontend/src/pages/CameraManagement.jsx');
    expect(src).toContain('http://100.104.29.10:8080/video');
    expect(src).not.toMatch(/Larix|YouTube|rtsp_stream|192\.168\.1\.105/i);
    expect(src).toContain('recorded_video');
  });

  it('LiveCameras.jsx and LiveControlRoom.jsx keep MjpegStreamPlayer active across non-stopped states and display telemetry', () => {
    const liveSrc = readRepoFile('frontend/src/pages/LiveCameras.jsx');
    const ctrlSrc = readRepoFile('frontend/src/pages/LiveControlRoom.jsx');
    expect(liveSrc).not.toMatch(/YouTube|RTSP/i);
    expect(liveSrc).toContain('frameAgeMs');
    expect(liveSrc).toContain('displayedFps');
    expect(liveSrc).toContain('processingFps');
    expect(liveSrc).toContain('CONNECTED (STALE)');
    expect(liveSrc).toContain('CAMERA OFFLINE');
    expect(ctrlSrc).toContain('frameAgeMs');
    expect(ctrlSrc).toContain('displayedFps');
  });

  it('MjpegStreamPlayer.jsx distinguishes loading, stale frames, offline, and error states with memoization', () => {
    const playerSrc = readRepoFile('frontend/src/components/MjpegStreamPlayer.jsx');
    expect(playerSrc).toContain('memo(');
    expect(playerSrc).toContain('STALE FRAMES');
    expect(playerSrc).toContain('Camera offline');
    expect(playerSrc).toContain('Live feed interrupted');
    expect(playerSrc).toContain('Connecting to Moto G32 Tailscale feed');
  });
});
