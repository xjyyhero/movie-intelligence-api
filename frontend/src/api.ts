export type SearchMode = "title" | "cast" | "crew";

export type AuthSession = {
  accessToken: string;
  refreshToken: string;
  username: string;
  role: string;
  userId: string;
};

export type MovieSearchResult = {
  id: number;
  title: string | null;
};

export type Movie = {
  id: number;
  title: string | null;
  budget: number | null;
  genres: string | null;
  homepage: string | null;
  original_language: string | null;
  original_title: string | null;
  overview: string | null;
  popularity: number | null;
  production_companies: string | null;
  production_countries: string | null;
  release_date: string | null;
  revenue: number | null;
  runtime: number | null;
  spoken_languages: string | null;
  status: string | null;
  tagline: string | null;
  vote_average: number | null;
  vote_count: number | null;
  keywords: string | null;
};

export type Playlist = {
  id: number;
  name: string;
  created_at: string;
};

export type PlaylistDetail = {
  playlist_id: number;
  name: string;
  movies: MovieSearchResult[];
};

export type UserAccount = {
  id: number;
  username: string;
  role: string;
  is_active: boolean;
  created_at: string;
};

const API_BASE = "/api";

function decodeJwtPayload(token: string): Record<string, unknown> {
  const [, payload] = token.split(".");
  if (!payload) return {};
  const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
  const padded = normalized.padEnd(normalized.length + ((4 - (normalized.length % 4)) % 4), "=");
  try {
    return JSON.parse(window.atob(padded));
  } catch {
    return {};
  }
}

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    return data.message || data.error || JSON.stringify(data);
  } catch {
    return `${res.status} ${res.statusText}`;
  }
}

async function request<T>(path: string, token?: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) throw new Error(await parseError(res));
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export async function login(username: string, password: string): Promise<AuthSession> {
  const data = await request<{ access_token: string; refresh_token: string }>("/auth/login", undefined, {
    method: "POST",
    body: JSON.stringify({ username, password })
  });
  const claims = decodeJwtPayload(data.access_token);
  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
    username,
    role: String(claims.role || "user"),
    userId: String(claims.sub || "")
  };
}

export function restoreSession(): AuthSession | null {
  const raw = localStorage.getItem("movie-intelligence-session");
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthSession;
  } catch {
    localStorage.removeItem("movie-intelligence-session");
    return null;
  }
}

export function saveSession(session: AuthSession): void {
  localStorage.setItem("movie-intelligence-session", JSON.stringify(session));
}

export function clearSession(): void {
  localStorage.removeItem("movie-intelligence-session");
}

export async function searchMovies(token: string, mode: SearchMode, query: string): Promise<MovieSearchResult[]> {
  const params = new URLSearchParams({ [mode]: query, limit: "20" });
  const data = await request<{ results: MovieSearchResult[] }>(`/movies/search?${params}`, token);
  return data.results;
}

export async function getMovie(token: string, movieId: number): Promise<Movie> {
  return request<Movie>(`/movies/${movieId}`, token);
}

export async function listPlaylists(token: string): Promise<Playlist[]> {
  const data = await request<{ playlists: Playlist[] }>("/playlists", token);
  return data.playlists;
}

export async function createPlaylist(token: string, name: string): Promise<Playlist> {
  return request<Playlist>("/playlists", token, {
    method: "POST",
    body: JSON.stringify({ name })
  });
}

export async function deletePlaylist(token: string, playlistId: number): Promise<void> {
  await request<void>(`/playlists/${playlistId}`, token, { method: "DELETE" });
}

export async function getPlaylistMovies(token: string, playlistId: number): Promise<PlaylistDetail> {
  return request<PlaylistDetail>(`/playlists/${playlistId}/movies`, token);
}

export async function addMovieToPlaylist(token: string, playlistId: number, movieId: number): Promise<PlaylistDetail> {
  return request<PlaylistDetail>(`/playlists/${playlistId}/movies`, token, {
    method: "POST",
    body: JSON.stringify({ movie_id: movieId })
  });
}

export async function removeMovieFromPlaylist(token: string, playlistId: number, movieId: number): Promise<PlaylistDetail> {
  return request<PlaylistDetail>(`/playlists/${playlistId}/movies/${movieId}`, token, { method: "DELETE" });
}

export async function getUsagePngUrl(token: string): Promise<string> {
  const res = await fetch(`${API_BASE}/state/usage/png`, {
    headers: { Authorization: `Bearer ${token}` }
  });
  if (!res.ok) throw new Error(await parseError(res));
  return URL.createObjectURL(await res.blob());
}

export async function downloadUsageCsv(token: string): Promise<void> {
  const res = await fetch(`${API_BASE}/state/usage/csv`, {
    headers: { Authorization: `Bearer ${token}` }
  });
  if (!res.ok) throw new Error(await parseError(res));
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "movie-api-usage.csv";
  anchor.click();
  URL.revokeObjectURL(url);
}

export async function listUsers(token: string): Promise<UserAccount[]> {
  const data = await request<{ users: UserAccount[] }>("/auth/users?page=1&page_size=50", token);
  return data.users;
}

export async function createUser(token: string, username: string, password: string): Promise<UserAccount> {
  return request<UserAccount>("/auth/users", token, {
    method: "POST",
    body: JSON.stringify({ username, password })
  });
}

export async function setUserActive(token: string, userId: number, isActive: boolean): Promise<UserAccount> {
  return request<UserAccount>(`/auth/users/${userId}`, token, {
    method: "PATCH",
    body: JSON.stringify({ is_active: isActive })
  });
}

export async function importMovies(token: string, moviesFile: File, creditsFile: File): Promise<Record<string, unknown>> {
  const form = new FormData();
  form.append("movies_file", moviesFile);
  form.append("credits_file", creditsFile);
  return request<Record<string, unknown>>("/movies/import", token, {
    method: "POST",
    body: form
  });
}
