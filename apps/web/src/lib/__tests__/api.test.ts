import { beforeEach, describe, expect, it } from 'vitest';

import api from '../api';

type CapturedAuth = { value: unknown };

function installCaptureAdapter(): CapturedAuth {
  const captured: CapturedAuth = { value: undefined };
  const adapter = async (config: unknown) => {
    const cfg = config as {
      headers?: {
        get?: (name: string) => unknown;
        Authorization?: string;
      };
    };
    const getter = cfg.headers?.get;
    captured.value =
      typeof getter === 'function'
        ? getter.call(cfg.headers, 'Authorization')
        : cfg.headers?.Authorization;
    return { data: {}, status: 200, statusText: 'OK', headers: {}, config: cfg };
  };
  api.defaults.adapter = adapter as unknown as typeof api.defaults.adapter;
  return captured;
}

describe('api client', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('attaches Bearer token from localStorage to requests', async () => {
    localStorage.setItem('token', 'test-jwt-123');
    const captured = installCaptureAdapter();

    await api.get('/auth/me');

    expect(captured.value).toBe('Bearer test-jwt-123');
  });

  it('does not attach Authorization header when no token is set', async () => {
    const captured = installCaptureAdapter();

    await api.get('/health');

    expect(captured.value).toBeUndefined();
  });
});