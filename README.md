
# 🌌 **AI Team — One-File v3 (Extreme Mode)**

### ⚙️ Fully Autonomous Multi-Agent Software Engineer

**PM → Architect → Senior → JR Swarm → QA → DevOps → Docs — all automated from ONE file.**

<p align="center">
  <img src="https://img.shields.io/badge/AI%20Agents-Autonomous-8A2BE2?style=for-the-badge">
  <img src="https://img.shields.io/badge/Parallel%20Execution-Enabled-1E90FF?style=for-the-badge">
  <img src="https://img.shields.io/badge/Dashboard-Live%20Metrics-32CD32?style=for-the-badge">
  <img src="https://img.shields.io/badge/Docker-AutoInstall-orange?style=for-the-badge">
</p>

---

## 🚀 **Quick Start**

Install required Python libs:

```bash
pip install flask psutil colorama
```

Run the entire AI team:

```powershell
python .\agent.py
```

Live logs (auto-updating):

```powershell
Get-Content .\workspace\messages.txt -Wait
```

Dashboard opens at:
👉 **[http://localhost:9000](http://localhost:9000)**

---

# 🧠 **What This System Does**

### **It builds an entire FastAPI backend automatically:**

* Reads your SRS
* Generates the backlog
* Designs architecture
* Writes all code
* Creates models, endpoints, DB
* Writes tests
* Builds Docker container
* Documents API
* Generates README/API docs
* Fixes errors
* Retries & parallelizes
* Tracks progress
* Restarts intelligently
* Shows a **LIVE dashboard**

All from **ONE file (`agent.py`)**.

---

# 🧩 **Tech Stack**

* **Gemini 2.x CLI** (multimodal LLM agents)
* **FastAPI** (project output)
* **Python Supervisor** (orchestration)
* **Flask** (dashboard)
* **psutil** (CPU/RAM telemetry)
* **ThreadPoolExecutor** (parallel JR-dev & QA)
* **Docker + docker-compose**
* **Colorama** (colored CLI)

---

# 🎯 **Agent Roles**

| Role                        | Description                                          |
| --------------------------- | ---------------------------------------------------- |
| 🧠 **PM**                   | Reads SRS, generates backlog.json                    |
| 🏗 **Architect**            | Defines stack, routes, models, folder plan           |
| 👨‍💻 **Senior Dev**        | Bootstraps project, ensures architecture correctness |
| 👩‍💻 **JR Dev Swarm (x4)** | Implements endpoints, DB, logic in parallel          |
| 🧪 **QA (x2)**              | Writes pytest tests & bug reports                    |
| ⚙️ **DevOps**               | Creates Dockerfile, docker-compose, CI               |
| 📝 **Docs**                 | Generates README.md + API docs                       |
| 👀 **Observer**             | Warns on missing output or stalls                    |

---

# 📊 **Dashboard Preview**

### Shows:

* **Live CPU / RAM usage**
* **Uptime**
* **Current step**
* **Step duration chart (avg + last)**
* **Recent logs (auto-scroll)**
* **Progress bar**
* **State-based completion %**

Access at:

👉 **[http://localhost:9000](http://localhost:9000)**

---

# 🔥 **Features (Extreme Mode)**

### ✅ Parallel Execution

* JR-dev swarm: **up to 4 workers**
* QA: **2 parallel testers**

### 🔁 Auto-Retry & Backoff

* Tight timeouts
* Retries with exponential backoff
* Stall detector
* Agent hashing (no duplicate spam)

### 🐋 Docker Watchdog

* Detects Docker
* Auto-installs via `winget` if missing
* Non-spammy logging
* Ensures container builds and runs

### 🧠 Persistent Memory

Stops? Reboots?
Your progress remains.

Stored in:

```
workspace/state.json
```

### 💾 File Writing via

```
<FILE path="..."> ... </FILE>
```

All agents write directly into the project workspace.

---

# 📁 **Project Structure**

```
ai-team-onefile-v3-extreme/
│
├── agent.py                ← RUN THIS (one-file supervisor)
├── config.yaml
├── README.md
│
├── agents/                 ← Prompts for each agent
│   ├── pm/prompt.txt
│   ├── architect/prompt.txt
│   ├── senior-dev/prompt.txt
│   ├── jr-dev/prompt.txt
│   ├── qa/prompt.txt
│   ├── devops/prompt.txt
│   ├── docs/prompt.txt
│   └── observer/prompt.txt
│
└── workspace/
    ├── messages.txt        ← live logs
    ├── output/
    │   ├── backlog.json
    │   └── architecture.json
    │
    ├── code/               ← the generated project
    │   ├── backend/
    │   ├── tests/
    │   ├── Dockerfile
    │   └── docker-compose.yml
    │
    ├── logs/               ← per-agent stdout/stderr
    ├── state.json          ← persistent progress
    └── srs/spec.md         ← system requirements
```

---

# 📡 **Monitoring**

### Live Logs

```powershell
Get-Content .\workspace\messages.txt -Wait
```

### Dashboard

👉 [http://localhost:9000](http://localhost:9000)

---

# ⚡ **Configuration**

Edit `config.yaml`:

```yaml
gemini:
  cli: C:\Users\ASUS\AppData\Roaming\npm\gemini.ps1
  model: gemini-2.5-pro

scaling:
  jr_max: 4
  qa_max: 2

loop_seconds: 3
```

---

# 🧪 Example Console Output

```
[STEP] PM starting…
[INFO] pm finished in 9.4s files=1
[STEP] Architect starting…
[INFO] architect finished in 12.1s files=1
[STEP] Senior starting…
[INFO] senior-dev finished in 8.3s files=4
[STEP] JR-DEV swarm starting x4…
[INFO] jr-dev finished in 6.4s
[STEP] QA starting x2…
[STEP] DevOps starting…
[STEP] Docs starting…
[HEART] Alive. Last: docs_done | uptime: 215s | CPU: 12% RAM: 34%
```

---

# 🧩 FAQ

### ❓ What do I run?

Required:

```bash
python .\agent.py
```

### ❓ Can I pause/stop & resume later?

Yes — state is saved automatically.

### ❓ Will it overwrite my files?

Never.
Agents only write files inside:

```
workspace/code/
```

---

# 🧱 Credits

Built by **Aryan Pathak**
Designed for **autonomous backend generation**
Powered by **Gemini 2.0 / 2.5**

