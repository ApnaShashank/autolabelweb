"use client";
import { useEffect, useState, useCallback } from "react";

interface BBox { class: string; class_id: number; x: number; y: number; w: number; h: number; }
interface ImageItem { name: string; url: string; }

export default function StudioPage() {
  const [queue, setQueue] = useState<ImageItem[]>([]);
  const [index, setIndex] = useState(-1);
  const [boxes, setBoxes] = useState<BBox[]>([]);
  const [aiStatus, setAiStatus] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [source, setSource] = useState("raw");
  const [minConf, setMinConf] = useState(0);
  const [maxConf, setMaxConf] = useState(1);
  const [approving, setApproving] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  const current = index >= 0 && index < queue.length ? queue[index] : null;

  const initStudio = useCallback(async (status: string, min: number, max: number) => {
    setIndex(-1);
    setQueue([]);
    setBoxes([]);
    setAiStatus("loading");
    try {
      const res = await fetch(`/api/explorer/images?status=${status}&limit=100&min_conf=${min}&max_conf=${max}`);
      if (res.ok) {
        const data = await res.json();
        setQueue(data);
        if (data.length > 0) setIndex(0);
        else setAiStatus("idle");
      }
    } catch { setAiStatus("error"); }
  }, []);

  useEffect(() => { initStudio(source, minConf, maxConf); }, [source, minConf, maxConf, initStudio]);

  useEffect(() => {
    if (!current) return;
    const runYolo = async () => {
      setBoxes([]);
      setAiStatus("loading");
      try {
        const res = await fetch("/api/studio/predict", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: current.url }) });
        if (res.ok) {
          const d = await res.json();
          setBoxes(d.boxes || []);
          setAiStatus("done");
        } else setAiStatus("error");
      } catch { setAiStatus("error"); }
    };
    runYolo();
  }, [current]);

  const approve = async () => {
    if (!current) return;
    setApproving(true);
    try {
      await fetch("/api/studio/submit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: current.url, boxes }) });
      setIndex(i => i + 1);
    } catch { alert("Error saving annotations."); }
    setApproving(false);
  };

  const prev = () => setIndex(i => Math.max(0, i - 1));
  const next = () => setIndex(i => i + 1);

  const handleAction = async (action: "reject" | "relabel") => {
    if (!current) return;
    setActionLoading(true);
    try {
      const res = await fetch("/api/studio/action", { 
        method: "POST", 
        headers: { "Content-Type": "application/json" }, 
        body: JSON.stringify({ url: current.url, action }) 
      });
      if (res.ok) setIndex(i => i + 1); // Move next directly after action
      else alert("Action failed");
    } catch { 
      alert(`Error during ${action}`); 
    }
    setActionLoading(false);
  };

  const launchLabelImg = async () => {
    try {
      const res = await fetch("/api/launch-labelimg", { method: "POST" });
      const d = await res.json();
      if (d.error) alert("Error launching LabelImg: " + d.error);
    } catch (e) { alert("Network error: " + e); }
  };

  const queueDone = index >= queue.length && queue.length > 0;
  const noImages = queue.length === 0 && aiStatus !== "loading";

  return (
    <>
      <header className="topbar">
        <div className="topbar-title" title="Ye centralized workspace hai jismein sequentially sari images aati rahengi">Interactive YOLO Review Studio</div>
        <div className="topbar-right" style={{ display: "flex", gap: "10px", alignItems: "center" }}>
          <div style={{ display: "flex", background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: "6px", overflow: "hidden" }}>
            <button 
              onClick={() => { setMinConf(0); setMaxConf(1); }}
              style={{ padding: "4px 10px", background: minConf === 0 && maxConf === 1 ? "var(--primary)" : "transparent", color: minConf === 0 && maxConf === 1 ? "#000" : "var(--text)", border: "none", fontSize: "11px", fontWeight: 700, cursor: "pointer" }}
            >ALL</button>
            <button 
              onClick={() => { setMinConf(0.6); setMaxConf(0.85); }}
              style={{ padding: "4px 10px", background: minConf === 0.6 ? "var(--orange)" : "transparent", color: minConf === 0.6 ? "#000" : "var(--text)", border: "none", borderLeft: "1px solid var(--border)", fontSize: "11px", fontWeight: 700, cursor: "pointer" }}
              title="Only images where AI is unsure"
            >🤔 CONFUSED</button>
          </div>
          
          <select
            value={source} onChange={e => setSource(e.target.value)}
            style={{ background: "var(--bg-card)", border: "1px solid var(--border)", color: "var(--text)", padding: "5px 10px", borderRadius: "4px", outline: "none", cursor: "pointer" }}
            title="Data source switch karein"
          >
            <option value="raw">📸 Raw Image Pool</option>
            <option value="review">👁️ Review Queue</option>
            <option value="labeled">✅ Labeled Images</option>
          </select>
          <span className="time-display" title="Queue me bachi files">
            {queueDone ? "Done ✅" : queue.length > 0 ? `${index + 1} / ${queue.length}` : "Empty"}
          </span>
        </div>
      </header>

      <div style={{ display: "flex", gap: "24px", padding: "24px", height: "calc(100vh - 70px)" }}>
        {/* Canvas */}
        <div style={{ flex: 1, background: "#111827", borderRadius: "var(--radius)", border: "1px solid var(--border)", display: "flex", alignItems: "center", justifyContent: "center", position: "relative", overflow: "hidden" }}>
          {(queueDone || noImages) ? (
            <div style={{ color: "#6b7280", fontWeight: 600, fontSize: "16px", textAlign: "center" }}>
              {queueDone ? "🎉 Queue Finished! All images reviewed." : "No images found in this category."}
            </div>
          ) : current ? (
            <div style={{ position: "relative", maxWidth: "100%", maxHeight: "100%" }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={current.url} alt={current.name} style={{ display: "block", maxWidth: "100%", maxHeight: "calc(100vh - 120px)", objectFit: "contain" }} />
              {boxes.map((box, i) => {
                const left = `${(box.x - box.w / 2) * 100}%`;
                const top = `${(box.y - box.h / 2) * 100}%`;
                const width = `${box.w * 100}%`;
                const height = `${box.h * 100}%`;
                return (
                  <div key={i} style={{ position: "absolute", border: "2px solid #00ff88", background: "rgba(0,255,136,0.15)", boxSizing: "border-box", pointerEvents: "none", left, top, width, height }}>
                    <span style={{ position: "absolute", top: "-24px", left: "-2px", background: "#00ff88", color: "#000", fontSize: "12px", fontWeight: 700, padding: "3px 8px", borderRadius: "4px 4px 4px 0", whiteSpace: "nowrap" }}>{box.class}</span>
                  </div>
                );
              })}
            </div>
          ) : (
            <div style={{ color: "#6b7280", fontWeight: 600 }}>Initializing...</div>
          )}
        </div>

        {/* Sidebar Panel */}
        <div style={{ width: "320px", background: "var(--bg-card)", display: "flex", flexDirection: "column", borderRadius: "var(--radius)", border: "1px solid var(--border)", padding: "20px" }}>
          <h2 style={{ fontSize: "16px", marginBottom: "20px" }} title="Annotation capabilities aur saving button">🛠️ Analysis Tools</h2>

          <div style={{ background: "var(--bg-input)", border: "1px solid var(--border)", padding: "14px", borderRadius: "8px", marginBottom: "20px", fontSize: "13px", color: "var(--text-sub)" }}>
            <div style={{ fontWeight: 600, color: "var(--text)", marginBottom: "4px" }} title="Current image ka naam">{current?.name ?? "No file selected"}</div>
            <div>AI Status: <span style={{ color: aiStatus === "done" ? "var(--green)" : aiStatus === "error" ? "var(--red)" : "var(--yellow)", fontWeight: 600 }}>
              {aiStatus === "loading" ? "Analyzing..." : aiStatus === "done" ? "Complete ✓" : aiStatus === "error" ? "Failed" : "Idle"}
            </span></div>
          </div>

          <div style={{ fontSize: "11px", fontWeight: 700, color: "var(--text-dim)", textTransform: "uppercase", marginBottom: "10px" }} title="Model ne current image me jo classes detect kiye">Detected Objects</div>
          <div style={{ flex: 1, overflowY: "auto", marginBottom: "20px" }}>
            {boxes.length === 0 ? (
              <div style={{ color: "var(--text-dim)", fontSize: "12px", textAlign: "center", padding: "20px" }}>No boxes detected yet.</div>
            ) : boxes.map((b, i) => (
              <div key={i} style={{ padding: "10px", border: "1px solid var(--border)", borderRadius: "6px", marginBottom: "8px", background: "var(--bg)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ fontWeight: 600, fontSize: "13px", textTransform: "capitalize" }}>{b.class}</span>
                <span style={{ fontSize: "11px", color: "var(--text-dim)" }}>Auto-Detected</span>
              </div>
            ))}
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <button className="btn btn-primary" onClick={approve} disabled={approving || actionLoading || !current || aiStatus === "loading"} title="Boxes approve karein aur agali image load ho — .txt save hogi">
              {approving ? "Saving..." : "✅ Approve & Next"}
            </button>
            <div style={{ display: "flex", gap: "10px" }}>
              <button className="btn btn-secondary" style={{ flex: 1 }} onClick={prev} disabled={index <= 0 || !current} title="Pichli image par wapas jayein">
                ⏪ Previous
              </button>
              <button className="btn btn-secondary" style={{ flex: 1 }} onClick={next} disabled={!current} title="Bina save kiye is image ko aage badhayein">
                Next ⏩
              </button>
            </div>
            
            <hr style={{ border: 0, borderTop: "1px solid var(--border)", margin: "5px 0" }} />
            
            <button className="btn btn-danger" onClick={() => handleAction("reject")} disabled={actionLoading || approving || !current} title="Is image ko directly reject folder mein dal dein">
              {actionLoading ? "Processing..." : "🗑️ Reject Image"}
            </button>
            <button className="btn btn-warning" onClick={() => handleAction("relabel")} disabled={actionLoading || approving || !current} title="Label galat hai? Isko AI relabeling ke liye process karein">
              {actionLoading ? "Processing..." : "🔄 Flag for Re-label"}
            </button>

            <hr style={{ border: 0, borderTop: "1px solid var(--border)", margin: "5px 0" }} />
            <button className="btn btn-yolo" onClick={launchLabelImg} disabled={actionLoading} title="Desktop LabelImg app launch karein for manual bounding box creation">
              🖥️ Open in LabelImg
            </button>
          </div>
        </div>
      </div>
    </>
  );
}
