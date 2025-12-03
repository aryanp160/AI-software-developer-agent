#!/usr/bin/env python3
# Extreme mode: Swarm JR (up to 4), QA parallel, retries/backoff, tight timeouts,
# dashboard (localhost:9000), CPU/RAM monitor, heartbeat, stall detection, auto-restart,
# file-writing from <FILE path="..."> blocks, Docker watchdog.
import subprocess, time, json, yaml, pathlib, sys, re, concurrent.futures, threading, queue, traceback, datetime
from collections import deque

# Optional deps
try:
    import psutil
except Exception:
    psutil = None
try:
    from flask import Flask, jsonify
except Exception:
    Flask = None

# Optional colored console
try:
    from colorama import init as colorama_init, Fore, Style
    colorama_init()
except Exception:
    class _D: RESET_ALL=""; BRIGHT=""; RED=""; GREEN=""; YELLOW=""; CYAN=""; MAGENTA=""; BLUE=""
    Fore = Style = _D()

ROOT = pathlib.Path(__file__).resolve().parent
cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
CLI_PS1 = cfg["gemini"]["cli"]
DEFAULT_MODEL = cfg["gemini"]["model"]
ROLE_MODELS = cfg["gemini"].get("role_models", {})
P = cfg["paths"]
MSGPATH = ROOT / P["messages"]
BACKLOG = ROOT / P["backlog"]
ARCH = ROOT / P["architecture"]
CODE = ROOT / P["code_dir"]
LOGS = ROOT / P["logs_dir"]
STATE = ROOT / P["state"]
SRS = ROOT / P["srs"]
LOOP_SECONDS = cfg.get("loop_seconds", 3)
JR_MAX = cfg.get("scaling",{}).get("jr_max",4)
QA_MAX = cfg.get("scaling",{}).get("qa_max",2)

FILE_BLOCK_RE = re.compile(r'<FILE\\s+path="([^"]+)">\\s*([\\s\\S]*?)\\s*</FILE>', re.MULTILINE)

METRICS = {
    "step_durations": {},
    "last_step": "startup",
    "uptime_start": time.time(),
    "cpu": 0.0,
    "ram": 0.0,
}
RECENT_LOG = deque(maxlen=300)
STEP_TIMEOUTS = {
    "docker_install": 300,
    "pm": 120, "architect": 120, "senior-dev": 180,
    "jr-dev": 200, "qa": 200, "devops": 180, "docs": 180
}
RETRY_BACKOFF = {k:5 for k in ["pm","architect","senior-dev","jr-dev","qa","devops","docs","docker_install"]}

def model_for(role): return ROLE_MODELS.get(role, DEFAULT_MODEL)

def cprint(level, msg):
    color = {
        "INFO": Fore.CYAN, "WARN": Fore.YELLOW, "ERROR": Fore.RED,
        "STEP": Fore.MAGENTA + Style.BRIGHT, "HEART": Fore.GREEN, "DOCKER": Fore.BLUE
    }.get(level, "")
    line = f"[{level}] {msg}"
    print(color + line + Style.RESET_ALL)
    append_msg(line)
    RECENT_LOG.append(line)

def record_duration(step, started_at):
    dur = round(time.time() - started_at, 2)
    METRICS["step_durations"].setdefault(step, []).append(dur)
    METRICS["last_step"] = f"{step}_done"
    return dur

HEARTBEAT_INTERVAL = 10
_last_heart = 0.0
def heartbeat():
    global _last_heart
    now = time.time()
    if now - _last_heart >= HEARTBEAT_INTERVAL:
        up = int(now - METRICS["uptime_start"])
        cprint("HEART", f"Alive. Last: {METRICS['last_step']} | uptime: {up}s | CPU:{METRICS['cpu']}% RAM:{METRICS['ram']}%")
        _last_heart = now

def update_system_stats():
    if psutil:
        try:
            METRICS["cpu"] = round(psutil.cpu_percent(interval=None), 1)
            METRICS["ram"] = round(psutil.virtual_memory().percent, 1)
        except Exception:
            pass

