"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

export default function Sidebar() {
  const pathname = usePathname();
  const [pipelineStatus, setPipelineStatus] = useState("Idle");
  const [running, setRunning] = useState(false);

  useEffect(() => {
    const check = async () => {
      try {
        const r = await fetch("/api/pipeline/status");
        const d = await r.json();
        const isRunning = d.status === "running";
        setRunning(isRunning);
        setPipelineStatus(isRunning ? "Processing" : "Idle");
      } catch {}
    };
    check();
    const interval = setInterval(check, 4000);
    return () => clearInterval(interval);
  }, []);

  const isActive = (path: string) => pathname === path ? "nav-item active" : "nav-item";

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="sidebar-logo">
          <div className="sidebar-logo-icon">🏷️</div>
          <div>
            <h1>AutoLabel</h1>
            <p>Data Labeling Platform</p>
          </div>
        </div>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-section-label">Main</div>
        <Link href="/" className={isActive("/")} title="System ka overall dashboard dekhne ke liye yaha click kare">
          <span className="nav-icon">📊</span> Overview
        </Link>

        <div className="nav-section-label">Applications</div>
        <Link href="/explorer" className={isActive("/explorer")} title="Poore dataset me saari images grid view me browse karein">
          <span className="nav-icon">🔍</span> Gallery Explorer
        </Link>
        <Link href="/studio" className={isActive("/studio")} title="Ek-ek image ka YOLO extraction inspect karne ke liye dedicated workspace">
          <span className="nav-icon">🖌️</span> Review Studio
        </Link>

        <div className="nav-section-label">Dashboard View</div>
        <a href="/#stats-anchor" className="nav-item" title="Stats aur progress compare karne ke liye">
          <span className="nav-icon">📈</span> Analytics
        </a>
        <a href="/#pipeline-anchor" className="nav-item" title="AI tasks aur workflows ko start/stop karne ka central control">
          <span className="nav-icon">🎮</span> Pipeline Maker
        </a>
        <a href="/#yolo-anchor" className="nav-item" title="YOLO AI model object detection viewer">
          <span className="nav-icon">🎯</span> YOLO Detections
        </a>

        <div className="nav-section-label">System</div>
        <a href="/#health-anchor" className="nav-item" title="API keys aur folders ka health check">
          <span className="nav-icon">🛡️</span> API Health
        </a>
        <a href="/#logs-anchor" className="nav-item" title="Live terminal logs browser me dekhne ke liye">
          <span className="nav-icon">📜</span> System Logs
        </a>
      </nav>

      <div className="sidebar-footer">
        <div className="pipeline-status" title="Pipeline script ka live status">
          <div className={`pipeline-dot ${running ? "running" : ""}`}></div>
          <div className="pipeline-label">
            Pipeline Status
            <strong>{pipelineStatus}</strong>
          </div>
        </div>
      </div>
    </aside>
  );
}
