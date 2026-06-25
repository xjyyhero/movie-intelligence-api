import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  addMovieToPlaylist,
  AuthSession,
  clearSession,
  createPlaylist,
  createUser,
  deletePlaylist,
  downloadUsageCsv,
  getMovie,
  getPlaylistMovies,
  getUsagePngUrl,
  importMovies,
  listPlaylists,
  listUsers,
  login,
  Movie,
  MovieSearchResult,
  Playlist,
  PlaylistDetail,
  removeMovieFromPlaylist,
  restoreSession,
  saveSession,
  SearchMode,
  searchMovies,
  setUserActive,
  UserAccount
} from "./api";

type View = "search" | "playlists" | "usage" | "admin";

const navItems: { id: View; label: string }[] = [
  { id: "search", label: "Library" },
  { id: "playlists", label: "Playlists" },
  { id: "usage", label: "Usage" },
  { id: "admin", label: "Admin" }
];

const formatMoney = (value: number | null) => {
  if (!value) return "N/A";
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(value);
};

const formatNumber = (value: number | null) => {
  if (value === null || value === undefined) return "N/A";
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 }).format(value);
};

function App() {
  const [session, setSession] = useState<AuthSession | null>(() => restoreSession());
  const [view, setView] = useState<View>("search");

  const onLogin = (next: AuthSession) => {
    saveSession(next);
    setSession(next);
  };

  const logout = () => {
    clearSession();
    setSession(null);
    setView("search");
  };

  if (!session) return <LoginScreen onLogin={onLogin} />;

  return (
    <div className="appShell">
      <aside className="sidebar">
        <div className="brandBlock">
          <div className="brandMark">CQ</div>
          <div>
            <h1>CineQuest</h1>
            <p>Local media management</p>
          </div>
        </div>
        <nav>
          {navItems.map((item) => (
            <button
              className={view === item.id ? "navItem active" : "navItem"}
              key={item.id}
              onClick={() => setView(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
      </aside>
      <main className="workspace">
        <header className="topbar">
          <div>
            <span className="eyebrow">Signed in</span>
            <strong>{session.username}</strong>
            <span className="rolePill">{session.role}</span>
          </div>
          <button className="secondaryButton" onClick={logout}>Logout</button>
        </header>

        {view === "search" && <SearchView session={session} />}
        {view === "playlists" && <PlaylistsView session={session} />}
        {view === "usage" && <UsageView session={session} />}
        {view === "admin" && <AdminView session={session} />}
      </main>
    </div>
  );
}

function LoginScreen({ onLogin }: { onLogin: (session: AuthSession) => void }) {
  const [username, setUsername] = useState("user");
  const [password, setPassword] = useState("user");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      onLogin(await login(username, password));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="loginShell">
      <form className="loginPanel" onSubmit={submit}>
        <div className="brandBlock">
          <div className="brandMark">CQ</div>
          <div>
            <h1>CineQuest</h1>
            <p>Local media management</p>
          </div>
        </div>
        <label>
          Username
          <input value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
          />
        </label>
        {error && <div className="alert">{error}</div>}
        <button className="primaryButton" disabled={loading}>{loading ? "Signing in..." : "Sign in"}</button>
        <p className="hint">Seeded accounts: user/user or admin/admin</p>
      </form>
    </div>
  );
}

function SearchView({ session }: { session: AuthSession }) {
  const [mode, setMode] = useState<SearchMode>("title");
  const [query, setQuery] = useState("Avatar");
  const [results, setResults] = useState<MovieSearchResult[]>([]);
  const [selectedMovie, setSelectedMovie] = useState<Movie | null>(null);
  const [playlists, setPlaylists] = useState<Playlist[]>([]);
  const [targetPlaylist, setTargetPlaylist] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    listPlaylists(session.accessToken).then(setPlaylists).catch(() => setPlaylists([]));
  }, [session.accessToken]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    try {
      const next = await searchMovies(session.accessToken, mode, query);
      setResults(next);
      setSelectedMovie(next.length ? await getMovie(session.accessToken, next[0].id) : null);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  };

  const openMovie = async (movieId: number) => {
    setMessage("");
    setSelectedMovie(await getMovie(session.accessToken, movieId));
  };

  const addSelectedToPlaylist = async () => {
    if (!selectedMovie || !targetPlaylist) return;
    try {
      await addMovieToPlaylist(session.accessToken, Number(targetPlaylist), selectedMovie.id);
      setMessage(`Added "${selectedMovie.title}" to playlist.`);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not add movie");
    }
  };

  return (
    <section className="viewGrid twoColumn">
      <div className="panel">
        <div className="sectionHeader">
          <div>
            <h2>Library</h2>
            <p>Search titles, cast names, or crew names in your imported movie data.</p>
          </div>
        </div>
        <form className="searchForm" onSubmit={submit}>
          <div className="tabs" role="tablist" aria-label="Search type">
            {(["title", "cast", "crew"] as SearchMode[]).map((item) => (
              <button type="button" className={mode === item ? "tab active" : "tab"} key={item} onClick={() => setMode(item)}>
                {item[0].toUpperCase() + item.slice(1)}
              </button>
            ))}
          </div>
          <div className="searchRow">
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={`Search by ${mode}`} />
            <button className="primaryButton" disabled={loading || !query.trim()}>{loading ? "Searching..." : "Search"}</button>
          </div>
        </form>
        {message && <div className="notice">{message}</div>}
        <div className="tableWrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Title</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {results.map((movie) => (
                <tr key={movie.id}>
                  <td>{movie.id}</td>
                  <td>{movie.title || "Untitled"}</td>
                  <td><button className="linkButton" onClick={() => openMovie(movie.id)}>Details</button></td>
                </tr>
              ))}
              {!results.length && (
                <tr>
                  <td colSpan={3} className="emptyCell">Run a search to see movie results.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
      <MovieDetailPanel
        movie={selectedMovie}
        playlists={playlists}
        targetPlaylist={targetPlaylist}
        onTargetPlaylist={setTargetPlaylist}
        onAdd={addSelectedToPlaylist}
      />
    </section>
  );
}

function MovieDetailPanel({
  movie,
  playlists,
  targetPlaylist,
  onTargetPlaylist,
  onAdd
}: {
  movie: Movie | null;
  playlists: Playlist[];
  targetPlaylist: string;
  onTargetPlaylist: (value: string) => void;
  onAdd: () => void;
}) {
  if (!movie) {
    return (
      <div className="panel mutedPanel">
        <h2>Movie Details</h2>
        <p>Select a movie to inspect the detail payload returned by `/api/movies/:id`.</p>
      </div>
    );
  }

  return (
    <div className="panel detailPanel">
      <div className="posterPreview" aria-hidden="true">
        <span>{(movie.title || "CineQuest").slice(0, 2).toUpperCase()}</span>
      </div>
      <div className="sectionHeader">
        <div>
          <h2>{movie.title || "Untitled"}</h2>
          <p>{movie.tagline || movie.original_title || `Movie ID ${movie.id}`}</p>
        </div>
        <span className="scoreBadge">{formatNumber(movie.vote_average)}</span>
      </div>
      <p className="overview">{movie.overview || "No overview available."}</p>
      <div className="metricGrid">
        <Metric label="Release" value={movie.release_date || "N/A"} />
        <Metric label="Runtime" value={movie.runtime ? `${movie.runtime} min` : "N/A"} />
        <Metric label="Budget" value={formatMoney(movie.budget)} />
        <Metric label="Revenue" value={formatMoney(movie.revenue)} />
        <Metric label="Votes" value={formatNumber(movie.vote_count)} />
        <Metric label="Status" value={movie.status || "N/A"} />
      </div>
      <div className="inlineControls">
        <select value={targetPlaylist} onChange={(event) => onTargetPlaylist(event.target.value)}>
          <option value="">Select playlist</option>
          {playlists.map((playlist) => (
            <option key={playlist.id} value={playlist.id}>{playlist.name}</option>
          ))}
        </select>
        <button className="primaryButton" disabled={!targetPlaylist} onClick={onAdd}>Add to playlist</button>
      </div>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function PlaylistsView({ session }: { session: AuthSession }) {
  const [playlists, setPlaylists] = useState<Playlist[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<PlaylistDetail | null>(null);
  const [name, setName] = useState("");
  const [movieId, setMovieId] = useState("");
  const [message, setMessage] = useState("");

  const load = async () => {
    const next = await listPlaylists(session.accessToken);
    setPlaylists(next);
    if (!selectedId && next.length) setSelectedId(next[0].id);
  };

  useEffect(() => {
    load().catch((err) => setMessage(err instanceof Error ? err.message : "Could not load playlists"));
  }, [session.accessToken]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    getPlaylistMovies(session.accessToken, selectedId)
      .then(setDetail)
      .catch((err) => setMessage(err instanceof Error ? err.message : "Could not load playlist movies"));
  }, [selectedId, session.accessToken]);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return;
    try {
      const created = await createPlaylist(session.accessToken, name);
      setName("");
      await load();
      setSelectedId(created.id);
      setMessage("Playlist created.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not create playlist");
    }
  };

  const add = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedId || !movieId) return;
    try {
      setDetail(await addMovieToPlaylist(session.accessToken, selectedId, Number(movieId)));
      setMovieId("");
      setMessage("Movie added.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not add movie");
    }
  };

  const remove = async (id: number) => {
    if (!selectedId) return;
    setDetail(await removeMovieFromPlaylist(session.accessToken, selectedId, id));
  };

  const removePlaylist = async () => {
    if (!selectedId) return;
    await deletePlaylist(session.accessToken, selectedId);
    setSelectedId(null);
    setDetail(null);
    await load();
  };

  return (
    <section className="viewGrid twoColumn">
      <div className="panel">
        <div className="sectionHeader">
          <div>
            <h2>My Playlists</h2>
            <p>Create private lists and manage their movie IDs.</p>
          </div>
        </div>
        <form className="inlineControls" onSubmit={create}>
          <input value={name} onChange={(event) => setName(event.target.value)} placeholder="New playlist name" />
          <button className="primaryButton">Create</button>
        </form>
        {message && <div className="notice">{message}</div>}
        <div className="playlistList">
          {playlists.map((playlist) => (
            <button
              className={selectedId === playlist.id ? "playlistItem active" : "playlistItem"}
              key={playlist.id}
              onClick={() => setSelectedId(playlist.id)}
            >
              <strong>{playlist.name}</strong>
              <span>ID {playlist.id}</span>
            </button>
          ))}
          {!playlists.length && <div className="emptyState">No playlists yet.</div>}
        </div>
      </div>
      <div className="panel">
        <div className="sectionHeader">
          <div>
            <h2>{detail?.name || "Playlist Movies"}</h2>
            <p>{detail ? `${detail.movies.length} movies` : "Select a playlist to view movies."}</p>
          </div>
          {selectedId && <button className="dangerButton" onClick={removePlaylist}>Delete list</button>}
        </div>
        <form className="inlineControls" onSubmit={add}>
          <input value={movieId} onChange={(event) => setMovieId(event.target.value)} placeholder="Movie ID" inputMode="numeric" />
          <button className="primaryButton" disabled={!selectedId || !movieId}>Add movie</button>
        </form>
        <div className="tableWrap">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Title</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {detail?.movies.map((movie) => (
                <tr key={movie.id}>
                  <td>{movie.id}</td>
                  <td>{movie.title}</td>
                  <td><button className="linkButton" onClick={() => remove(movie.id)}>Remove</button></td>
                </tr>
              ))}
              {!detail?.movies.length && (
                <tr>
                  <td colSpan={3} className="emptyCell">No movies in this playlist.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function UsageView({ session }: { session: AuthSession }) {
  const [imageUrl, setImageUrl] = useState("");
  const [message, setMessage] = useState("");

  const refresh = async () => {
    setMessage("");
    try {
      if (imageUrl) URL.revokeObjectURL(imageUrl);
      setImageUrl(await getUsagePngUrl(session.accessToken));
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not load usage chart");
    }
  };

  useEffect(() => {
    refresh();
    return () => {
      if (imageUrl) URL.revokeObjectURL(imageUrl);
    };
  }, [session.accessToken]);

  return (
    <section className="panel">
      <div className="sectionHeader">
        <div>
          <h2>Usage Analytics</h2>
          <p>Rendered from `/api/state/usage/png` and `/api/state/usage/csv` with your JWT.</p>
        </div>
        <div className="buttonGroup">
          <button className="secondaryButton" onClick={refresh}>Refresh</button>
          <button className="primaryButton" onClick={() => downloadUsageCsv(session.accessToken)}>Download CSV</button>
        </div>
      </div>
      {message && <div className="alert">{message}</div>}
      <div className="chartFrame">
        {imageUrl ? <img src={imageUrl} alt="Daily API usage chart" /> : <div className="emptyState">Loading usage chart...</div>}
      </div>
    </section>
  );
}

function AdminView({ session }: { session: AuthSession }) {
  const [users, setUsers] = useState<UserAccount[]>([]);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [moviesFile, setMoviesFile] = useState<File | null>(null);
  const [creditsFile, setCreditsFile] = useState<File | null>(null);
  const [message, setMessage] = useState("");
  const isAdmin = useMemo(() => session.role === "admin", [session.role]);

  const load = async () => {
    if (!isAdmin) return;
    setUsers(await listUsers(session.accessToken));
  };

  useEffect(() => {
    load().catch((err) => setMessage(err instanceof Error ? err.message : "Could not load users"));
  }, [session.accessToken, isAdmin]);

  if (!isAdmin) {
    return (
      <section className="panel mutedPanel">
        <h2>Admin</h2>
        <p>Admin endpoints require an admin JWT. Sign in as `admin` to manage users and imports.</p>
      </section>
    );
  }

  const submitUser = async (event: FormEvent) => {
    event.preventDefault();
    try {
      await createUser(session.accessToken, username, password);
      setUsername("");
      setPassword("");
      await load();
      setMessage("User created.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not create user");
    }
  };

  const toggleUser = async (user: UserAccount) => {
    await setUserActive(session.accessToken, user.id, !user.is_active);
    await load();
  };

  const submitImport = async (event: FormEvent) => {
    event.preventDefault();
    if (!moviesFile || !creditsFile) return;
    try {
      const result = await importMovies(session.accessToken, moviesFile, creditsFile);
      setMessage(`Import complete: ${JSON.stringify(result)}`);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Import failed");
    }
  };

  return (
    <section className="viewGrid twoColumn">
      <div className="panel">
        <div className="sectionHeader">
          <div>
            <h2>User Management</h2>
            <p>Create users and enable or disable accounts.</p>
          </div>
        </div>
        <form className="inlineControls" onSubmit={submitUser}>
          <input value={username} onChange={(event) => setUsername(event.target.value)} placeholder="Username" />
          <input value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Password" type="password" />
          <button className="primaryButton" disabled={!username || !password}>Create</button>
        </form>
        {message && <div className="notice">{message}</div>}
        <div className="tableWrap">
          <table>
            <thead>
              <tr>
                <th>User</th>
                <th>Role</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr key={user.id}>
                  <td>{user.username}</td>
                  <td>{user.role}</td>
                  <td>{user.is_active ? "Active" : "Disabled"}</td>
                  <td>
                    {user.username !== "admin" && (
                      <button className="linkButton" onClick={() => toggleUser(user)}>
                        {user.is_active ? "Disable" : "Enable"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="panel">
        <div className="sectionHeader">
          <div>
            <h2>CSV Import</h2>
            <p>Upload `movies.csv` and `credits.csv` to refresh movie data.</p>
          </div>
        </div>
        <form className="importForm" onSubmit={submitImport}>
          <label>
            Movies CSV
            <input type="file" accept=".csv,text/csv" onChange={(event) => setMoviesFile(event.target.files?.[0] || null)} />
          </label>
          <label>
            Credits CSV
            <input type="file" accept=".csv,text/csv" onChange={(event) => setCreditsFile(event.target.files?.[0] || null)} />
          </label>
          <button className="primaryButton" disabled={!moviesFile || !creditsFile}>Import data</button>
        </form>
      </div>
    </section>
  );
}

export default App;