def detect_stall(step_name, started_at):
    timeout = STEP_TIMEOUTS.get(step_name, 180)
    elapsed = time.time() - started_at
    if elapsed > timeout:
        cprint("WARN", f"Stall on '{step_name}' ({int(elapsed)}s). Backing off & retrying.")
        back = RETRY_BACKOFF.get(step_name, 5)
        time.sleep(back)
        RETRY_BACKOFF[step_name] = min(back*2, 120)
        return True
    return False

def read(p):
    try: return pathlib.Path(p).read_text(encoding="utf-8")
    except Exception: return ""

def append_msg(line):
    MSGPATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MSGPATH, "a", encoding="utf-8") as f: f.write(line.strip()+"\\n")

def save_state(state): STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")

def load_state():
    if STATE.exists():
        try: return json.loads(STATE.read_text(encoding="utf-8"))
        except: pass
    s = {"pm":False,"arch":False,"senior":False,"jr_done":0,"qa_runs":0,"devops":False,"docs":False,"errors":[]}
    save_state(s); return s

def ensure_dirs():
    for p in [MSGPATH.parent, BACKLOG.parent, ARCH.parent, CODE, LOGS, STATE.parent]:
        p.mkdir(parents=True, exist_ok=True)

def write_files_from_output(output:str):
    count=0
    for path, content in FILE_BLOCK_RE.findall(output):
        target = ROOT / path.replace("\\\\","/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        cprint("INFO", f"wrote file: {target.relative_to(ROOT)}")
        count+=1
    return count

def run_cli(role:str, prompt_text:str, context_text:str, log_name:str, timeout=80, max_retries=2):
    model = model_for(role)
    stdin_payload = f"{prompt_text}\\n\\n=== INPUT ===\\n{context_text}\\n"
    attempt = 0
    while True:
        attempt += 1
        start = time.time()
        try:
            proc = subprocess.run(
                ["powershell.exe","-File",CLI_PS1,"-m",model],
                input=stdin_payload, text=True, capture_output=True, timeout=timeout
            )
            out = proc.stdout or ""
            err = proc.stderr or ""
        except subprocess.TimeoutExpired:
            out, err = "", f"Timeout after {timeout}s"
        # Log
        logf = LOGS / log_name
        with open(logf,"a",encoding="utf-8") as f:
            if out: f.write(out)
            if err: f.write("\\n[stderr]\\n"+err+"\\n")
        files = write_files_from_output(out)
        dur = record_duration(role, start)
        cprint("INFO", f"{role} finished in {dur}s (attempt {attempt}) files={files}")
        # Retry on probable failure
        if "Timeout" in err or not out.strip():
            if attempt <= max_retries:
                back = RETRY_BACKOFF.get(role, 5)
                cprint("WARN", f"{role} timeout/empty. Retry in {back}s…")
                time.sleep(back)
                RETRY_BACKOFF[role] = min(back*2, 120)
                continue
        return out, err, files

def docker_check_and_install():
    # quick check
    try:
        if subprocess.run(["docker","version"], capture_output=True, text=True).returncode == 0:
            METRICS["last_step"] = "docker_ok"; return True
    except FileNotFoundError:
        pass
    cprint("DOCKER","Docker not detected. Trying winget install…")
    METRICS["last_step"] = "docker_install"
    started = time.time()
    try:
        proc = subprocess.Popen(
            ["winget","install","-e","--id","Docker.DockerDesktop",
             "--accept-package-agreements","--accept-source-agreements"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
    except Exception as e:
        cprint("WARN", f"winget launch failed: {e}")
        return False
    last_note = 0
    while True:
        heartbeat(); update_system_stats()
        if time.time() - last_note > 20:
            cprint("DOCKER", f"Install running… {int(time.time()-started)}s")
            last_note = time.time()
        if proc.poll() is not None:
            cprint("DOCKER", f"Installer exited {proc.returncode}. Verifying…")
            break
        if detect_stall("docker_install", started):
            cprint("WARN","Docker install appears stalled; will keep waiting in background.")
        time.sleep(5)
    try:
        if subprocess.run(["docker","version"], capture_output=True, text=True).returncode == 0:
            cprint("DOCKER","Docker ready.")
            METRICS["last_step"]="docker_ok"; return True
    except FileNotFoundError:
        pass
    cprint("WARN","Docker still not available. Launch Docker Desktop once if needed.")
    return False

def seed_min_backend_if_empty():
    if any(CODE.iterdir()):
        return

    files = {
        "workspace/code/backend/main.py": (
            """from fastapi import FastAPI

app = FastAPI()

@app.get('/health')
def health():
    return {'status': 'ok'}
"""
        ),

        "workspace/code/backend/requirements.txt": (
            """fastapi
uvicorn
sqlalchemy
"""
        ),

        "workspace/code/Dockerfile": (
            """FROM python:3.11-slim
WORKDIR /app
COPY backend /app/backend
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
EXPOSE 8000
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
"""
        ),

        "workspace/code/docker-compose.yml": (
            """version: "3.8"
services:
  api:
    build: .
    ports:
      - "8000:8000"
"""
        ),

        "workspace/code/README_RUN.md": (
            """docker compose up --build
"""
        )
    }

    for rel, content in files.items():
        t = ROOT / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_text(content, encoding="utf-8")

    cprint("INFO", "Seeded minimal backend to unblock.")


def start_dashboard():
    if not Flask:
        cprint("WARN","Flask not installed; dashboard disabled. pip install flask")
        return
    app = Flask(__name__)

    @app.get("/api/metrics")
    def api_metrics():
        return jsonify({
            "metrics": METRICS,
            "state": json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {},
            "recent": list(RECENT_LOG)
        })

    @app.get("/")
    def index():
        html = """
<!DOCTYPE html><html><head><meta charset='utf-8'><title>AI Team — Extreme</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
body{font-family:system-ui,Segoe UI,Roboto;background:#0b1020;color:#e6eefc;margin:16px}
.card{background:#151b2e;border-radius:12px;padding:16px;margin-bottom:16px}
h1{margin:0 0 12px 0}
pre{white-space:pre-wrap;max-height:300px;overflow:auto;background:#0f1430;padding:12px;border-radius:8px}
.badge{display:inline-block;padding:4px 8px;border-radius:999px;background:#22315b;margin-right:8px}
</style></head><body>
<h1>AI Team — Extreme Mode</h1>
<div class="card"><span class="badge" id="lastStep"></span>
<span class="badge" id="cpu"></span><span class="badge" id="ram"></span></div>
<canvas id="chart" height="120"></canvas>
<div class="card"><h3>Recent log</h3><pre id="log"></pre></div>
<script>
let chart; async function refresh(){
  const r = await fetch('/api/metrics'); const j = await r.json();
  document.getElementById('lastStep').textContent = "Last: " + j.metrics.last_step;
  document.getElementById('cpu').textContent = "CPU " + j.metrics.cpu + "%";
  document.getElementById('ram').textContent = "RAM " + j.metrics.ram + "%";
  document.getElementById('log').textContent = j.recent.join("\\n");
  const ds = []; const labels = [];
  for (const [k,v] of Object.entries(j.metrics.step_durations)){ labels.push(k); ds.push(v.slice(-1)[0] || 0); }
  const data = {labels, datasets:[{label:'Last run (s)', data:ds}]};
  if(!chart){ chart = new Chart(document.getElementById('chart'), {type:'bar', data}); }
  else { chart.data = data; chart.update(); }
}
setInterval(refresh, 2000); refresh();
</script></body></html>"""
        return html

    cprint("INFO","Dashboard on http://localhost:9000")
    app.run(host="127.0.0.1", port=9000, debug=False, use_reloader=False)

def launch_dashboard_async():
    t = threading.Thread(target=start_dashboard, daemon=True); t.start()

def main():
    ensure_dirs()
    if not MSGPATH.exists():
        MSGPATH.write_text("[SYSTEM] Init. Extreme mode.\n", encoding="utf-8")
    launch_dashboard_async()
    cprint("INFO","Supervisor EXTREME online.")
    state = load_state()

    docker_check_and_install()
    seed_min_backend_if_empty()

    while True:
        try:
            update_system_stats(); heartbeat()

            # PM
            if not state["pm"]:
                cprint("STEP","PM starting…"); started=time.time()
                out,err,_ = run_cli("pm", read(ROOT/"agents/pm/prompt.txt"), read(SRS), "pm.txt", timeout=90, max_retries=2)
                try:
                    data = json.loads(out)
                    if not BACKLOG.exists():
                        BACKLOG.write_text(json.dumps(data, indent=2), encoding="utf-8")
                        state["pm"]=True; cprint("STEP","PM done.")
                    else:
                        cprint("WARN","backlog.json already exists; ignoring duplicate PM output.")
                except Exception:
                    cprint("WARN","PM non-JSON; see logs/pm.txt")
                detect_stall("pm", started); save_state(state)

            # Architect
            if state["pm"] and not state["arch"]:
                cprint("STEP","Architect starting…"); started=time.time()
                out,err,_ = run_cli("architect", read(ROOT/"agents/architect/prompt.txt"), read(BACKLOG), "architect.txt", timeout=90, max_retries=2)
                try:
                    data = json.loads(out)
                    if not ARCH.exists():
                        ARCH.write_text(json.dumps(data, indent=2), encoding="utf-8")
                        state["arch"]=True; cprint("STEP","Architect done.")
                    else:
                        cprint("WARN","architecture.json exists; ignoring duplicate.")
                except Exception:
                    cprint("WARN","Architect non-JSON; see logs/architect.txt")
                detect_stall("architect", started); save_state(state)

            # Senior
            if state["arch"] and not state["senior"]:
                cprint("STEP","Senior starting…"); started=time.time()
                out,err,_ = run_cli("senior-dev", read(ROOT/"agents/senior-dev/prompt.txt"), read(MSGPATH), "senior-dev.txt", timeout=120, max_retries=2)
                state["senior"]=True; cprint("STEP","Senior done.")
                detect_stall("senior-dev", started); save_state(state)

            # JR swarm up to 4
            if state["senior"] and state["jr_done"] < JR_MAX:
                to_spawn = JR_MAX - state["jr_done"]
                cprint("STEP", f"JR-DEV swarm starting x{to_spawn}…"); started=time.time()
                with concurrent.futures.ThreadPoolExecutor(max_workers=to_spawn) as ex:
                    futs = [ex.submit(run_cli,"jr-dev", read(ROOT/"agents/jr-dev/prompt.txt"), read(MSGPATH), f"jr-dev-{i+1}.txt", timeout=90, max_retries=2) for i in range(to_spawn)]
                    for fut in futs: fut.result()
                state["jr_done"] = JR_MAX; cprint("STEP","JR swarm done.")
                detect_stall("jr-dev", started); save_state(state)

            # QA parallel (2)
            if state["jr_done"] >= JR_MAX and state["qa_runs"] < QA_MAX:
                to_spawn = QA_MAX - state["qa_runs"]
                cprint("STEP", f"QA starting x{to_spawn}…"); started=time.time()
                with concurrent.futures.ThreadPoolExecutor(max_workers=to_spawn) as ex:
                    futs = [ex.submit(run_cli,"qa", read(ROOT/"agents/qa/prompt.txt"), read(MSGPATH), f"qa-{i+1}.txt", timeout=90, max_retries=1) for i in range(to_spawn)]
                    for fut in futs: fut.result()
                state["qa_runs"] = QA_MAX; cprint("STEP","QA done.")
                detect_stall("qa", started); save_state(state)

            # DevOps
            if state["qa_runs"] >= QA_MAX and not state["devops"]:
                cprint("STEP","DevOps starting…"); started=time.time()
                run_cli("devops", read(ROOT/"agents/devops/prompt.txt"), read(MSGPATH), "devops.txt", timeout=120, max_retries=2)
                state["devops"]=True; cprint("STEP","DevOps done.")
                detect_stall("devops", started); save_state(state)

            # Docs
            if state["devops"] and not state["docs"]:
                cprint("STEP","Docs starting…"); started=time.time()
                run_cli("docs", read(ROOT/"agents/docs/prompt.txt"), read(MSGPATH), "docs.txt", timeout=90, max_retries=1)
                state["docs"]=True; cprint("STEP","Docs done.")
                detect_stall("docs", started); save_state(state)

            time.sleep(LOOP_SECONDS)
        except KeyboardInterrupt:
            cprint("INFO","Shutdown by user. State saved."); save_state(state); break
        except Exception as e:
            cprint("ERROR", f"{e}\\n{traceback.format_exc()}"); save_state(state); time.sleep(LOOP_SECONDS)

if __name__ == "__main__":
    main()
