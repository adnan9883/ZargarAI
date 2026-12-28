# -*- coding: utf-8 -*-
# ==============================================================================
# ZARGAR AI — MOBILE RADAR & TRACKING APP (PWA)
# Connects directly to master_agent.py & zargar_brain.db
# ==============================================================================
import json
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import master_agent as core

PORT = 8080

# Key radar plotting points (Angle in degrees, Distance tier 1-4)
RADAR_POINTS = [
    {"name": "Bahraich (HQ)", "tier": 0, "angle": 0, "dist": 0.0},
    # Tier 1 (0-150 km)
    {"name": "Lucknow", "tier": 1, "angle": 215, "dist": 0.22},
    {"name": "Gonda", "tier": 1, "angle": 145, "dist": 0.16},
    {"name": "Balrampur", "tier": 1, "angle": 95, "dist": 0.17},
    {"name": "Shravasti", "tier": 1, "angle": 65, "dist": 0.15},
    {"name": "Basti", "tier": 1, "angle": 125, "dist": 0.24},
    {"name": "Ayodhya", "tier": 1, "angle": 165, "dist": 0.21},
    {"name": "Sitapur", "tier": 1, "angle": 255, "dist": 0.20},
    # Tier 2 (150-400 km)
    {"name": "Gorakhpur", "tier": 2, "angle": 115, "dist": 0.44},
    {"name": "Kanpur", "tier": 2, "angle": 225, "dist": 0.46},
    {"name": "Varanasi", "tier": 2, "angle": 155, "dist": 0.48},
    {"name": "Prayagraj", "tier": 2, "angle": 180, "dist": 0.45},
    {"name": "Bareilly", "tier": 2, "angle": 290, "dist": 0.47},
    {"name": "Nepalgunj", "tier": 2, "angle": 20, "dist": 0.38},
    # Tier 3 (400-700 km)
    {"name": "Delhi NCR", "tier": 3, "angle": 295, "dist": 0.72},
    {"name": "Agra", "tier": 3, "angle": 265, "dist": 0.68},
    {"name": "Patna", "tier": 3, "angle": 125, "dist": 0.70},
    {"name": "Dehradun", "tier": 3, "angle": 315, "dist": 0.74},
    {"name": "Ranchi", "tier": 3, "angle": 145, "dist": 0.73},
    # Tier 4 (700-1000 km)
    {"name": "Jaipur", "tier": 4, "angle": 265, "dist": 0.92},
    {"name": "Chandigarh", "tier": 4, "angle": 315, "dist": 0.94},
    {"name": "Bhopal", "tier": 4, "angle": 225, "dist": 0.91},
    {"name": "Kolkata", "tier": 4, "angle": 130, "dist": 0.95},
    {"name": "Indore", "tier": 4, "angle": 235, "dist": 0.96},
]

MANIFEST_JSON = json.dumps({
    "name": "Zargar AI Radar",
    "short_name": "ZargarRadar",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#090D16",
    "theme_color": "#090D16"
})

