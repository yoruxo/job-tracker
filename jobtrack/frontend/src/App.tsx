import { useCallback, useEffect, useState } from "react";
import { api, hasToken, setToken, STAGES, type Application, type Resume, type Stats } from "./api";

function Auth({ onDone }: { onDone: () => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [f, setF] = useState({ email: "", password: "", name: "" });
  const [err, setErr] = useState("");
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setErr("");
    try { const r = mode === "login" ? await api.login(f.email, f.password) : await api.register(f.email, f.password, f.name); setToken(r.access_token); onDone(); }
    catch (x) { setErr((x as Error).message); }
  };
  return (
    <form className="auth" onSubmit={submit}>
      <h1>JobTrack</h1>
      <p className="muted">Keep every application, interview and resume tweak in one place.</p>
      {mode === "register" && <input placeholder="Name" value={f.name} onChange={e => setF({ ...f, name: e.target.value })} />}
      <input type="email" required placeholder="Email" value={f.email} onChange={e => setF({ ...f, email: e.target.value })} />
      <input type="password" required minLength={8} placeholder="Password (8+ characters)" value={f.password} onChange={e => setF({ ...f, password: e.target.value })} />
      {err && <p className="err" role="alert">{err}</p>}
      <button className="primary">{mode === "login" ? "Sign in" : "Create account"}</button>
      <button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "Create an account" : "I already have an account"}
      </button>
    </form>
  );
}

function Detail({ app, resumes, reload, close }: { app: Application; resumes: Resume[]; reload: () => void; close: () => void }) {
  const [jd, setJd] = useState(app.job_description);
  const [resumeId, setResumeId] = useState(resumes[0]?.id ?? 0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const latest = app.analyses[0];
  const run = async () => {
    setBusy(true); setErr("");
    try { if (jd !== app.job_description) await api.patchApp(app.id, { job_description: jd }); await api.analyze(app.id, resumeId); reload(); }
    catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  };
  const when = app.interview_at ? new Date(app.interview_at).toISOString().slice(0, 16) : "";
  return (
    <aside className="detail">
      <button className="link" onClick={close}>Close</button>
      <h2>{app.role} at {app.company}</h2>
      <label>Interview date (UTC)
        <input type="datetime-local" value={when} onChange={e => api.patchApp(app.id, { interview_at: e.target.value ? new Date(e.target.value + "Z").toISOString() : null }).then(reload)} />
      </label>
      <p className="muted">We email you 24 hours before.</p>
      <label>Job description<textarea rows={8} value={jd} onChange={e => setJd(e.target.value)} placeholder="Paste the full posting here" /></label>
      {resumes.length === 0 ? <p className="muted">Upload a resume in the top bar to run an analysis.</p> : (
        <div className="row">
          <select value={resumeId} onChange={e => setResumeId(+e.target.value)}>{resumes.map(r => <option key={r.id} value={r.id}>{r.filename}</option>)}</select>
          <button className="primary" disabled={busy} onClick={run}>{busy ? "Analyzing…" : "Analyze resume"}</button>
        </div>)}
      {err && <p className="err" role="alert">{err}</p>}
      {latest && (<section>
        <p className="score">{latest.match_score}<span>% match</span></p>
        <p>{latest.result.summary}</p>
        <h3>Missing keywords</h3>
        <p>{latest.result.missing_keywords.map(k => <mark key={k} className="miss">{k}</mark>)}</p>
        <h3>Already covered</h3>
        <p>{latest.result.matched_keywords.map(k => <mark key={k}>{k}</mark>)}</p>
        <h3>Suggested changes</h3>
        <ul>{latest.result.suggestions.map((s, i) => <li key={i}><b>{s.section}:</b> {s.change}</li>)}</ul>
      </section>)}
      <button className="danger" onClick={() => confirm("Delete this application?") && api.delApp(app.id).then(() => { close(); reload(); })}>Delete application</button>
    </aside>
  );
}

export default function App() {
  const [authed, setAuthed] = useState(hasToken());
  const [apps, setApps] = useState<Application[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [openId, setOpenId] = useState<number | null>(null);
  const [form, setForm] = useState({ company: "", role: "" });
  const [msg, setMsg] = useState("");
  const reload = useCallback(async () => { const [a, r, s] = await Promise.all([api.apps(), api.resumes(), api.stats()]); setApps(a); setResumes(r); setStats(s); }, []);
  useEffect(() => { if (authed) reload().catch(() => {}); }, [authed, reload]);
  if (!authed) return <Auth onDone={() => setAuthed(true)} />;
  const open = apps.find(a => a.id === openId);
  return (
    <div className="shell">
      <header>
        <h1>JobTrack</h1>
        <label className="upload">Upload resume (PDF or .txt)
          <input type="file" accept=".pdf,.txt" onChange={e => { setMsg(""); e.target.files?.[0] && api.upload(e.target.files[0]).then(reload).catch(x => setMsg(x.message)); }} />
        </label>
        <button className="link" onClick={() => { setToken(""); setAuthed(false); }}>Sign out</button>
      </header>
      {msg && <p className="err" role="alert">{msg}</p>}
      {stats && <section className="stats">
        <div><b>{stats.total}</b> tracked</div>
        <div><b>{stats.response_rate}%</b> reached screening or beyond</div>
        <div><b>{stats.avg_match_score ?? "–"}</b> average resume match</div>
        <div className="bars">{STAGES.map(s => <span key={s} title={`${s}: ${stats.by_stage[s]}`} style={{ flex: stats.by_stage[s] || 0.05 }} className={`st-${s}`} />)}</div>
      </section>}
      <form className="add" onSubmit={e => { e.preventDefault(); api.addApp(form).then(() => { setForm({ company: "", role: "" }); reload(); }); }}>
        <input required placeholder="Company" value={form.company} onChange={e => setForm({ ...form, company: e.target.value })} />
        <input required placeholder="Role" value={form.role} onChange={e => setForm({ ...form, role: e.target.value })} />
        <button className="primary">Add application</button>
      </form>
      {apps.length === 0 && <p className="muted">No applications yet. Add the first role you are considering above.</p>}
      <main className={open ? "with-detail" : ""}>
        <div className="board">
          {STAGES.map(s => (
            <section key={s} className="col">
              <h3 className={`st-${s}`}>{s} ({apps.filter(a => a.status === s).length})</h3>
              {apps.filter(a => a.status === s).map(a => (
                <article key={a.id} className="card" tabIndex={0} onClick={() => setOpenId(a.id)} onKeyDown={e => e.key === "Enter" && setOpenId(a.id)}>
                  <b>{a.company}</b><span>{a.role}</span>
                  {a.analyses[0] && <small>{a.analyses[0].match_score}% match</small>}
                  <select aria-label="Stage" value={a.status} onClick={e => e.stopPropagation()} onChange={e => api.patchApp(a.id, { status: e.target.value as Application["status"] }).then(reload)}>
                    {STAGES.map(x => <option key={x}>{x}</option>)}
                  </select>
                </article>))}
            </section>))}
        </div>
        {open && <Detail key={open.id + ":" + open.analyses.length} app={open} resumes={resumes} reload={reload} close={() => setOpenId(null)} />}
      </main>
    </div>
  );
}
