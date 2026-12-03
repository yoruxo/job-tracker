export const STAGES = ["wishlist", "applied", "screening", "interview", "offer", "rejected"] as const;
export type Stage = (typeof STAGES)[number];
export interface Analysis { id: number; resume_id: number; match_score: number; created_at: string;
  result: { summary: string; matched_keywords: string[]; missing_keywords: string[]; suggestions: { section: string; change: string; keyword: string }[] } }
export interface Application { id: number; company: string; role: string; status: Stage; job_url: string; job_description: string; notes: string; interview_at: string | null; analyses: Analysis[] }
export interface Resume { id: number; filename: string }
export interface Stats { total: number; by_stage: Record<Stage, number>; response_rate: number; avg_match_score: number | null }

let token = localStorage.getItem("token") ?? "";
export const setToken = (t: string) => { token = t; t ? localStorage.setItem("token", t) : localStorage.removeItem("token"); };
export const hasToken = () => !!token;

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { ...(init.headers as Record<string, string>) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (typeof init.body === "string") headers["Content-Type"] = "application/json";
  const res = await fetch(`/api${path}`, { ...init, headers });
  if (res.status === 401 && token) { setToken(""); location.reload(); }
  if (!res.ok) { const e = await res.json().catch(() => ({})); throw new Error(typeof e.detail === "string" ? e.detail : "Something went wrong."); }
  return res.status === 204 ? (undefined as T) : res.json();
}
const json = (method: string, body: unknown) => ({ method, body: JSON.stringify(body) });

export const api = {
  login: (email: string, password: string) => req<{ access_token: string }>("/auth/login", { method: "POST", body: new URLSearchParams({ username: email, password }) }),
  register: (email: string, password: string, name: string) => req<{ access_token: string }>("/auth/register", json("POST", { email, password, name })),
  apps: () => req<Application[]>("/applications"),
  addApp: (a: Partial<Application>) => req<Application>("/applications", json("POST", a)),
  patchApp: (id: number, a: Partial<Application>) => req<Application>(`/applications/${id}`, json("PATCH", a)),
  delApp: (id: number) => req<void>(`/applications/${id}`, { method: "DELETE" }),
  resumes: () => req<Resume[]>("/resumes"),
  upload: (f: File) => { const fd = new FormData(); fd.append("file", f); return req<Resume>("/resumes", { method: "POST", body: fd }); },
  analyze: (id: number, resumeId: number) => req<Analysis>(`/applications/${id}/analyze?resume_id=${resumeId}`, { method: "POST" }),
  stats: () => req<Stats>("/stats"),
};
