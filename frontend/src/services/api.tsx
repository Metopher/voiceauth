// Defaults to /api on the same site (nginx in Docker, or the Vite proxy in development).
const API_URL = (import.meta.env.VITE_API_URL as string | undefined) || "/api";

// Carries the HTTP status, so callers can react to it (401 = token missing or expired).
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function errorMessage(err: unknown, fallback = "Something went wrong."): string {
  return err instanceof Error ? err.message : fallback;
}

async function handle<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(data.error || `Request failed (${res.status})`, res.status);
  }
  return data as T;
}

export async function register(username: string, email: string, password: string) {
  const res = await fetch(`${API_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, email, password }),
  });
  return handle<{ user_id: string; enroll_token: string }>(res);
}

export async function enrollVoice(enrollToken: string, samples: Blob[]) {
  const form = new FormData();
  samples.forEach((blob, i) => form.append("samples", blob, `sample${i + 1}.webm`));

  const res = await fetch(`${API_URL}/auth/enroll-voice`, {
    method: "POST",
    headers: { Authorization: `Bearer ${enrollToken}` },
    body: form,
  });
  return handle<{ message: string }>(res);
}

// Enrolled users get a pending token for the voice check; users who never
// finished sign-up get an enroll token to record their voice now.
export async function login(email: string, password: string) {
  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return handle<{ pending_token: string } | { enroll_token: string }>(res);
}

export async function verifyVoice(pendingToken: string, sample: Blob) {
  const form = new FormData();
  form.append("sample", sample, "sample.webm");

  const res = await fetch(`${API_URL}/auth/verify-voice`, {
    method: "POST",
    headers: { Authorization: `Bearer ${pendingToken}` },
    body: form,
  });
  return handle<{ session_token: string; score?: number }>(res);
}

export type User = { id: string; username: string; email: string };

export async function getMe(sessionToken: string) {
  const res = await fetch(`${API_URL}/auth/me`, {
    headers: { Authorization: `Bearer ${sessionToken}` },
  });
  return handle<User>(res);
}
