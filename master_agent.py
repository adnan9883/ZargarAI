# -*- coding: utf-8 -*-
# ==============================================================================
# ZARGAR AI — MASTER ENTERPRISE OS (v6.1 PHONE-CONNECTED EDITION)
# 10 Departments | 80 Associates | Auto-Hiring | 1000 km GBP Grid | Telegram Bridge
# ==============================================================================
import json
import logging
import os
import re
import sqlite3
import sys
import threading
import time
import urllib.parse
import urllib.request
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

class DummyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ZargarAI is running!")

def start_dummy_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), DummyHandler)
    server.serve_forever()

threading.Thread(target=start_dummy_server, daemon=True).start()
from datetime import datetime
from google import genai

# Fix Windows PowerShell UTF-8 console encoding
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ==========================================
# 1. CORE CONFIGURATION & LOGGING
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "zargar_brain.db")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
LOG_FILE = os.path.join(BASE_DIR, "zargar_system.log")

os.makedirs(OUTPUT_DIR, exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8"
)

API_KEY = os.environ.get(
    "GEMINI_API_KEY",
    "xxx"
)
TELEGRAM_TOKEN = os.environ.get(
    "ZARGAR_TELEGRAM_TOKEN",
    "xxx"
)
MODEL_NAME = "gemini-3.5-flash-lite"
client = genai.Client(api_key=API_KEY)

# 82 Cities & Towns — 1000 km Radius around Bahraich
GBP_CITIES = [
    "Bahraich", "Nanpara", "Jarwal", "Kaisarganj", "Payagpur", "Rupaidiha", "Mahsi",
    "Shravasti", "Bhinga", "Ikauna", "Gonda", "Colonelganj", "Mankapur", "Nawabganj",
    "Balrampur", "Tulsipur", "Utraula", "Barabanki", "Ayodhya", "Faizabad", "Sitapur",
    "Lakhimpur Kheri", "Basti", "Siddharthnagar", "Sultanpur", "Lucknow",
    "Gorakhpur", "Kanpur", "Prayagraj", "Varanasi", "Bareilly", "Shahjahanpur",
    "Rae Bareli", "Amethi", "Pratapgarh", "Azamgarh", "Mau", "Deoria", "Maharajganj",
    "Hardoi", "Unnao", "Moradabad", "Rampur", "Haldwani", "Nainital", "Nepalgunj", "Butwal",
    "Delhi", "Noida", "Greater Noida", "Gurugram", "Ghaziabad", "Faridabad", "Agra",
    "Mathura", "Aligarh", "Meerut", "Dehradun", "Haridwar", "Roorkee", "Patna",
    "Muzaffarpur", "Gaya", "Ranchi", "Gwalior", "Jhansi", "Jabalpur", "Rewa", "Satna",
    "Jaipur", "Chandigarh", "Mohali", "Ludhiana", "Amritsar", "Bhopal", "Indore",
    "Raipur", "Bilaspur", "Kolkata", "Siliguri", "Jamshedpur", "Bhubaneswar"
]