MOBILE_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<meta name="theme-color" content="#090D16">
<link rel="manifest" href="/manifest.json">
<title>ZARGAR AI — RADAR</title>
<style>
  :root {
    --bg: #090D16;
    --card: #111827;
    --border: #1F2937;
    --text: #F9FAFB;
    --muted: #9CA3AF;
    --hq: #FFFFFF;
    --t1: #10B981;
    --t2: #38BDF8;
    --t3: #F59E0B;
    --t4: #A855F7;
    --active: #EF4444;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Inter', sans-serif; }
  body { background: var(--bg); color: var(--text); padding: 14px; max-width: 520px; margin: 0 auto; }
  header { display: flex; justify-content: space-between; align-items: center; padding-bottom: 12px; border-bottom: 1px solid var(--border); margin-bottom: 14px; }
  .title { font-size: 13px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; }
  .live-pill { font-size: 10px; padding: 4px 9px; border-radius: 99px; background: rgba(16,185,129,0.15); color: var(--t1); border: 1px solid rgba(16,185,129,0.3); }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px; margin-bottom: 14px; }
  .card-h { font-size: 11px; text-transform: uppercase; letter-spacing: 1.2px; color: var(--muted); margin-bottom: 10px; display: flex; justify-content: space-between; }
  .radar-wrap { position: relative; width: 100%; aspect-ratio: 1 / 1; max-width: 340px; margin: 0 auto; }
  canvas { width: 100%; height: 100%; display: block; }
  .legend-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 12px; font-size: 11px; color: var(--muted); }
  .leg-item { display: flex; align-items: center; gap: 6px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
  .stats-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
  .stat-box { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 10px; }
  .stat-val { font-size: 20px; font-weight: 700; color: var(--text); }
  .stat-lbl { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.8px; margin-top: 2px; }
  .btn-row { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .btn {
    background: var(--text); color: var(--bg); border: none; border-radius: 8px;
    padding: 11px; font-size: 12px; font-weight: 700; cursor: pointer; text-align: center;
  }
  .btn-sec { background: transparent; color: var(--text); border: 1px solid var(--border); }
  .status-txt { font-size: 11px; color: var(--t1); margin-top: 8px; min-height: 16px; text-align: center; }
  .feed-item { border-bottom: 1px solid var(--border); padding: 10px 0; }
  .feed-item:last-child { border-bottom: none; }
  .feed-meta { font-size: 10px; color: var(--t2); margin-bottom: 3px; }
  .feed-body { font-size: 12px; color: #D1D5DB; line-height: 1.45; }
</style>
</head>
<body>
<header>
  <div class="title">ZARGAR AI RADAR</div>
  <div class="live-pill">● 1000 KM LIVE</div>
</header>

<div class="card">
  <div class="card-h">
    <span>1000 KM TARGETING RADAR</span>
    <span id="nextTargetBadge" style="color:var(--active); font-weight:700;">TARGET: ...</span>
  </div>
  <div class="radar-wrap">
    <canvas id="radarCanvas" width="360" height="360"></canvas>
  </div>
  <div class="legend-grid">
    <div class="leg-item"><span class="dot" style="background:var(--hq)"></span> Bahraich HQ (0 km)</div>
    <div class="leg-item"><span class="dot" style="background:var(--active)"></span> Active GBP Target</div>
    <div class="leg-item"><span class="dot" style="background:var(--t1)"></span> Tier 1: Core (0–150 km)</div>
    <div class="leg-item"><span class="dot" style="background:var(--t2)"></span> Tier 2: UP Hub (150–400 km)</div>
    <div class="leg-item"><span class="dot" style="background:var(--t3)"></span> Tier 3: North (400–700 km)</div>
    <div class="leg-item"><span class="dot" style="background:var(--t4)"></span> Tier 4: India (700–1000 km)</div>
  </div>
</div>

<div class="card">
  <div class="card-h"><span>ENTERPRISE TELEMETRY</span></div>
  <div class="stats-grid">
    <div class="stat-box"><div class="stat-val" id="stAgents">80</div><div class="stat-lbl">Active Associates</div></div>
    <div class="stat-box"><div class="stat-val" id="stHired">0</div><div class="stat-lbl">Auto-Hired Sub-Agents</div></div>
    <div class="stat-box"><div class="stat-val" id="stMem">0</div><div class="stat-lbl">Synced Memories</div></div>
    <div class="stat-box"><div class="stat-val" id="stRep">0</div><div class="stat-lbl">Saved Reports</div></div>
  </div>
</div>

<div class="card">
  <div class="card-h"><span>1-TAP REMOTE COMMANDS</span></div>
  <div class="btn-row">
    <button class="btn" onclick="triggerAction('/api/run_gbp', 'GBP Pack')">▶ Run GBP Pack</button>
    <button class="btn btn-sec" onclick="triggerAction('/api/run_autopilot', 'Autopilot')">⚡ Run Autopilot</button>
  </div>
  <div id="cmdStatus" class="status-txt">Ready. Connected to Laptop Server.</div>
</div>

<div class="card">
  <div class="card-h"><span>LIVE ASSOCIATE ACTIVITY</span><span onclick="loadData()" style="cursor:pointer; color:var(--text);">↻ Refresh</span></div>
  <div id="feedBox" style="font-size:12px; color:var(--muted);">Loading live brain...</div>
</div>

<script>
const POINTS = __POINTS_JSON__;
let ACTIVE_CITY = "Bahraich";
let sweepAngle = 0;

const canvas = document.getElementById('radarCanvas');
const ctx = canvas.getContext('2d');
const cx = 180, cy = 180, maxR = 162;

function drawRadar() {
  ctx.clearRect(0, 0, 360, 360);

  // Concentric distance rings (150, 400, 700, 1000 km)
  const rings = [0.25, 0.50, 0.75, 1.0];
  const labels = ["150km", "400km", "700km", "1000km"];
  rings.forEach((r, i) => {
    ctx.beginPath();
    ctx.arc(cx, cy, maxR * r, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(255,255,255,0.10)";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = "rgba(156,163,175,0.65)";
    ctx.font = "9px sans-serif";
    ctx.fillText(labels[i], cx + 4, cy - maxR * r + 10);
  });

  // Crosshairs
  ctx.beginPath();
  ctx.moveTo(cx, cy - maxR); ctx.lineTo(cx, cy + maxR);
  ctx.moveTo(cx - maxR, cy); ctx.lineTo(cx + maxR, cy);
  ctx.strokeStyle = "rgba(255,255,255,0.06)";
  ctx.stroke();

  // Radar Sweep Beam
  const rad = (sweepAngle * Math.PI) / 180;
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.arc(cx, cy, maxR, rad - 0.35, rad);
  ctx.closePath();
  const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, maxR);
  grad.addColorStop(0, "rgba(16,185,129,0.28)");
  grad.addColorStop(1, "rgba(16,185,129,0.03)");
  ctx.fillStyle = grad;
  ctx.fill();

  // Plot Targeting Points
  const tierColors = ["#FFFFFF", "#10B981", "#38BDF8", "#F59E0B", "#A855F7"];
  const pulse = (Math.sin(Date.now() / 220) + 1) / 2;

  POINTS.forEach(p => {
    const a = ((p.angle - 90) * Math.PI) / 180;
    const x = cx + Math.cos(a) * (p.dist * maxR);
    const y = cy + Math.sin(a) * (p.dist * maxR);
    const isTarget = p.name.toLowerCase().includes(ACTIVE_CITY.toLowerCase());

    if (isTarget) {
      ctx.beginPath();
      ctx.arc(x, y, 6 + pulse * 6, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(239,68,68,0.85)";
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    ctx.beginPath();
    ctx.arc(x, y, isTarget ? 4.5 : (p.tier === 0 ? 4 : 3), 0, Math.PI * 2);
    ctx.fillStyle = isTarget ? "#EF4444" : tierColors[p.tier];
    ctx.fill();

    ctx.fillStyle = isTarget ? "#FCA5A5" : "rgba(229,231,235,0.8)";
    ctx.font = isTarget ? "bold 10px sans-serif" : "9px sans-serif";
    ctx.fillText(p.name, x + 6, y + 3);
  });

  sweepAngle = (sweepAngle + 1.2) % 360;
  requestAnimationFrame(drawRadar);
}

async function loadData() {
  try {
    const res = await fetch('/api/status');
    const d = await res.json();
    ACTIVE_CITY = d.next_city;
    document.getElementById('nextTargetBadge').textContent = "TARGET: " + d.next_city.toUpperCase();
    document.getElementById('stAgents').textContent = d.total_agents;
    document.getElementById('stHired').textContent = d.hired_agents;
    document.getElementById('stMem').textContent = d.memories;
    document.getElementById('stRep').textContent = d.reports;

    const fb = document.getElementById('feedBox');
    if (!d.recent.length) {
      fb.innerHTML = 'No recent activity yet. Tap "Run GBP Pack" above.';
    } else {
      fb.innerHTML = d.recent.map(r => `
        <div class="feed-item">
          <div class="feed-meta">${r.time} • Associate ${r.id} (${r.name})</div>
          <div class="feed-body">${r.summary.slice(0, 180)}...</div>
        </div>
      `).join('');
    }
  } catch (e) {
    document.getElementById('cmdStatus').textContent = "Reconnecting to laptop...";
  }
}

async function triggerAction(url, label) {
  document.getElementById('cmdStatus').textContent = `⏳ Running ${label} on laptop...`;
  try {
    const res = await fetch(url, { method: 'POST' });
    const d = await res.json();
    document.getElementById('cmdStatus').textContent = `✅ ${d.message}`;
    loadData();
  } catch (e) {
    document.getElementById('cmdStatus').textContent = `❌ Error: ${e}`;
  }
}

drawRadar();
loadData();
setInterval(loadData, 15000);
</script>
</body>
</html>
"""


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class RadarHandler(BaseHTTPRequestHandler):
    def _send(self, content, content_type="application/json", status=200):
        data = content.encode("utf-8") if isinstance(content, str) else content
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            html = MOBILE_HTML.replace("__POINTS_JSON__", json.dumps(RADAR_POINTS))
            self._send(html, "text/html")
        elif self.path == "/manifest.json":
            self._send(MANIFEST_JSON, "application/manifest+json")
        elif self.path == "/api/status":
            mem_count, hired_count = core.BRAIN.get_stats()
            next_city = core.BRAIN.get_next_gbp_city(advance=False)
            reports = len([f for f in os.listdir(core.OUTPUT_DIR) if f.endswith(".md")])
            with core.BRAIN._connect() as conn:
                rows = conn.execute(
                    "SELECT timestamp, agent_id, agent_name, summary FROM memory ORDER BY id DESC LIMIT 6"
                ).fetchall()
            recent = [{"time": r[0], "id": r[1], "name": r[2], "summary": r[3]} for r in rows]
            self._send(json.dumps({
                "total_agents": len(core.AGENTS),
                "hired_agents": hired_count,
                "memories": mem_count,
                "reports": reports,
                "next_city": next_city,
                "recent": recent
            }))
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/api/run_gbp":
            threading.Thread(target=core.run_gbp_domination, daemon=True).start()
            self._send(json.dumps({"message": "GBP Domination started! Check feed/Telegram in 20s."}))
        elif self.path == "/api/run_autopilot":
            threading.Thread(target=core.run_full_autopilot, daemon=True).start()
            self._send(json.dumps({"message": "Full Autopilot started! Check feed/Telegram in 30s."}))
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    ip = get_local_ip()
    print("============================================================")
    print(" ZARGAR AI MOBILE RADAR APP IS LIVE!")
    print(f" Open this link in your Phone Chrome (same Wi-Fi):")
    print(f"   http://{ip}:{PORT}")
    print(" Then tap Chrome Menu (3 dots) -> 'Add to Home screen'")
    print("============================================================")
    ThreadingHTTPServer(("0.0.0.0", PORT), RadarHandler).serve_forever()