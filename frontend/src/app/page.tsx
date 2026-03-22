"use client";
import { useEffect, useRef, useState, useCallback } from "react";

// ─── Types ────────────────────────────────────────────────────────────────────
interface StatData { total_raw: number; total_labeled: number; total_review: number; total_rejected: number; total_uploaded: number; domains: number; categories: number; }
interface DomainData { key: string; label: string; icon: string; raw: number; labeled: number; subcategories: { key: string; icon: string; raw: number; labeled: number }[]; }
interface ConfData { high: number; medium: number; low: number; }
interface ActivityRow { filename: string; predicted_label: string; status: string; confidence_score: string; }
interface ApiKey { service: string; active: boolean; count: number; }
interface Folder { name: string; count: number; }
interface YoloBox { class: string; x: number; y: number; w: number; h: number; }
interface YoloItem { filename: string; url: string; boxes: YoloBox[]; }
interface Notif { title: string; message: string; level: string; timestamp: string; read: boolean; }

// ─── Components ───────────────────────────────────────────────────────────────
function StatCard({ icon, value, label, accent }: { icon: string; value: string; label: string; accent: string }) {
  return (
    <div className={`stat-card ${accent}`}>
      <div className="stat-icon">{icon}</div>
      <div className="stat-info">
        <span className="stat-value">{value}</span>
        <span className="stat-label">{label}</span>
      </div>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────
// [x] Build Dashboard page component
// [x] Build Explorer and Studio components
// [x] Configure API proxy for all routes
// [x] Clean up old Flask templates and redirects
// [x] Fix port conflicts and JSON parsing errors (Flask on 5000, Next.js on 3000),
export default function DashboardPage() {
  const [stats, setStats] = useState<StatData | null>(null);
  const [domains, setDomains] = useState<DomainData[]>([]);
  const [conf, setConf] = useState<ConfData>({ high: 0, medium: 0, low: 0 });
  const [activity, setActivity] = useState<ActivityRow[]>([]);
  const [logs, setLogs] = useState<string[]>([]);
  const [logSource, setLogSource] = useState("generation");
  const [domainScope, setDomainScope] = useState("");
  const [apiKeys, setApiKeys] = useState<ApiKey[]>([]);
  const [folders, setFolders] = useState<Folder[]>([]);
  const [yoloStats, setYoloStats] = useState("Loading...");
  const [yoloItems, setYoloItems] = useState<YoloItem[]>([]);
  const [clock, setClock] = useState("");
  const [notifs, setNotifs] = useState<Notif[]>([]);
  const [notifCount, setNotifCount] = useState(0);
  const [notifOpen, setNotifOpen] = useState(false);
  const [selectedDomain, setSelectedDomain] = useState<DomainData | null>(null);
  const [selectedSubcat, setSelectedSubcat] = useState<string | null>(null);
  const [thumbnails, setThumbnails] = useState<{ name: string; url: string }[]>([]);
  const [selectedImg, setSelectedImg] = useState<{ name: string; url: string } | null>(null);
  const notifRef = useRef<HTMLDivElement>(null);

  const [trainStatus, setTrainStatus] = useState({ status: "idle", progress: 0, message: "Ready to train" });

  const fetchTrainStatus = useCallback(async () => {
    try {
      const res = await fetch("/api/train/status");
      if (res.ok) setTrainStatus(await res.json());
    } catch {}
  }, []);

  useEffect(() => {
    const itv = setInterval(fetchTrainStatus, 3000);
    return () => clearInterval(itv);
  }, [fetchTrainStatus]);

  const startTraining = async () => {
    try {
      await fetch("/api/train/start", { method: "POST" });
      fetchTrainStatus();
    } catch { alert("Failed to start training"); }
  };

  useEffect(() => {
    const t = setInterval(() => setClock(new Date().toLocaleTimeString()), 1000);
    return () => clearInterval(t);
  }, []);

  const loadAll = async () => {
    try {
      const [sRes, dRes, cRes, aRes, lRes, syRes, ysRes, ydRes] = await Promise.all([
        fetch("/api/stats"), fetch("/api/domains"), fetch("/api/confidence"),
        fetch("/api/activity?limit=25"), fetch(`/api/logs?source=${logSource}`),
        fetch("/api/system-status"), fetch("/api/yolo/stats"), fetch("/api/yolo/data"),
      ]);
      if (sRes.ok) setStats(await sRes.json());
      if (dRes.ok) setDomains(await dRes.json());
      if (cRes.ok) setConf(await cRes.json());
      if (aRes.ok) setActivity(await aRes.json());
      if (lRes.ok) setLogs(await lRes.json());
      if (syRes.ok) { const d = await syRes.json(); setApiKeys(d.api_keys || []); setFolders(d.folders || []); setNotifCount(d.unread_notifications || 0); }
      if (ysRes.ok) { const ys = await ysRes.json(); setYoloStats(`${ys.labels} Checked / ${ys.images} Sourced`); }
      if (ydRes.ok) setYoloItems(await ydRes.json());
    } catch {}
  };

  useEffect(() => {
    loadAll();
    const interval = setInterval(loadAll, 4000);
    return () => clearInterval(interval);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [logSource]);

  useEffect(() => {
    const handler = (e: MouseEvent) => { if (notifRef.current && !notifRef.current.contains(e.target as Node)) setNotifOpen(false); };
    document.addEventListener("click", handler);
    return () => document.removeEventListener("click", handler);
  }, []);

  const loadNotifications = async () => {
    try { const r = await fetch("/api/notifications"); if (r.ok) setNotifs(await r.json()); } catch {}
  };

  const handleBell = () => {
    setNotifOpen(!notifOpen);
    if (!notifOpen) { loadNotifications(); fetch("/api/notifications/read", { method: "POST" }); setNotifCount(0); }
  };

  const clearNotifs = async () => {
    if (!confirm("Wipe all notifications?")) return;
    await fetch("/api/notifications/clear", { method: "POST" }); setNotifs([]);
  };

  const startPipeline = async (mode: string) => {
    try {
      const r = await fetch("/api/pipeline/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode, domain: domainScope || undefined }) });
      const d = await r.json();
      if (d.error) alert(d.error);
    } catch (e) { alert("Error: " + e); }
  };

  const stopPipeline = async () => { await fetch("/api/pipeline/stop", { method: "POST" }); };

  const openSubcats = (domain: DomainData) => setSelectedDomain(domain);

  const openThumbnails = async (domainKey: string, subcat: string) => {
    setSelectedSubcat(subcat);
    try { const r = await fetch(`/api/thumbnails/${domainKey}/${subcat}`); if (r.ok) setThumbnails(await r.json()); } catch {}
  };

  const confTotal = conf.high + conf.medium + conf.low || 1;

  return (
    <>
      <header className="topbar">
        <div className="topbar-title" title="Aapke workflow aur system ka status grid">Dashboard Overview</div>
        <div className="topbar-right">
          <div className="time-display" title="Live clock">{clock}</div>
          <div className="notif-wrapper" ref={notifRef} onClick={handleBell} title="System alerts aur notifications">
            <div className="notif-bell">🔔</div>
            <div className={`notif-badge ${notifCount > 0 ? "active" : ""}`}>{notifCount}</div>
            <div className={`notif-drawer ${notifOpen ? "open" : ""}`}>
              <div className="notif-header">
                <span>System Alerts</span>
                <span className="clear-all" onClick={(e) => { e.stopPropagation(); clearNotifs(); }}>Clear All</span>
              </div>
              <div>
                {notifs.length === 0 ? <div className="notif-empty">No alerts triggered</div> : notifs.map((n, i) => (
                  <div key={i} className={`notif-item ${n.read ? "" : "unread"}`}>
                    <div className={`notif-icon ${n.level.toLowerCase()}`}>!</div>
                    <div className="notif-content">
                      <span className="notif-title">{n.title}</span>
                      <span className="notif-msg">{n.message}</span>
                      <span className="notif-time">{n.timestamp}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </header>

      <div className="page-body">
        {/* Stats Row */}
        <div className="stats-row" id="stats-anchor">
          <StatCard icon="📦" value={stats?.total_raw.toLocaleString() ?? "—"} label="Raw Images" accent="accent-blue" />
          <StatCard icon="✅" value={stats?.total_labeled.toLocaleString() ?? "—"} label="Accepted" accent="accent-green" />
          <StatCard icon="👁️" value={stats?.total_review.toLocaleString() ?? "—"} label="Review Queue" accent="accent-yellow" />
          <StatCard icon="❌" value={stats?.total_rejected.toLocaleString() ?? "—"} label="Rejected" accent="accent-red" />
          <StatCard icon="☁️" value={stats?.total_uploaded.toLocaleString() ?? "—"} label="Roboflow" accent="accent-purple" />
          <StatCard icon="🌐" value={stats ? `${stats.domains} / ${stats.categories}` : "—"} label="Domain Areas" accent="accent-indigo" />
        </div>

        {/* Domains + Pipeline */}
        <div className="section-grid" id="pipeline-anchor">
          <div>
            <div className="card">
              <div className="card-header">
                <h2 className="card-title"><span className="title-icon">🌐</span> Domain Coverage</h2>
              </div>
              <div className="card-body">
                <div className="domain-list">
                  {domains.length === 0 && <p className="loading">Loading domains...</p>}
                  {domains.map(d => {
                    const pct = d.raw > 0 ? Math.round((d.labeled / Math.max(d.raw, 1)) * 100) : 0;
                    return (
                      <div key={d.key} className="domain-card" onClick={() => openSubcats(d)} title={`${d.label} ke categories aur images browse karein`}>
                        <div className="domain-icon">{d.icon}</div>
                        <div className="domain-meta">
                          <span className="domain-name">{d.label}</span>
                          <span className="domain-sub-count">{d.subcategories.length} categories</span>
                        </div>
                        <div className="domain-right">
                          <span className="domain-pct">{d.labeled > 0 && d.raw === 0 ? "DONE" : `${pct}%`}</span>
                          <div className="progress-track"><div className="progress-fill" style={{ width: `${pct}%` }}></div></div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>

          <div className="section-col">
            <div className="card controls-card">
              <div className="card-header" title="Yaha se AI agent scripts start ya stop karein">
                <h2 className="card-title"><span className="title-icon">🎮</span> Pipeline Execution</h2>
              </div>
              <div className="card-body">
                <div className="scope-row" title="Specific domain set karein">
                  <label>Target Domain:</label>
                  <select value={domainScope} onChange={e => setDomainScope(e.target.value)}>
                    <option value="">All Domains</option>
                    {domains.map(d => <option key={d.key} value={d.key}>{d.icon} {d.label}</option>)}
                  </select>
                </div>
                <div className="btn-grid">
                  <button className="btn btn-primary btn-full" onClick={() => startPipeline("full")} title="A2Z Pipeline: scrape + autolabel + dataset ready karega">▶ Run Full Pipeline (Scrape + Generate)</button>
                  <button className="btn btn-secondary" onClick={() => startPipeline("label")} title="Sirf raw images ko label karega — download nahi karega">🏷️ Trigger Auto-Label</button>
                  <button className="btn btn-secondary" onClick={() => startPipeline("upload")} title="Sabhi verified labeled data ko Roboflow par sync karega">☁️ Upload to Roboflow</button>
                  <button className="btn btn-yolo" onClick={() => startPipeline("yolo")} title="Zero-Shot YOLO-World model trigger karega object detect karne ke liye">🎯 YOLO Detect Objects</button>
                  <button className="btn btn-danger" onClick={stopPipeline} title="Koi bhi active script execution ko forcefully stop karein">⏹ Force Stop</button>
                </div>
              </div>
            </div>

            <div className="card" style={{ border: trainStatus.status === "running" ? "1px solid var(--primary-glow)" : "1px solid var(--border)" }}>
              <div className="card-header">
                <h2 className="card-title"><span className="title-icon">🧠</span> AI Model Training</h2>
              </div>
              <div className="card-body">
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "12px" }}>
                  <span style={{ fontSize: "12px", color: "var(--text-dim)" }}>Current Status:</span>
                  <span style={{ fontSize: "12px", fontWeight: 700, color: trainStatus.status === "running" ? "var(--yellow)" : "var(--primary)" }}>
                    {trainStatus.status.toUpperCase()}
                  </span>
                </div>
                <div style={{ fontSize: "11px", color: "var(--text-dim)", marginBottom: "10px" }}>{trainStatus.message}</div>
                {trainStatus.status === "running" && (
                   <div style={{ background: "var(--bg-input)", height: "4px", borderRadius: "2px", marginBottom: "15px", overflow: "hidden" }}>
                     <div style={{ background: "var(--primary)", height: "100%", width: `${trainStatus.progress}%`, transition: "width 0.3s" }}></div>
                   </div>
                )}
                <div style={{ display: "flex", gap: "10px", marginBottom: "15px" }}>
                  <div style={{ flex: 1, padding: "10px", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: "8px", textAlign: "center" }}>
                    <div style={{ fontSize: "10px", color: "var(--text-dim)", textTransform: "uppercase" }}>Iteration</div>
                    <div style={{ fontSize: "18px", fontWeight: 700 }}>v1.4</div>
                  </div>
                  <div style={{ flex: 1, padding: "10px", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: "8px", textAlign: "center" }}>
                    <div style={{ fontSize: "10px", color: "var(--text-dim)", textTransform: "uppercase" }}>mAP @.5</div>
                    <div style={{ fontSize: "18px", fontWeight: 700, color: "var(--green)" }}>0.82</div>
                  </div>
                </div>
                <button 
                  className="btn btn-primary btn-full" 
                  onClick={startTraining}
                  disabled={trainStatus.status === "running"}
                  title="Run fine-tuning on labeled dataset"
                >
                  {trainStatus.status === "running" ? "⏳ Training..." : "🏗️ Start Fine-Tuning"}
                </button>
              </div>
            </div>

          </div>
        </div>

        {/* Activity + Logs + Health */}
        <div className="section-grid" id="health-anchor">
          <div className="card">
            <div className="card-header" title="Jo images currently process ho rahi hain unki live list">
              <h2 className="card-title"><span className="title-icon">⏱</span> Live Activity</h2>
            </div>
            <div className="card-body" style={{ padding: "10px" }}>
              <div className="activity-feed">
                {activity.length === 0 && <p className="loading">Awaiting pipeline start...</p>}
                {activity.map((r, i) => {
                  const conf = parseFloat(r.confidence_score || "0");
                  let cls = "status-accepted", icon = "✅";
                  if (r.status === "review") { cls = "status-review"; icon = "👁️"; }
                  else if (r.status === "rejected") { cls = "status-rejected"; icon = "❌"; }
                  else if (r.status === "accepted_gpt") { cls = "status-gpt"; icon = "🧠"; }
                  return (
                    <div key={i} className={`activity-row ${cls}`}>
                      <span className="act-icon">{icon}</span>
                      <span className="act-file" title={r.filename}>{r.filename}</span>
                      <span className="act-label">{r.predicted_label || "?"}</span>
                      <span className="act-conf">{(conf * 100).toFixed(1)}%</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="section-col" id="logs-anchor">
            <div className="card">
              <div className="card-header" title="Console view: Terminal output browser me dekhein">
                <h2 className="card-title"><span className="title-icon">📜</span> System Console</h2>
                <div className="log-controls">
                  <select value={logSource} onChange={e => setLogSource(e.target.value)} title="Log stream source select karein">
                    <option value="generation">Scraping</option>
                    <option value="labeling">Classification</option>
                    <option value="roboflow">Uploading</option>
                  </select>
                </div>
              </div>
              <div className="card-body" style={{ padding: "10px" }}>
                <pre className="log-view">{logs.join("\n") || "No logs available."}</pre>
              </div>
            </div>

            <div className="card">
              <div className="card-header" title="APIs aur folder structure ka health check">
                <h2 className="card-title"><span className="title-icon">🛡️</span> Environment Health</h2>
              </div>
              <div className="card-body">
                <div className="health-grid">
                  <div>
                    <div className="health-section-label">API Integrations</div>
                    <div className="api-grid">
                      {apiKeys.map(k => (
                        <div key={k.service} className={`api-item ${k.active ? "active" : "inactive"}`} title={`${k.service} - ${k.active ? "active" : "inactive"}`}>
                          <span className="api-name">{k.service}</span>
                          <span className="api-count">{k.count} keys stored</span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <div className="health-section-label">Folder Structure</div>
                    <div className="folder-list">
                      {folders.map(f => (
                        <div key={f.name} className="folder-row">
                          <span className="folder-name">{f.name}</span>
                          <span className="folder-count">{f.count.toLocaleString()} img</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* YOLO Viewer */}
        <div className="yolo-section" id="yolo-anchor">
          <div className="yolo-header" title="YOLO object detection bounding box viewer — no installs required">
            <div className="yolo-header-left">
              <span className="yolo-icon">🎯</span>
              <div>
                <h2>Zero-Shot Object Detection (Local YOLO)</h2>
                <p>Bounding boxes are natively rendered via HTML5. No external tools required.</p>
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "14px" }}>
              <span className="yolo-stats-badge">{yoloStats}</span>
              <button className="btn btn-primary" onClick={loadAll} title="Viewer canvas ko refresh karein">⟳ Refresh Viewer</button>
            </div>
          </div>
          <div className="yolo-grid">
            {yoloItems.length === 0 && <div className="yolo-empty">Run &apos;YOLO Detect Objects&apos; pipeline to stream bounding boxes here.</div>}
            {yoloItems.map(item => (
              <YoloCard key={item.filename} item={item} />
            ))}
          </div>
        </div>
      </div>

      {/* Domain Subcats Modal */}
      {selectedDomain && (
        <div className="modal-overlay show" onClick={() => setSelectedDomain(null)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>{selectedDomain.icon} {selectedDomain.label} Subcategories</h3>
            <div className="subcats-grid">
              {selectedDomain.subcategories.map(s => (
                <div key={s.key} className="subcat-tile" onClick={() => { openThumbnails(selectedDomain.key, s.key); }}>
                  <span className="subcat-icon">{s.icon}</span>
                  <span className="subcat-name">{s.key.replace(/_/g, " ")}</span>
                  <div className="subcat-counts">
                    <span className="badge raw">{s.raw}</span>
                    <span className="badge labeled">{s.labeled} ✅</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Thumbnail Modal */}
      {selectedSubcat && !selectedImg && (
        <div className="modal-overlay show" onClick={() => setSelectedSubcat(null)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h3>{selectedSubcat.replace(/_/g, " ").toUpperCase()} Details</h3>
            <div className="modal-grid">
              {thumbnails.length === 0 ? <div className="empty">No images logged</div> : thumbnails.map(img => (
                <div key={img.name} className="thumb-item" onClick={() => setSelectedImg(img)}>
                  <img src={img.url} loading="lazy" alt={img.name} />
                  <div className="thumb-overlay">Analyze</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Detail Image Modal */}
      {selectedImg && (
        <div className="modal-overlay show" onClick={() => setSelectedImg(null)}>
          <div className="modal-content side-panel" onClick={e => e.stopPropagation()}>
            <div className="detail-header">
              <h3>🔍 Analysis Details</h3>
              <button className="close-btn" onClick={() => setSelectedImg(null)}>×</button>
            </div>
            <div className="detail-body">
              <div className="detail-img-container">
                <img src={selectedImg.url} alt="Detail View" />
              </div>
              <div className="detail-info">
                <div className="detail-row"><span className="detail-label">File</span><span className="detail-val">{selectedImg.name}</span></div>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function YoloCard({ item }: { item: YoloItem }) {
  return (
    <div className="yolo-item-wrapper" title={`${item.filename} — ${item.boxes.length} objects detected`}>
      <img src={item.url} alt={item.filename} />
      {item.boxes.map((box, i) => {
        const left = `${(box.x - box.w / 2) * 100}%`;
        const top = `${(box.y - box.h / 2) * 100}%`;
        const width = `${box.w * 100}%`;
        const height = `${box.h * 100}%`;
        return (
          <div key={i} style={{ position: "absolute", border: "1.5px solid #0d9488", backgroundColor: "rgba(13,148,136,0.1)", boxSizing: "border-box", left, top, width, height }}>
            <span style={{ position: "absolute", top: "-18px", left: "-1.5px", background: "#0d9488", color: "#fff", fontSize: "9px", fontWeight: 600, padding: "2px 5px", borderRadius: "3px 3px 3px 0", whiteSpace: "nowrap" }}>{box.class}</span>
          </div>
        );
      })}
      <div className="yolo-item-filename">{item.filename}</div>
    </div>
  );
}
