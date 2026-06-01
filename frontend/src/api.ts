import type { AccountAnalysis, GachaRecord, GameAccount, User } from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api";
const TOKEN_KEY = "wuwa_gacha_token";

type AuthResponse = {
  token: string;
  user: User;
};

export function getToken(): string {
  return localStorage.getItem(TOKEN_KEY) ?? "";
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Token ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail ?? JSON.stringify(error) ?? "请求失败");
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  login(username: string, password: string) {
    return request<AuthResponse>("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },
  register(username: string, email: string, password: string) {
    return request<AuthResponse>("/auth/register/", {
      method: "POST",
      body: JSON.stringify({ username, email, password }),
    });
  },
  me() {
    return request<User>("/auth/me/");
  },
  listAccounts() {
    return request<GameAccount[]>("/game-accounts/");
  },
  createAccount(payload: Pick<GameAccount, "nickname" | "uid" | "server" | "note">) {
    return request<GameAccount>("/game-accounts/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  deleteAccount(id: number) {
    return request<void>(`/game-accounts/${id}/`, { method: "DELETE" });
  },
  listRecords(accountId: number) {
    return request<GachaRecord[]>(`/gacha-records/?account=${accountId}`);
  },
  createRecord(payload: Omit<GachaRecord, "id" | "created_at">) {
    return request<GachaRecord>("/gacha-records/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  syncWuwaRecords(accountId: number, recordUrl: string) {
    return request<{ created: number; skipped: number }>(`/game-accounts/${accountId}/sync-wuwa-records/`, {
      method: "POST",
      body: JSON.stringify({ record_url: recordUrl }),
    });
  },
  getAnalysis(accountId: number) {
    return request<AccountAnalysis>(`/game-accounts/${accountId}/analysis/`);
  },
};
