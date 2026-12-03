import type {
  AdvisorResponse,
  ApiErrorBody,
  AskRequest,
  AskResponse,
  FeedbackRequest,
  HealthResponse,
} from './types';

// Set in app/.env  ->  EXPO_PUBLIC_API_URL=http://192.168.1.20:7860
// (use your laptop's LAN IP on a phone; "localhost" only works in the web browser on the same machine;
//  the Android emulator reaches the host at http://10.0.2.2:7860)
export const API_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:7860').replace(/\/$/, '');
const BASE = `${API_URL}/api/v1`;
const TIMEOUT_MS = 20000;

export class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
  /** True when the server could not be reached at all (offline, wrong IP, CORS, timeout). */
  get isNetwork(): boolean {
    return this.status === 0;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(`${BASE}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
      signal: controller.signal,
    });
    if (!res.ok) {
      let code = 'http_error';
      let message = `Request failed (${res.status})`;
      try {
        const body = (await res.json()) as Partial<ApiErrorBody>;
        if (body.error) {
          code = body.error.code;
          message = body.error.message;
        }
      } catch {
        /* non-JSON error body */
      }
      throw new ApiError(res.status, code, message);
    }
    return (await res.json()) as T;
  } catch (e) {
    if (e instanceof ApiError) throw e;
    const aborted = e instanceof Error && e.name === 'AbortError';
    throw new ApiError(
      0,
      aborted ? 'timeout' : 'network',
      aborted ? 'The server took too long to respond.' : 'Cannot reach the server.',
    );
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  health: () => request<HealthResponse>('/health'),
  ask: (body: AskRequest) =>
    request<AskResponse>('/ask', { method: 'POST', body: JSON.stringify(body) }),
  advisor: (studentId: string) =>
    request<AdvisorResponse>(`/advisor/${encodeURIComponent(studentId.trim())}`),
  feedback: (body: FeedbackRequest) =>
    request<{ ok: boolean }>('/feedback', { method: 'POST', body: JSON.stringify(body) }),
};
