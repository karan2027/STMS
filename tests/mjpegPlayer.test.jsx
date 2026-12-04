// @vitest-environment jsdom
import React, { act } from '../frontend/node_modules/react/index.js';
import { createRoot } from '../frontend/node_modules/react-dom/client.js';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import MjpegStreamPlayer from '../frontend/src/components/MjpegStreamPlayer.jsx';

describe('MjpegStreamPlayer lifecycle & stream continuity (jsdom)', () => {
  let container;
  let root;

  beforeEach(() => {
    globalThis.IS_REACT_ACT_ENVIRONMENT = true;
    container = document.createElement('div');
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => {
      root.unmount();
    });
    container.remove();
  });

  it('preserves img src across CONNECTING -> LIVE transition and clears src only on unmount', async () => {
    await act(async () => {
      root.render(
        React.createElement(MjpegStreamPlayer, {
          src: '/api/streams/CAM_TEST/annotated.mjpeg',
          status: 'CONNECTING'
        })
      );
    });

    const img = container.querySelector('img');
    expect(img).not.toBeNull();
    const initialSrc = img.getAttribute('src');
    expect(initialSrc).toContain('/api/streams/CAM_TEST/annotated.mjpeg?_t=');

    // Simulate first frame arriving
    await act(async () => {
      img.dispatchEvent(new Event('load'));
    });

    // Transition CONNECTING -> LIVE must NOT wipe img src
    await act(async () => {
      root.render(
        React.createElement(MjpegStreamPlayer, {
          src: '/api/streams/CAM_TEST/annotated.mjpeg',
          status: 'LIVE'
        })
      );
    });

    const imgAfterLive = container.querySelector('img');
    expect(imgAfterLive.getAttribute('src')).toBe(initialSrc);

    // Transition OFFLINE -> LIVE must establish a fresh cache-busted src and KEEP it
    await act(async () => {
      root.render(
        React.createElement(MjpegStreamPlayer, {
          src: '/api/streams/CAM_TEST/annotated.mjpeg',
          status: 'OFFLINE'
        })
      );
    });
    await new Promise((r) => setTimeout(r, 5));
    await act(async () => {
      root.render(
        React.createElement(MjpegStreamPlayer, {
          src: '/api/streams/CAM_TEST/annotated.mjpeg',
          status: 'LIVE'
        })
      );
    });

    const recoveredSrc = container.querySelector('img').getAttribute('src');
    expect(recoveredSrc).toContain('/api/streams/CAM_TEST/annotated.mjpeg?_t=');
    expect(recoveredSrc).not.toBe('');

    // Unmount must clear img src to release HTTP/1.1 keep-alive connection
    await act(async () => {
      root.unmount();
    });
    expect(imgAfterLive.getAttribute('src')).toBeNull();
  });

  it('retains valid img src under React.StrictMode double-mount', async () => {
    await act(async () => {
      root.render(
        React.createElement(
          React.StrictMode,
          null,
          React.createElement(MjpegStreamPlayer, {
            src: '/api/streams/CAM_STRICT/annotated.mjpeg',
            status: 'LIVE'
          })
        )
      );
    });

    const img = container.querySelector('img');
    expect(img).not.toBeNull();
    expect(img.getAttribute('src')).toContain('/api/streams/CAM_STRICT/annotated.mjpeg?_t=');
  });

  it('surfaces Reconnect button on error and bumps cache-buster epoch on click', async () => {
    await act(async () => {
      root.render(
        React.createElement(MjpegStreamPlayer, {
          src: '/api/streams/CAM_ERR/annotated.mjpeg',
          status: 'LIVE'
        })
      );
    });

    const img = container.querySelector('img');
    const firstSrc = img.getAttribute('src');

    await act(async () => {
      img.dispatchEvent(new Event('error'));
    });

    expect(container.textContent).toContain('Live feed interrupted');
    const btn = container.querySelector('button');
    expect(btn).not.toBeNull();

    await new Promise((r) => setTimeout(r, 5));
    await act(async () => {
      btn.click();
    });

    const retriedSrc = container.querySelector('img').getAttribute('src');
    expect(retriedSrc).toContain('/api/streams/CAM_ERR/annotated.mjpeg?_t=');
    expect(retriedSrc).not.toBe(firstSrc);
  });
});