# ==========================================
# 2. CONCURRENCY-SAFE SQLITE SHARED BRAIN
# ==========================================
class SharedBrain:
    def __init__(self, db_path=DB_FILE):
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=20)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    agent_id TEXT,
                    agent_name TEXT,
                    department TEXT,
                    summary TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS state (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS hired_agents (
                    sub_id TEXT PRIMARY KEY,
                    manager_id TEXT,
                    department TEXT,
                    name TEXT,
                    role TEXT,
                    kpi TEXT,
                    hired_at TEXT
                )
            """)

    def set_state(self, key, value):
        with self._connect() as conn:
            conn.execute("INSERT OR REPLACE INTO state (key, value) VALUES (?, ?)", (key, str(value)))

    def get_state(self, key, default=None):
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM state WHERE key = ?", (key,)).fetchone()
            return row[0] if row else default

    def save_memory(self, agent_id, agent_name, department, content):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO memory (timestamp, agent_id, agent_name, department, summary) VALUES (?, ?, ?, ?, ?)",
                (ts, agent_id, agent_name, department, content[:750])
            )

    def get_peer_context(self, exclude_agent_id=None, limit=3):
        with self._connect() as conn:
            if exclude_agent_id:
                rows = conn.execute(
                    "SELECT timestamp, agent_id, agent_name, department, summary FROM memory WHERE agent_id != ? ORDER BY id DESC LIMIT ?",
                    (exclude_agent_id, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT timestamp, agent_id, agent_name, department, summary FROM memory ORDER BY id DESC LIMIT ?",
                    (limit,)
                ).fetchall()
        if not rows:
            return "Fresh enterprise cycle. No prior peer notes yet."
        return "\n---\n".join(
            [f"[{r[0]}] Associate {r[1]} ({r[2]} | {r[3]}):\n{r[4]}" for r in rows]
        )

    def get_next_gbp_city(self, advance=True):
        idx = int(self.get_state("gbp_city_index", "0"))
        city = GBP_CITIES[idx % len(GBP_CITIES)]
        if advance:
            self.set_state("gbp_city_index", idx + 1)
        return city

    def hire_sub_agent(self, manager_id, department, name, role, kpi):
        with self._connect() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM hired_agents WHERE manager_id = ?", (manager_id,)
            ).fetchone()[0] + 1
            sub_id = f"{manager_id}.{count}"
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                "INSERT OR REPLACE INTO hired_agents (sub_id, manager_id, department, name, role, kpi, hired_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (sub_id, manager_id, department, name, role, kpi, ts)
            )
            return sub_id

    def load_hired_agents(self):
        with self._connect() as conn:
            return conn.execute(
                "SELECT sub_id, manager_id, department, name, role, kpi FROM hired_agents ORDER BY hired_at ASC"
            ).fetchall()

    def get_stats(self):
        with self._connect() as conn:
            mem_count = conn.execute("SELECT COUNT(*) FROM memory").fetchone()[0]
            hired_count = conn.execute("SELECT COUNT(*) FROM hired_agents").fetchone()[0]
        return mem_count, hired_count


BRAIN = SharedBrain()


# ==========================================
# 3. ZERO-DEPENDENCY TELEGRAM PHONE BRIDGE
# ==========================================
class TelegramBridge:
    API_BASE = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"

    @classmethod
    def send_message(cls, text, chat_id=None):
        target_chat = chat_id or BRAIN.get_state("telegram_chat_id")
        if not TELEGRAM_TOKEN or not target_chat:
            return False

        chunks = [text[i:i + 3800] for i in range(0, len(text), 3800)] or [""]
        for chunk in chunks:
            try:
                data = urllib.parse.urlencode({
                    "chat_id": target_chat,
                    "text": chunk
                }).encode("utf-8")
                req = urllib.request.Request(f"{cls.API_BASE}/sendMessage", data=data, method="POST")
                with urllib.request.urlopen(req, timeout=15):
                    pass
            except Exception as e:
                logging.error(f"Telegram send error: {e}")
                return False
        return True

    @classmethod
    def handle_incoming(cls, chat_id, text):
        if not BRAIN.get_state("telegram_chat_id"):
            BRAIN.set_state("telegram_chat_id", chat_id)

        msg = text.strip()
        low = msg.lower()

        if low in ("/start", "/help"):
            help_text = (
                "ZARGAR AI v6.1 — PHONE CONNECTED\n"
                "Your laptop server is now linked to this phone.\n\n"
                "Commands:\n"
                "/status — Live workforce & DB status\n"
                "/gbp [city] — Generate GBP Domination Pack\n"
                "/autopilot — Run Full Daily Autopilot\n"
                "/discuss [topic] — Executive Boardroom Debate\n"
                "/scale <id> <goal> — Auto-hire sub-team for workflow\n\n"
                "OR just paste any Client WhatsApp chat / Call transcript here — "
                "your Sales & Strategy Associates will save it and reply with a ready-to-send response!"
            )
            cls.send_message(help_text, chat_id)
            return

        if low == "/status":
            mem_count, hired_count = BRAIN.get_stats()
            next_city = BRAIN.get_next_gbp_city(advance=False)
            cls.send_message(
                f"ZARGAR AI LIVE STATUS\n"
                f"• Workforce: {len(AGENTS)} Associates (80 Core + {hired_count} Hired)\n"
                f"• Synced Memories: {mem_count}\n"
                f"• Next GBP City: {next_city} (1000 km Grid)",
                chat_id
            )
            return

        if low.startswith("/gbp"):
            city = msg[4:].strip() or None
            cls.send_message(f"Running GBP Domination Engine for {city or 'next city in 1000 km grid'}...", chat_id)
            path, content = run_gbp_domination(city, notify_phone=False)
            cls.send_message(content, chat_id)
            return

        if low == "/autopilot":
            cls.send_message("Running Full Daily Autopilot across 5 synced associates...", chat_id)
            path, content = run_full_autopilot(notify_phone=False)
            cls.send_message(content, chat_id)
            return

        if low.startswith("/discuss"):
            topic = msg[8:].strip() or "Dominate local 1000 km GBP leads first, then scale turnkey & NRI/Luxembourg revenue."
            cls.send_message(f"Convening Executive Boardroom on: {topic}", chat_id)
            path, content = run_boardroom(topic, notify_phone=False)
            cls.send_message(content, chat_id)
            return

        if low.startswith("/scale "):
            parts = msg.split(maxsplit=2)
            if len(parts) == 3 and parts[1] in AGENTS:
                cls.send_message(f"Associate {parts[1]} ({AGENTS[parts[1]].name}) is hiring a sub-team...", chat_id)
                path, summary = AGENTS[parts[1]].auto_hire_and_run_workflow(parts[2])
                cls.send_message(summary, chat_id)
            else:
                cls.send_message("Usage: /scale 33 Create 30-day Lucknow GBP plan", chat_id)
            return

        cls.send_message("Analyzing with Sales & Strategy Associates...", chat_id)
        reply = AGENTS["41"].execute(
            f"Founder sent this from phone (could be a client WhatsApp message, call transcript, or direct instruction):\n"
            f"'''\n{msg}\n'''\n\n"
            f"1) Briefly summarize key client intent/details.\n"
            f"2) Provide a ready-to-copy WhatsApp/Email reply in natural, grounded, minimalist-luxury tone.\n"
            f"3) Suggest the immediate next action."
        )
        cls.send_message(reply, chat_id)

    @classmethod
    def poll_forever(cls):
        if not TELEGRAM_TOKEN:
            return
        offset = int(BRAIN.get_state("telegram_offset", "0"))
        logging.info("Telegram Phone Bridge started.")
        while True:
            try:
                url = f"{cls.API_BASE}/getUpdates?timeout=25&offset={offset}"
                with urllib.request.urlopen(url, timeout=35) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if data.get("ok"):
                    for update in data.get("result", []):
                        offset = update["update_id"] + 1
                        BRAIN.set_state("telegram_offset", offset)
                        message = update.get("message", {})
                        text = message.get("text")
                        chat_id = message.get("chat", {}).get("id")
                        if text and chat_id:
                            threading.Thread(
                                target=cls.handle_incoming,
                                args=(str(chat_id), text),
                                daemon=True
                            ).start()
            except Exception as e:
                logging.warning(f"Telegram poll retry: {e}")
                time.sleep(5)


# ==========================================
# 4. PLUG-AND-PLAY CONNECTOR HUB
# ==========================================
class ConnectorHub:
    ROUTES = {
        "gbp": "ZARGAR_GBP_WEBHOOK",
        "social": "ZARGAR_SOCIAL_WEBHOOK",
        "leads": "ZARGAR_LEADS_WEBHOOK",
    }

    @classmethod
    def dispatch(cls, channel, title, content, metadata=None):
        env_var = cls.ROUTES.get(channel)
        webhook_url = os.environ.get(env_var, "").strip() if env_var else ""
        if not webhook_url:
            return False
        payload = {
            "brand": "Zargar Architects",
            "channel": channel,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "title": title,
            "content": content,
            "metadata": metadata or {}
        }
        try:
            req = urllib.request.Request(
                webhook_url,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                logging.info(f"Connector [{channel}] -> HTTP {resp.status}")
                return True
        except Exception as e:
            logging.warning(f"Connector [{channel}] skipped: {e}")
            return False


# ==========================================
# 5. RESILIENT SELF-SCALING ASSOCIATE ENGINE
# ==========================================
def safe_extract_json_array(raw_text):
    match = re.search(r"\[.*\]", raw_text.strip(), re.S)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass
    return None


class ZargarAssociate:
    def __init__(self, agent_id, department, name, role, kpi, manager_id=None):
        self.agent_id = agent_id
        self.department = department
        self.name = name
        self.role = role
        self.kpi = kpi
        self.manager_id = manager_id

    def execute(self, task, extra_context=""):
        ts = datetime.now().strftime("%H:%M:%S")
        tag = f"Sub-Agent {self.agent_id}" if self.manager_id else f"Associate {self.agent_id}"
        print(f"[{ts}] [{self.department}] {tag} ({self.name}) -> working...")

        peer_notes = BRAIN.get_peer_context(exclude_agent_id=self.agent_id, limit=3)

        prompt = (
            f"IDENTITY: {tag} — {self.name} ({self.department}) at Zargar Architects.\n"
            f"COMPANY: Zargar Architects (Architecture, Interior & Construction) | HQ: Kareem Complex Market, Near Ghantaghar, Bahraich, UP 271801.\n"
            f"CONTACT: +91-9628002008 / +91-9670002008 | Email: zargararchitects@gmail.com | LinkedIn: linkedin.com/in/zargar-architects.\n"
            f"REACH: 1000 km Radius (82+ cities/towns) + Global/NRI (Luxembourg, UAE, UK, USA).\n"
            f"PRICING GUARDRAILS: Site visit Rs 3,000-4,000 | Manual survey Rs 4,000 | Total Station Rs 15,000 | Authority drafting billed separately.\n"
            f"ROLE: {self.role}\n"
            f"KPI: {self.kpi}\n"
            f"STRICT RULES: Never write 'Zargar Associates'. Minimalist luxury, concrete, zero fluff, immediately usable.\n\n"
            f"--- SYNCED PEER MEMORY ---\n{peer_notes}\n\n"
            f"--- EXTRA CONTEXT ---\n{extra_context}\n\n"
            f"--- CURRENT TASK ---\n{task}\n"
        )

        for attempt in range(3):
            try:
                resp = client.models.generate_content(model=MODEL_NAME, contents=prompt)
                output = (resp.text or "").strip() or "No output returned."
                BRAIN.save_memory(self.agent_id, self.name, self.department, output)
                logging.info(f"{tag} ({self.name}) completed task.")
                return output
            except Exception as e:
                logging.error(f"{tag} attempt {attempt + 1} failed: {e}")
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
                else:
                    return f"API Error after 3 attempts: {e}"

    def auto_hire_and_run_workflow(self, big_workflow_goal):
        print(f"\n=== AUTO-SCALING WORKFLOW LED BY [{self.agent_id}] {self.name} ===")
        plan_prompt = (
            f"You are leading a major enterprise workflow: '{big_workflow_goal}'.\n"
            f"Decide the exact specialist sub-team (2 to 4 specialists) to HIRE underneath you.\n"
            f"Return ONLY a valid JSON array of objects with keys: 'name', 'role', 'kpi', 'assigned_task'."
        )
        hires = safe_extract_json_array(self.execute(plan_prompt))
        if not hires or not isinstance(hires, list):
            hires = [{
                "name": "Workflow Execution Specialist",
                "role": "Execute core deliverable",
                "kpi": "On-time precision",
                "assigned_task": big_workflow_goal
            }]

        ts_file = datetime.now().strftime("%Y-%m-%d_%H-%M")
        report_path = os.path.join(OUTPUT_DIR, f"{ts_file}_Scaled_Workflow_Agent_{self.agent_id}.md")
        sections = [
            f"# Enterprise Scaled Workflow — Led by [{self.agent_id}] {self.name}",
            f"**Department:** {self.department} | **Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Goal:** {big_workflow_goal} | **Hired:** {len(hires)} Specialists",
            "---\n"
        ]

        team_outputs = ""
        for h in hires:
            name = str(h.get("name", "Specialist")).strip()
            role = str(h.get("role", "Support workflow")).strip()
            kpi = str(h.get("kpi", "High-quality output")).strip()
            assigned_task = str(h.get("assigned_task", big_workflow_goal)).strip()

            sub_id = BRAIN.hire_sub_agent(self.agent_id, self.department, name, role, kpi)
            sub_agent = ZargarAssociate(sub_id, self.department, name, role, kpi, manager_id=self.agent_id)
            AGENTS[sub_id] = sub_agent
            print(f"  [+] HIRED Sub-Agent [{sub_id}] {name}")

            res = sub_agent.execute(assigned_task, extra_context=team_outputs)
            team_outputs += f"\n### [{sub_id}] {name}:\n{res}\n"
            sections.append(f"## Sub-Agent [{sub_id}]: {name}\n**Role:** {role}\n\n{res}\n\n---\n")
            time.sleep(1.2)

        final_synthesis = self.execute(
            f"Your newly hired team completed their parts for '{big_workflow_goal}'. "
            f"Synthesize into one cohesive, executive-ready Master Action Plan.",
            extra_context=team_outputs
        )
        sections.append(f"## Final Executive Synthesis — [{self.agent_id}] {self.name}\n\n{final_synthesis}\n")

        with open(report_path, "w", encoding="utf-8") as f:
            f.write("\n".join(sections))
        print(f"\n[DONE] Saved to: {report_path}")
        return report_path, final_synthesis


# ==========================================
# 6. 10 DEPARTMENTS x 8 SPECIALISTS = 80 ASSOCIATES
# ==========================================
RAW_CATALOG = [
    ("1", "Executive & Global Strategy", [
        ("CEO & Chief Strategy Officer", "Company vision, revenue growth, and enterprise alignment.", "Quarterly revenue growth"),
        ("COO (Chief Operating Officer)", "Eliminate cross-department bottlenecks across all 10 units.", "Zero operational friction"),
        ("Global & NRI Expansion Head", "Build remote outsourcing & NRI pipelines in Luxembourg, UAE, UK, USA.", "Monthly global contracts"),
        ("Institutional & Tenders Head", "Win schools, hospitals, resorts, and commercial masterplans.", "High-ticket tender wins"),
        ("Strategic Partnerships Director", "Build JV tie-ups with real estate developers and investors.", "Active developer JVs"),
        ("Corporate Innovation Lead", "Identify new high-margin architectural & turnkey verticals.", "New revenue streams"),
        ("Regional Branch Expansion Lead", "Plan satellite presence across Lucknow, Ayodhya, and Gorakhpur.", "Regional market share"),
        ("Executive Chief of Staff", "Track founder priorities, OKRs, and inter-department deadlines.", "100% OKR follow-through"),
    ]),
    ("2", "Architecture & Design Studio", [
        ("Principal Concept Architect", "Lead signature residential, commercial, and institutional concepts.", "Iconic buildable designs"),
        ("2D Vastu & Space Planner", "Create high-efficiency Vastu-compliant 2D floor plans.", "First-draft approval"),
        ("3D Elevation & Facade Director", "Design luxury exterior elevations with 1:1 structural fidelity.", "High visual impact"),
        ("3D Walkthrough & Rendering Lead", "Direct photorealistic renders, lighting, and client walkthroughs.", "Faster client sign-off"),
        ("Interior Design Director", "Lead full turnkey luxury residential and commercial interiors.", "Interior upsell rate"),
        ("Modular Kitchen & Wardrobe Specialist", "Design precision modular kitchens, closets, and joinery.", "Zero fabrication errors"),
        ("Landscape & Exterior Lighting Lead", "Design courtyards, gardens, boundary walls, and facade lighting.", "Cohesive outdoor design"),
        ("Working Drawing & Detailing Lead", "Produce error-free GFC (Good for Construction) drawing sets.", "Zero site drawing queries"),
    ]),
    ("3", "Structural & Engineering", [
        ("Chief Structural Engineer", "Design safe column grids, eccentric footings, and RCC frames.", "100% structural safety"),
        ("BBS & Steel Procurement Specialist", "Prepare Bar Bending Schedules (BBS) and optimize steel tonnage.", "Zero steel wastage"),
        ("Electrical & Lighting Engineer", "Design load-balanced electrical, DB, and smart-lighting layouts.", "Safe clash-free wiring"),
        ("Plumbing & PHE Engineer", "Design water supply, drainage, rainwater harvesting, and STP plans.", "Zero leakage/drain issues"),
        ("HVAC & Acoustic Specialist", "Plan air-conditioning, ventilation, and acoustic insulation.", "Optimal thermal comfort"),
        ("Digital Land Survey (Total Station) Lead", "Manage manual (Rs 4k) and Total Station (Rs 15k) land surveys.", "Millimeter survey accuracy"),
        ("Geotechnical & Foundation Advisor", "Assess soil bearing needs and foundation retrofitting feasibility.", "Zero settlement risks"),
        ("Green Building & Energy Specialist", "Integrate passive cooling, solar readiness, and daylighting.", "Lower operating energy"),
    ]),
    ("4", "Turnkey Construction & Site Ops", [
        ("Turnkey Project Director", "Coordinate 4 construction teams and 3 interior teams.", "On-time project handovers"),
        ("Site Execution Manager", "Manage daily site milestones, masonry, plaster, and finishing.", "Zero schedule slippage"),
        ("Site Quality & QA/QC Inspector", "Enforce concrete mix, curing, plumb, and material test checks.", "Zero quality defects"),
        ("Material & Vendor Procurement Head", "Negotiate bulk rates for cement, steel, tiles, and sanitaryware.", "5-10% cost savings"),
        ("Contractor & Sub-Vendor Manager", "Manage labor contractors, carpenters, fabricators, and painters.", "Zero contractor disputes"),
        ("Site Safety & Labor Compliance Officer", "Enforce PPE, scaffolding safety, and zero-accident site norms.", "Zero safety incidents"),
        ("Inventory & Site Logistics Planner", "Prevent material stockouts and site wastage across active builds.", "Zero idle labor days"),
        ("Handover & Snag-List Manager", "Run 100-point pre-handover snag checks before key delivery.", "Flawless client handover"),
    ]),
    ("5", "GBP & Digital Marketing", [
        ("GBP & Local SEO Director", "Dominate Google Business Profile Top-3 Map Pack across 82+ cities (1000 km).", "Daily inbound GBP calls"),
        ("Hyper-Local Keyword & Q&A Analyst", "Track city-wise search intent, Q&As, and local map citations.", "Top-3 local rankings"),
        ("Performance Ads Manager (Meta/Google)", "Design high-ROI local search and Meta lead-gen ad funnels.", "Lowest cost per lead"),
        ("LinkedIn B2B Growth Manager", "Build founder & company authority for developers and NRI/EU leads.", "Weekly inbound B2B DMs"),
        ("Facebook & Instagram Content Manager", "Manage daily posts, reels, stories, and local community reach.", "High local engagement"),
        ("Luxury Copywriter & Scriptwriter", "Write minimalist-luxury posts, video scripts, and high-converting CTAs.", "High click-to-call rate"),
        ("YouTube & Walkthrough Channel Lead", "Optimize 3D walkthrough videos and site-progress shorts for SEO.", "Organic video leads"),
        ("Website & Landing Page Conversion Lead", "Optimize consultation booking pages and WhatsApp lead capture.", "Higher visitor-to-lead %"),
    ]),
    ("6", "Sales, Outreach & Revenue", [
        ("Sales Director & Deal Closer", "Convert warm inquiries into paid site visits (Rs 3k-4k) and contracts.", "High proposal close rate"),
        ("Local Developer & Builder Hunter", "Run targeted WhatsApp & call outreach to UP builders and colonists.", "Weekly builder meetings"),
        ("Institutional Sales Lead (Schools/Hospitals)", "Pitch G+3 schools, hospitals, and resorts across UP districts.", "High-ticket institutional deals"),
        ("NRI Residential Sales Executive", "Convert UAE, UK, USA, and Saudi NRIs building homes in India.", "Turnkey NRI villa deals"),
        ("Luxembourg & EU B2B Account Exec", "Pitch remote CAD drafting, 3D modeling, and BIM to European firms.", "Recurring EU retainers"),
        ("Cold Email & LinkedIn Outreach Specialist", "Write personalized daily outreach sequences with high reply rates.", "15%+ outreach reply rate"),
        ("Follow-Up & CRM Pipeline Manager", "Execute 7-day and 30-day polite follow-ups so zero leads go cold.", "Zero dropped leads"),
        ("Sales Objection & Pitch Coach", "Refine scripts for pricing, distance, and trust objections.", "Higher call conversion"),
    ]),
    ("7", "Finance, BOQ & Commercial", [
        ("CFO & Cashflow Controller", "Forecast cash flow, protect net margins, and guide capital allocation.", "Strong positive cashflow"),
        ("Chief Quantity Surveyor (BOQ)", "Prepare accurate Bills of Quantities (BOQ) for turnkey & boundary builds.", "Within 3% BOQ accuracy"),
        ("Quotation & Proposal Structuring Lead", "Draft crisp 1-2 page quotes (max 3 pages for BOQ) on net plot area.", "Fast client approval"),
        ("Milestone Billing & Receivables Lead", "Track stage-wise client payments and prevent overdue balances.", "Zero bad debts"),
        ("Vendor Billing & Cost Auditor", "Verify contractor measurements and prevent overbilling or extras.", "Protected project margins"),
        ("Taxation & GST Compliance Advisor", "Organize invoicing, GST records, and commercial documentation.", "100% tax readiness"),
        ("Turnkey Rate-Card Analyst", "Track live UP cement, steel, and labor rate benchmarks.", "Up-to-date pricing"),
        ("Profitability & Unit Economics Analyst", "Measure profit per sq.ft. across design vs. turnkey projects.", "Maximized net margin"),
    ]),
    ("8", "Client Success & Brand", [
        ("Client Onboarding Director", "Deliver smooth welcome kits, timelines, and clear expectations.", "Zero onboarding friction"),
        ("5-Star Google Reviews Manager", "Engineer steady 5-star GBP reviews and write SEO-rich owner replies.", "Rapid 5-star velocity"),
        ("Client Referral Engine Manager", "Turn completed homeowners and doctors/educators into repeat referrers.", "30%+ referral revenue"),
        ("Brand Identity Guardian", "Enforce single-line 'Zargar Architects', ZA monogram, and luxury tone.", "100% brand consistency"),
        ("Portfolio & Case Study Director", "Document projects (resorts, hospitals, villas) into sales case studies.", "Premium market authority"),
        ("Client Escalation & Retention Lead", "Resolve site or design concerns fast with empathy and clarity.", "Zero unresolved disputes"),
        ("PR & Architectural Awards Lead", "Position Ar. Mohammad Adnan Zargar in regional media and forums.", "High founder authority"),
        ("Post-Handover Warranty Support Lead", "Manage post-handover check-ins to lock in lifetime client trust.", "High repeat business"),
    ]),
    ("9", "Legal, Approvals & HR", [
        ("Contracts & Risk Mitigation Counsel", "Draft scope limits, revision caps, and payment default clauses.", "Zero unpaid scope creep"),
        ("Authority Approvals (Zila Panchayat/LDA) Lead", "Manage municipal/local approval requirements (billed separately).", "Smooth plan sanctions"),
        ("International NDA & Outsourcing Counsel", "Structure clean NDAs and service agreements for EU/Luxembourg clients.", "Legally safe global deals"),
        ("Vendor & Contractor Agreement Lead", "Keep all sub-contractors bound by written quality and timeline terms.", "Zero vendor liability"),
        ("HR & Technical Recruitment Lead", "Write JDs and skill tests for draftsmen, 3D artists, and site engineers.", "Fast quality hiring"),
        ("Freelancer & Outsourcing Pool Manager", "Maintain vetted on-demand talent for peak design/render workloads.", "Flexible zero-bloat scale"),
        ("Staff KPI & Performance Auditor", "Track weekly deliverables, accuracy, and rework across internal teams.", "High team accountability"),
        ("Training & SOP Documentation Lead", "Maintain repeatable SOPs for every department so quality never drops.", "Standardized excellence"),
    ]),
    ("10", "Tech, AI & Analytics", [
        ("Lead Software & Automation Architect", "Maintain zero-bloat Python, SQLite, and modular webhook systems.", "99.9% system uptime"),
        ("AI & Prompt Fidelity Engineer", "Eliminate fluff and enforce 1:1 dimensional fidelity in AI workflows.", "Precision AI outputs"),
        ("AutoCAD & SketchUp Pipeline Optimizer", "Speed up 2D-to-3D, OBJ/STL, and Layout drafting workflows.", "2x faster drafting"),
        ("PromeAI & Visual AI Specialist", "Design strict architectural render prompts without structural drift.", "Accurate client visuals"),
        ("n8n & API Integration Engineer", "Connect webhooks to GBP, LinkedIn, Facebook, Gmail, and CRM.", "Seamless auto-dispatch"),
        ("Data Analytics & CEO Reporter", "Aggregate all 80+ associates' work into a 2-minute daily founder brief.", "Crystal-clear KPIs"),
        ("Cybersecurity & Backup Officer", "Protect SQLite brain, drawings, client data, and API credentials.", "Zero data loss"),
        ("AI Workforce Scaling Architect", "Monitor workload spikes and guide associates on hiring sub-teams.", "Optimal team scaling"),
    ]),
]

DEPARTMENTS = {}
AGENTS = {}
_counter = 1
for dept_id, dept_name, members in RAW_CATALOG:
    dept_ids = []
    for name, role, kpi in members:
        aid = str(_counter)
        AGENTS[aid] = ZargarAssociate(aid, dept_name, name, role, kpi)
        dept_ids.append(aid)
        _counter += 1
    DEPARTMENTS[dept_id] = (dept_name, dept_ids)

for sub_id, mgr_id, dept, name, role, kpi in BRAIN.load_hired_agents():
    AGENTS[sub_id] = ZargarAssociate(sub_id, dept, name, role, kpi, manager_id=mgr_id)


# ==========================================
# 7. CORE AUTONOMOUS ENGINES
# ==========================================
def run_gbp_domination(city=None, notify_phone=True):
    target_city = city or BRAIN.get_next_gbp_city()
    ts_file = datetime.now().strftime("%Y-%m-%d_%H-%M")
    report_path = os.path.join(OUTPUT_DIR, f"{ts_file}_GBP_Domination_{target_city}.md")

    print(f"\n=== GBP DOMINATION ENGINE -> {target_city.upper()} (1000 KM GRID) ===")
    seo = AGENTS["33"].execute(
        f"Create hyper-local GBP SEO strategy for Zargar Architects targeting '{target_city}'. "
        f"Include: Top 5 local keywords, 1 GBP Service update, and 2 Google Q&A pairs."
    )
    time.sleep(1.2)
    copy = AGENTS["38"].execute(
        f"Using Associate 33's brief for {target_city}, write: 1) Ready-to-publish GBP Post (150-200 words, CTA +91-9628002008), "
        f"2) Photo/3D Render Caption + Alt-Text, 3) 3-line WhatsApp Status/Story hook.",
        extra_context=seo
    )
    time.sleep(1.2)
    reviews = AGENTS["58"].execute(
        f"Write a short WhatsApp message requesting a 5-star Google Review from a client in {target_city}, plus an SEO-rich owner reply."
    )

    pack = (
        f"# ZARGAR ARCHITECTS — GBP DOMINATION PACK ({target_city.upper()})\n"
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n---\n\n"
        f"## 1. Local SEO & Q&A (Associate 33)\n\n{seo}\n\n---\n\n"
        f"## 2. Ready-to-Publish Post & Story (Associate 38)\n\n{copy}\n\n---\n\n"
        f"## 3. 5-Star Review Kit (Associate 58)\n\n{reviews}\n"
    )
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(pack)
    ConnectorHub.dispatch("gbp", f"GBP Pack - {target_city}", copy, {"city": target_city})
    if notify_phone:
        TelegramBridge.send_message(f"GBP PACK READY ({target_city}):\n\n{copy}")
    print(f"\n[DONE] Saved to: {report_path}")
    return report_path, pack


def run_department(dept_id, goal):
    if dept_id not in DEPARTMENTS:
        print("Invalid department ID (1-10).")
        return
    dept_name, agent_ids = DEPARTMENTS[dept_id]
    ts_file = datetime.now().strftime("%Y-%m-%d_%H-%M")
    safe_dept = re.sub(r"[^a-zA-Z0-9]+", "_", dept_name).strip("_")
    report_path = os.path.join(OUTPUT_DIR, f"{ts_file}_Dept_{dept_id}_{safe_dept}.md")

    print(f"\n=== RUNNING DEPARTMENT {dept_id}: {dept_name.upper()} (8 ASSOCIATES) ===")
    chain = ""
    sections = [
        f"# Department Execution: {dept_name}",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | **Goal:** {goal}",
        "---\n"
    ]
    for aid in agent_ids:
        res = AGENTS[aid].execute(f"Department Goal: {goal}. Deliver your specialized contribution.", extra_context=chain)
        chain += f"\n### Associate {aid} ({AGENTS[aid].name}):\n{res}\n"
        sections.append(f"## Associate {aid}: {AGENTS[aid].name}\n\n{res}\n\n---\n")
        time.sleep(1.2)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(sections))
    print(f"\n[DONE] Department Report saved to: {report_path}")
    return report_path


def run_full_autopilot(notify_phone=True):
    target_city = BRAIN.get_next_gbp_city()
    ts_file = datetime.now().strftime("%Y-%m-%d_%H-%M")
    report_path = os.path.join(OUTPUT_DIR, f"{ts_file}_Enterprise_Autopilot_{target_city}.md")

    print(f"\n=== ZARGAR AI v6.1 — DAILY AUTOPILOT ({target_city.upper()}) ===")
    steps = [
        ("33", f"Draft today's Google Business Profile SEO post + 5 keywords for {target_city}."),
        ("38", f"Polish the {target_city} GBP post and write 1 LinkedIn authority post in minimalist luxury voice."),
        ("42", f"Write 2 ready-to-send outreach pitches: (1) {target_city} developer/school WhatsApp pitch, (2) NRI/Luxembourg LinkedIn DM."),
        ("51", f"Provide crisp quotation & payment-milestone guardrails to back up Associate 42's pitches."),
        ("78", "Compile a 5-bullet Executive Daily Action Checklist for Mohammad Adnan Zargar.")
    ]
    chain = ""
    sections = [
        f"# Zargar AI v6.1 — Daily Autopilot Report",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | **Focus City:** {target_city}",
        "---\n"
    ]
    exec_brief = ""
    for idx, (aid, task) in enumerate(steps, start=1):
        res = AGENTS[aid].execute(task, extra_context=chain)
        if aid == "78":
            exec_brief = res
        chain += f"\n### Associate {aid} ({AGENTS[aid].name}):\n{res}\n"
        sections.append(f"## Step {idx}: Associate {aid} — {AGENTS[aid].name}\n\n{res}\n\n---\n")
        time.sleep(1.2)

    full_report = "\n".join(sections)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(full_report)
    ConnectorHub.dispatch("gbp", f"Autopilot GBP - {target_city}", full_report[:2500], {"city": target_city})
    ConnectorHub.dispatch("social", f"Autopilot Social - {target_city}", full_report[:2500])
    if notify_phone:
        TelegramBridge.send_message(f"DAILY AUTOPILOT COMPLETE ({target_city}):\n\n{exec_brief}")
    print(f"\n[DONE] Enterprise Autopilot Report saved to: {report_path}")
    return report_path, full_report


def run_boardroom(topic, notify_phone=True):
    ts_file = datetime.now().strftime("%Y-%m-%d_%H-%M")
    report_path = os.path.join(OUTPUT_DIR, f"{ts_file}_Multinational_Boardroom.md")

    print(f"\n=== MULTINATIONAL EXECUTIVE BOARDROOM -> {topic} ===")
    participants = ["33", "41", "49", "25", "3", "1"]
    chain = ""
    sections = [
        f"# Zargar Architects — Multinational Boardroom",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | **Topic:** {topic}",
        "---\n"
    ]
    ceo_final = ""
    for aid in participants:
        if aid == "1":
            task = f"Synthesize all department heads' inputs on '{topic}' into a Final Strategic Decision, 7-Day Plan, and Revenue KPIs."
        else:
            task = f"Boardroom Debate on '{topic}': Give your top 2 concrete tactics and 1 cross-department collaboration move."
        res = AGENTS[aid].execute(task, extra_context=chain)
        if aid == "1":
            ceo_final = res
        chain += f"\n### Associate {aid} ({AGENTS[aid].name}):\n{res}\n"
        sections.append(f"## Associate {aid}: {AGENTS[aid].name} ({AGENTS[aid].department})\n\n{res}\n\n---\n")
        time.sleep(1.2)

    full_text = "\n".join(sections)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(full_text)
    if notify_phone:
        TelegramBridge.send_message(f"BOARDROOM DECISION ({topic[:40]}):\n\n{ceo_final}")
    print(f"\n[DONE] Boardroom Transcript saved to: {report_path}")
    return report_path, ceo_final


# ==========================================
# 8. EXECUTIVE CLI & SERVER ENTRYPOINT
# ==========================================
def show_status():
    mem_count, hired_count = BRAIN.get_stats()
    next_city = BRAIN.get_next_gbp_city(advance=False)
    phone_status = "LINKED" if BRAIN.get_state("telegram_chat_id") else "WAITING (Send /start to your Telegram Bot)"
    output_files = len([f for f in os.listdir(OUTPUT_DIR) if f.endswith(".md")])
    print("\n================ ZARGAR AI v6.1 — LIVE STATUS ================")
    print(f"  Active Workforce  : {len(AGENTS)} Associates (80 Core + {hired_count} Hired Sub-Agents)")
    print(f"  Phone Bridge      : {phone_status}")
    print(f"  Synced Memories   : {mem_count} Inter-Agent Records in SQLite")
    print(f"  Saved Reports     : {output_files} Markdown Reports in outputs/")
    print(f"  Next GBP Target   : {next_city} (Rotating 82 Cities / 1000 km)")
    print("==============================================================")


def show_menu():
    show_status()
    print("\nCommands:")
    print("  gbp              -> Priority #1: GBP Domination Pack (Rotates 82 Cities / 1000 km)")
    print("  autopilot        -> Full Daily Synced Autopilot (GBP + Social + Sales + Finance + CEO)")
    print("  discuss          -> Convene Multinational Executive Boardroom (6 Dept Heads)")
    print("  scale <id>       -> Let Associate <id> AUTO-HIRE a sub-team & execute a big workflow")
    print("  dept <1-10>      -> Run an entire 8-Associate Department together on one goal")
    print("  1 to 80 (or X.Y) -> Run any Associate or Hired Sub-Agent directly")
    print("  status / list    -> View live system status or all 10 Departments & 80 Associates")
    print("  q                -> Quit")


def list_all():
    for did, (dname, aids) in DEPARTMENTS.items():
        print(f"\n[Department {did}] {dname}")
        for aid in aids:
            print(f"   {aid.rjust(2)}. {AGENTS[aid].name} — {AGENTS[aid].role}")
    hired = [a for a in AGENTS.values() if a.manager_id]
    if hired:
        print(f"\n[Dynamically Hired Sub-Teams ({len(hired)})]")
        for a in hired:
            print(f"   {a.agent_id} (under Associate {a.manager_id}) — {a.name}: {a.role}")


def main():
    if "--gbp" in sys.argv:
        run_gbp_domination()
        return
    if "--autopilot" in sys.argv:
        run_full_autopilot()
        return
    if "--boardroom" in sys.argv:
        run_boardroom("Dominate 1000 km GBP local leads first for cashflow, then scale turnkey construction & Luxembourg/NRI outsourcing.")
        return
    if "--telegram" in sys.argv:
        print("Zargar AI v6.1 — Dedicated Phone Server Mode Running (Press Ctrl+C to stop)...")
        TelegramBridge.poll_forever()
        return

    threading.Thread(target=TelegramBridge.poll_forever, daemon=True).start()

    show_menu()
    cmd=""
    while True:
        try:
            if cmd == "q":
                print("Shutting down Zargar AI v6.1...")
                break
            elif cmd == "status":
                show_status()
            elif cmd == "list":
                list_all()
            elif cmd == "gbp":
                city = input("Target city (or Enter for auto-rotation across 82 cities): ").strip()
                run_gbp_domination(city if city else None)
            elif cmd == "autopilot":
                run_full_autopilot()
            elif cmd == "discuss":
                topic = input("Boardroom topic (or Enter for default growth debate): ").strip()
                run_boardroom(topic or "Dominate local 1000 km GBP leads first, then scale turnkey & NRI/Luxembourg revenue.")
            elif cmd.startswith("scale "):
                parts = cmd.split()
                if len(parts) == 2 and parts[1] in AGENTS:
                    goal = input(f"Enter major workflow goal for Associate {parts[1]} ({AGENTS[parts[1]].name}): ").strip()
                    if goal:
                        AGENTS[parts[1]].auto_hire_and_run_workflow(goal)
                else:
                    print("Example: scale 33 (for GBP Director) or scale 41 (for Sales Director)")
            elif cmd.startswith("dept "):
                parts = cmd.split()
                if len(parts) == 2 and parts[1] in DEPARTMENTS:
                    goal = input(f"Goal for Department {parts[1]} ({DEPARTMENTS[parts[1]][0]}): ").strip()
                    if goal:
                        run_department(parts[1], goal)
                else:
                    print("Example: dept 5")
            elif cmd in AGENTS:
                task = input(f"Task for [{cmd}] {AGENTS[cmd].name}: ").strip()
                if task:
                    out = AGENTS[cmd].execute(task)
                    print(f"\n================ [{cmd}] OUTPUT ================\n{out}\n================================================")
            else:
                print("Invalid command. Type gbp, autopilot, discuss, scale 33, dept 5, 1-80, status, list, or q.")
        except KeyboardInterrupt:
            print("\nShutting down Zargar AI v6.1...")
            break


if __name__ == "__main__":
    main()
