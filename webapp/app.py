import json
import os
import sqlite3
import subprocess
import threading
import uuid
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from flask import Flask, jsonify, request, send_file

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "reports"
DB_PATH = DATA_DIR / "automation.db"
DATA_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, static_folder="static", template_folder="static")
run_lock = threading.Lock()
scheduler = BackgroundScheduler()


def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with db() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS suites (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                test_ids TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS runs (
                id TEXT PRIMARY KEY,
                suite_name TEXT NOT NULL,
                test_ids TEXT NOT NULL,
                browser_mode TEXT NOT NULL DEFAULT 'headless',
                status TEXT NOT NULL,
                started_at TEXT,
                finished_at TEXT,
                passed INTEGER DEFAULT 0,
                failed INTEGER DEFAULT 0,
                skipped INTEGER DEFAULT 0,
                duration REAL DEFAULT 0,
                html_report TEXT,
                junit_report TEXT,
                output TEXT
            );
            CREATE TABLE IF NOT EXISTS schedules (
                id TEXT PRIMARY KEY,
                suite_id TEXT NOT NULL,
                cron TEXT NOT NULL DEFAULT '',
                schedule_type TEXT NOT NULL DEFAULT 'recurring',
                run_at TEXT,
                enabled INTEGER NOT NULL DEFAULT 1,
                last_run_at TEXT,
                next_run_at TEXT,
                created_at TEXT NOT NULL
            );
        """)
        run_columns = {row[1] for row in connection.execute("PRAGMA table_info(runs)")}
        if "browser_mode" not in run_columns:
            connection.execute("ALTER TABLE runs ADD COLUMN browser_mode TEXT NOT NULL DEFAULT 'headless'")
        schedule_columns = {row[1] for row in connection.execute("PRAGMA table_info(schedules)")}
        if "schedule_type" not in schedule_columns:
            connection.execute("ALTER TABLE schedules ADD COLUMN schedule_type TEXT NOT NULL DEFAULT 'recurring'")
        if "run_at" not in schedule_columns:
            connection.execute("ALTER TABLE schedules ADD COLUMN run_at TEXT")
        if "browser_mode" not in schedule_columns:
            connection.execute("ALTER TABLE schedules ADD COLUMN browser_mode TEXT NOT NULL DEFAULT 'headless'")


def utc_now():
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def discover_tests():
    command = [".venv/bin/python", "-m", "pytest", "--collect-only", "-q", "tests"]
    result = subprocess.run(command, cwd=BASE_DIR, capture_output=True, text=True)
    tests = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if "::" in line and not line.startswith(("=", "collected")):
            node_id = line
            if node_id.startswith("tests/"):
                tests.append({
                    "id": node_id,
                    "file": node_id.split("::", 1)[0],
                    "name": node_id.split("::", 1)[1],
                    "type": "UI",
                })
    return tests


def parse_junit(path):
    if not path.exists():
        return {"passed": 0, "failed": 0, "skipped": 0, "duration": 0}
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    suites = [root] if root.tag.endswith("testsuite") else list(root.findall("testsuite"))
    passed = failed = skipped = 0
    duration = 0.0
    for suite in suites:
        passed += int(suite.attrib.get("tests", 0)) - int(suite.attrib.get("failures", 0)) - int(suite.attrib.get("errors", 0)) - int(suite.attrib.get("skipped", 0))
        failed += int(suite.attrib.get("failures", 0)) + int(suite.attrib.get("errors", 0))
        skipped += int(suite.attrib.get("skipped", 0))
        duration += float(suite.attrib.get("time", 0))
    return {"passed": passed, "failed": failed, "skipped": skipped, "duration": round(duration, 2)}


def execute_run(run_id, test_ids, browser_mode="headless"):
    if not run_lock.acquire(blocking=False):
        return
    try:
        run_dir = DATA_DIR / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        html_report = run_dir / "report.html"
        junit_report = run_dir / "results.xml"

        with db() as connection:
            connection.execute("UPDATE runs SET status=?, started_at=? WHERE id=?", ("running", utc_now(), run_id))

        args = [
            str(BASE_DIR / ".venv/bin/python"), "-m", "pytest", "-v",
            *test_ids,
            "--junitxml=" + str(junit_report),
            "--html=" + str(html_report),
            "--self-contained-html",
        ]
        environment = os.environ.copy()
        environment["PLAYWRIGHT_HEADLESS"] = "true" if browser_mode == "headless" else "false"
        result = subprocess.run(args, cwd=BASE_DIR, capture_output=True, text=True, env=environment)
        stats = parse_junit(junit_report)
        status = "passed" if result.returncode == 0 else "failed"

        with db() as connection:
            connection.execute("""
                UPDATE runs SET status=?, finished_at=?, passed=?, failed=?, skipped=?, duration=?,
                    html_report=?, junit_report=?, output=? WHERE id=?
            """, (
                status,
                utc_now(),
                stats["passed"],
                stats["failed"],
                stats["skipped"],
                stats["duration"],
                str(html_report),
                str(junit_report),
                (result.stdout + "\n" + result.stderr)[-20000:],
                run_id,
            ))
    finally:
        run_lock.release()


def create_run(suite_name, test_ids, browser_mode="headless"):
    run_id = "run-" + uuid.uuid4().hex[:10]
    with db() as connection:
        connection.execute("""
            INSERT INTO runs (id, suite_name, test_ids, browser_mode, status, started_at)
            VALUES (?, ?, ?, ?, 'queued', ?)
        """, (run_id, suite_name, json.dumps(test_ids), browser_mode, utc_now()))
    thread = threading.Thread(target=execute_run, args=(run_id, test_ids, browser_mode), daemon=True)
    thread.start()
    return run_id


@app.route("/")
def index():
    return send_file(str(Path(__file__).parent / "static" / "index.html"))


@app.route("/api/tests")
def api_tests():
    return jsonify(discover_tests())


@app.route("/api/suites", methods=["GET", "POST"])
def api_suites():
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        name = payload.get("name", "").strip()
        test_ids = payload.get("test_ids", [])
        if not name:
            return jsonify({"error": "Suite name is required"}), 400
        suite_id = "suite-" + uuid.uuid4().hex[:8]
        now = utc_now()
        with db() as connection:
            connection.execute("""
                INSERT INTO suites (id, name, description, test_ids, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (suite_id, name, payload.get("description", ""), json.dumps(test_ids), now, now))
        return jsonify({"id": suite_id}), 201

    with db() as connection:
        rows = connection.execute("SELECT * FROM suites ORDER BY updated_at DESC").fetchall()
    suites = []
    for row in rows:
        suites.append({
            "id": row["id"], "name": row["name"], "description": row["description"],
            "test_ids": json.loads(row["test_ids"]), "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        })
    return jsonify(suites)


@app.route("/api/suites/<suite_id>", methods=["GET", "PUT", "DELETE"])
def api_suite(suite_id):
    if request.method == "DELETE":
        with db() as connection:
            connection.execute("DELETE FROM suites WHERE id=?", (suite_id,))
            connection.execute("DELETE FROM schedules WHERE suite_id=?", (suite_id,))
        return jsonify({"ok": True})

    with db() as connection:
        row = connection.execute("SELECT * FROM suites WHERE id=?", (suite_id,)).fetchone()
    if not row:
        return jsonify({"error": "Suite not found"}), 404

    if request.method == "PUT":
        payload = request.get_json(silent=True) or {}
        with db() as connection:
            connection.execute("""
                UPDATE suites SET name=?, description=?, test_ids=?, updated_at=? WHERE id=?
            """, (
                payload.get("name", row["name"]), payload.get("description", row["description"]),
                json.dumps(payload.get("test_ids", json.loads(row["test_ids"]))), utc_now(), suite_id,
            ))
        return jsonify({"ok": True})

    return jsonify({
        "id": row["id"], "name": row["name"], "description": row["description"],
        "test_ids": json.loads(row["test_ids"]), "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    })


@app.route("/api/runs", methods=["GET", "POST"])
def api_runs():
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        test_ids = payload.get("test_ids") or []
        if not test_ids:
            return jsonify({"error": "Select at least one test"}), 400
        suite_name = payload.get("suite_name", "Ad hoc run")
        browser_mode = payload.get("browser_mode", "headless")
        if browser_mode not in ("headless", "headed"):
            return jsonify({"error": "browser_mode must be headless or headed"}), 400
        return jsonify({"id": create_run(suite_name, test_ids, browser_mode)}), 202

    with db() as connection:
        rows = connection.execute("SELECT * FROM runs ORDER BY started_at DESC").fetchall()
    return jsonify([dict(row) | {"test_ids": json.loads(row["test_ids"])} for row in rows])


@app.route("/api/runs/<run_id>")
def api_run(run_id):
    with db() as connection:
        row = connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        return jsonify({"error": "Run not found"}), 404
    data = dict(row)
    data["test_ids"] = json.loads(row["test_ids"])
    return jsonify(data)


@app.route("/api/runs/<run_id>/report")
def run_report(run_id):
    with db() as connection:
        row = connection.execute("SELECT html_report FROM runs WHERE id=?", (run_id,)).fetchone()
    if not row or not row["html_report"]:
        return jsonify({"error": "Report not ready"}), 404
    path = Path(row["html_report"])
    if not path.exists():
        return jsonify({"error": "Report file missing"}), 404
    return send_file(path)


@app.route("/api/suites/<suite_id>/run", methods=["POST"])
def run_suite(suite_id):
    with db() as connection:
        row = connection.execute("SELECT * FROM suites WHERE id=?", (suite_id,)).fetchone()
    if not row:
        return jsonify({"error": "Suite not found"}), 404
    test_ids = json.loads(row["test_ids"])
    if not test_ids:
        return jsonify({"error": "Suite has no tests"}), 400
    browser_mode = (request.get_json(silent=True) or {}).get("browser_mode", "headless")
    if browser_mode not in ("headless", "headed"):
        return jsonify({"error": "browser_mode must be headless or headed"}), 400
    return jsonify({"id": create_run(row["name"], test_ids, browser_mode)}), 202


@app.route("/api/schedules", methods=["GET", "POST"])
def api_schedules():
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        suite_id = payload.get("suite_id")
        schedule_type = payload.get("schedule_type", "recurring")
        browser_mode = payload.get("browser_mode", "headless")
        if browser_mode not in ("headless", "headed"):
            return jsonify({"error": "Browser mode must be headless or headed"}), 400
        cron = payload.get("cron", "0 2 * * *")
        run_at = payload.get("run_at")
        try:
            if schedule_type == "once":
                if not run_at:
                    return jsonify({"error": "Select a date and time"}), 400
                run_datetime = datetime.fromisoformat(run_at)
                if run_datetime <= datetime.now():
                    return jsonify({"error": "The run date and time must be in the future"}), 400
                trigger = DateTrigger(run_date=run_datetime)
            else:
                schedule_type = "recurring"
                trigger = CronTrigger.from_crontab(cron)
        except Exception:
            return jsonify({"error": "Invalid schedule date or time"}), 400
        schedule_id = "schedule-" + uuid.uuid4().hex[:8]
        now = utc_now()
        with db() as connection:
            row = connection.execute("SELECT name FROM suites WHERE id=?", (suite_id,)).fetchone()
        if not row:
            return jsonify({"error": "Suite not found"}), 404
        with db() as connection:
            connection.execute("""
                INSERT INTO schedules (id, suite_id, cron, schedule_type, run_at, browser_mode, enabled, next_run_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
            """, (schedule_id, suite_id, cron if schedule_type == "recurring" else "", schedule_type, run_at if schedule_type == "once" else None, browser_mode, utc_now(), now))
        job = scheduler.add_job(run_scheduled_suite, args=[suite_id, schedule_id, browser_mode], trigger=trigger, id=schedule_id, replace_existing=True)
        with db() as connection:
            connection.execute("UPDATE schedules SET next_run_at=? WHERE id=?", (job.next_run_time.isoformat() if job.next_run_time else None, schedule_id))
        return jsonify({"id": schedule_id}), 201

    with db() as connection:
        rows = connection.execute("""
            SELECT s.*, u.name AS suite_name
            FROM schedules s LEFT JOIN suites u ON u.id=s.suite_id
            ORDER BY s.created_at DESC
        """).fetchall()
    return jsonify([dict(row) for row in rows])


@app.route("/api/schedules/<schedule_id>", methods=["PUT", "PATCH", "DELETE"])
def api_schedule(schedule_id):
    if request.method == "DELETE":
        if scheduler.get_job(schedule_id):
            scheduler.remove_job(schedule_id)
        with db() as connection:
            connection.execute("DELETE FROM schedules WHERE id=?", (schedule_id,))
        return jsonify({"ok": True})

    payload = request.get_json(silent=True) or {}
    if any(key in payload for key in ("schedule_type", "suite_id", "cron", "run_at")):
        schedule_type = payload.get("schedule_type", "recurring")
        suite_id = payload.get("suite_id")
        browser_mode = payload.get("browser_mode", "headless")
        if browser_mode not in ("headless", "headed"):
            return jsonify({"error": "Browser mode must be headless or headed"}), 400
        cron = payload.get("cron", "0 2 * * *")
        run_at = payload.get("run_at")
        try:
            if schedule_type == "once":
                if not run_at:
                    return jsonify({"error": "Select a date and time"}), 400
                run_datetime = datetime.fromisoformat(run_at)
                if run_datetime <= datetime.now():
                    return jsonify({"error": "The run date and time must be in the future"}), 400
                trigger = DateTrigger(run_date=run_datetime)
            else:
                schedule_type = "recurring"
                trigger = CronTrigger.from_crontab(cron)
        except Exception:
            return jsonify({"error": "Invalid schedule date or time"}), 400
        with db() as connection:
            connection.execute("""
                UPDATE schedules SET suite_id=?, cron=?, schedule_type=?, run_at=?, browser_mode=?, enabled=1 WHERE id=?
            """, (suite_id, cron if schedule_type == "recurring" else "", schedule_type, run_at if schedule_type == "once" else None, browser_mode, schedule_id))
        if scheduler.get_job(schedule_id):
            scheduler.remove_job(schedule_id)
        job = scheduler.add_job(run_scheduled_suite, args=[suite_id, schedule_id, browser_mode], trigger=trigger, id=schedule_id, replace_existing=True)
        with db() as connection:
            connection.execute("UPDATE schedules SET next_run_at=? WHERE id=?", (job.next_run_time.isoformat() if job.next_run_time else None, schedule_id))
        return jsonify({"ok": True})

    enabled = bool(payload.get("enabled", True))
    with db() as connection:
        connection.execute("UPDATE schedules SET enabled=? WHERE id=?", (int(enabled), schedule_id))
    job = scheduler.get_job(schedule_id)
    if job:
        if enabled:
            job.resume()
        else:
            job.pause()
    return jsonify({"ok": True})


def run_scheduled_suite(suite_id, schedule_id=None, browser_mode="headless"):
    with db() as connection:
        row = connection.execute("SELECT * FROM suites WHERE id=?", (suite_id,)).fetchone()
    if not row:
        return
    test_ids = json.loads(row["test_ids"])
    if test_ids:
        create_run(row["name"], test_ids, browser_mode)
        if schedule_id:
            with db() as connection:
                schedule = connection.execute("SELECT schedule_type FROM schedules WHERE id=?", (schedule_id,)).fetchone()
            if schedule and schedule["schedule_type"] == "once":
                if scheduler.get_job(schedule_id):
                    scheduler.remove_job(schedule_id)
                with db() as connection:
                    connection.execute("DELETE FROM schedules WHERE id=?", (schedule_id,))


def restore_schedules():
    with db() as connection:
        rows = connection.execute("SELECT id, suite_id, cron, schedule_type, run_at, browser_mode, enabled FROM schedules").fetchall()
    for row in rows:
        if row["schedule_type"] == "once" and row["run_at"]:
            try:
                run_datetime = datetime.fromisoformat(row["run_at"])
            except Exception:
                run_datetime = None
            if run_datetime and run_datetime <= datetime.now():
                with db() as connection:
                    connection.execute("DELETE FROM schedules WHERE id=?", (row["id"],))
                continue
        try:
            job = scheduler.add_job(
                run_scheduled_suite,
                args=[row["suite_id"], row["id"], row["browser_mode"]],
                trigger=(DateTrigger(run_date=datetime.fromisoformat(row["run_at"])) if row["schedule_type"] == "once" else CronTrigger.from_crontab(row["cron"])),
                id=row["id"],
                replace_existing=True,
            )
            if not row["enabled"]:
                job.pause()
        except Exception:
            continue


init_db()
if not scheduler.running:
    scheduler.start()
restore_schedules()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True, use_reloader=False)
