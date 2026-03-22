"use client";
import { useState, useCallback } from "react";

const TABS = [
  { key: "raw", label: "📸 Raw Pool", title: "Net se download hui unlabeled images" },
  { key: "labeled", label: "✅ Labeled Output", title: "Successfully labeled images — training-ready" },
  { key: "review", label: "👁️ Review Queue", title: "Low-confidence images jo human review ke liye hold hain" },
  { key: "rejected", label: "❌ Rejected", title: "CLIP ne reject ki hui irrelevant images" },
];

interface ImageItem { name: string; url: string; }

export default function ExplorerPage() {
  const [activeTab, setActiveTab] = useState("raw");
  const [images, setImages] = useState<ImageItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState<ImageItem | null>(null);

  const loadGallery = useCallback(async (status: string) => {
    setActiveTab(status);
    setLoading(true);
    setImages([]);
    try {
      const res = await fetch(`/api/explorer/images?status=${status}&limit=200`);
      if (res.ok) setImages(await res.json());
    } catch {}
    setLoading(false);
  }, []);

  const launchLabelImg = async () => {
    try {
      const res = await fetch("/api/launch-labelimg", { method: "POST" });
      const d = await res.json();
      if (d.error) alert("Error launching LabelImg: " + d.error);
    } catch (e) { alert("Network error: " + e); }
  };

  return (
    <>
      <header className="topbar">
        <div className="topbar-title" title="Aapke server me mojud sabhi scraped files ki visual list">Dataset Gallery Explorer</div>
        <div className="topbar-right">
          <button className="btn btn-yolo" onClick={launchLabelImg} style={{ padding: "6px 14px" }} title="Desktop LabelImg app ko open karein for manual labeling">
            🖥️ Open LabelImg
          </button>
          <span className="time-display">{images.length} Images</span>
        </div>
      </header>

      <div className="page-body">
        {/* Tabs */}
        <div style={{ display: "flex", gap: "10px", marginBottom: "24px", background: "var(--bg-card)", padding: "12px 20px", border: "1px solid var(--border)", borderRadius: "var(--radius)", boxShadow: "var(--shadow)" }}>
          {TABS.map(tab => (
            <button
              key={tab.key}
              className={`tab-btn ${activeTab === tab.key ? "active" : ""}`}
              onClick={() => loadGallery(tab.key)}
              title={tab.title}
              style={{ padding: "8px 16px", borderRadius: "6px", border: "none", background: activeTab === tab.key ? "var(--accent)" : "var(--bg)", color: activeTab === tab.key ? "#fff" : "var(--text-sub)", fontWeight: 600, cursor: "pointer" }}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Gallery Grid */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: "16px" }}>
          {loading && <div style={{ gridColumn: "1/-1", padding: "60px", textAlign: "center", color: "var(--text-dim)" }}>Loading images...</div>}
          {!loading && images.length === 0 && <div style={{ gridColumn: "1/-1", padding: "60px", textAlign: "center", color: "var(--text-dim)", border: "1px dashed var(--border-strong)", borderRadius: "var(--radius)", background: "var(--bg-card)" }}>No images found in this category.</div>}
          {images.map(img => (
            <div
              key={img.name}
              onClick={() => setSelected(img)}
              title="Badi window me open karne ke liye click karein"
              style={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: "8px", overflow: "hidden", cursor: "pointer", transition: "transform 0.2s, border-color 0.2s" }}
              onMouseEnter={e => { (e.currentTarget as HTMLElement).style.transform = "scale(1.03)"; (e.currentTarget as HTMLElement).style.borderColor = "var(--accent)"; }}
              onMouseLeave={e => { (e.currentTarget as HTMLElement).style.transform = ""; (e.currentTarget as HTMLElement).style.borderColor = "var(--border)"; }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={img.url} alt={img.name} loading="lazy" style={{ width: "100%", display: "block", objectFit: "cover", aspectRatio: "1" }} />
              <div style={{ padding: "8px 10px", fontSize: "11px", fontWeight: 600, color: "var(--text-sub)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", borderTop: "1px solid var(--border)" }}>{img.name}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Image Modal */}
      {selected && (
        <div className="modal-overlay show" onClick={() => setSelected(null)}>
          <div className="modal-content side-panel" onClick={e => e.stopPropagation()}>
            <div className="detail-header">
              <h3 title="Selected image filename">{selected.name}</h3>
              <button className="close-btn" onClick={() => setSelected(null)}>×</button>
            </div>
            <div className="detail-body">
              <div className="detail-img-container" style={{ background: "#000" }}>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={selected.url} alt={selected.name} style={{ width: "100%", display: "block", objectFit: "contain" }} title="Full resolution image" />
              </div>
              <div style={{ textAlign: "center", paddingTop: "10px" }}>
                <a href="/studio" className="btn btn-primary" style={{ display: "inline-flex", width: "auto", textDecoration: "none" }} title="Is image ko YOLO system me analyze karne ke liye Studio bhej de">
                  Open in Auto-Label Studio
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
