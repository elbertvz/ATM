# ATM: Container-per-Job Architecture + Login Fix

## Context

The app currently processes audio/video jobs inside Flask background threads, using a `threading.Semaphore(2)` to limit concurrency. This blocks users from processing simultaneously and gives no real isolation. The owner also can't log in (forgot password, no SMTP configured for the reset flow).

**Goal:** Replace thread-based processing with Docker container-per-job (DooD), add a CLI password reset command, and switch the frontend from SSE log streaming to polling-based job status.

---

## Fix 1: Password Reset + Account Confirmation (Quick Win)

**Problem:** Forgot password + SMTP not configured → forgot-password flow is broken.

**Solution:** Add two Flask CLI commands that directly update the DB, no email needed.

**File:** [app.py](app.py)

```bash
# Usage inside the running container:
docker exec -it atm_web_app flask reset-password user@infinite.com
docker exec -it atm_web_app flask confirm-user user@infinite.com
```

**Implementation:** Add two `@app.cli.command` functions using `@click.argument` and `@click.password_option`. They query `User` by email, call `set_password()` / set `is_confirmed=True`, and commit.

---

## Fix 2: Container-per-Job Architecture

### How it works

```
User uploads file
    ↓
Flask saves file to uploads/{username}/
Flask creates Job (status='queued') in DB
Flask calls docker run → spawns worker container
    ↓
Worker container (isolated process):
  - reads Job + User from DB
  - runs FlaskAudioProcessor
  - updates Job.status → 'completed' or 'failed'
  - sends email if SMTP configured (silently skips if not)
  - container exits + auto-removed (--rm)
    ↓
User polls /api/job/<id>/status every 5s
    ↓
User downloads results from job history page
```

### Concurrency control

- `MAX_CONCURRENT_JOBS=3` (env var, default 3)
- Before spawning: check `Job.query.filter_by(status='processing').count()`
- If at limit: job stays `'queued'`; APScheduler picks it up every 30s (FIFO)
- Zombie detection: jobs stuck as `'processing'` for >2 hours → marked `'failed'`

---

## Files to Modify

### 1. [models.py](models.py)
- Add SQLAlchemy event listener for SQLite WAL mode + `PRAGMA busy_timeout=10000`
- Add new `Job` columns: `file_path` (str), `generate_minutes` (bool), `ollama_model` (str), `container_id` (str), change `status` default to `'queued'`

### 2. [app.py](app.py)

**Remove:**
- `processing_semaphore`, `MAX_CONCURRENT_PROCESSES`
- `user_log_queues`, `log_queues_lock`, `get_user_log_queue()`
- `process_in_background()` nested function + `thread.start()` call
- `/api/logs` SSE endpoint (`stream_logs()`)

**Add:**
- `launch_worker_container(job_id)` — calls `docker run --rm --detach --volumes-from {HOSTNAME}` using the `atm_web_app` image; passes mail env vars via `-e` flags
- `get_self_container_name()` — returns `os.getenv('HOSTNAME')` (Docker sets this to container ID)
- `schedule_pending_jobs()` — APScheduler task every 30s; picks oldest queued jobs up to available slots
- `cleanup_stale_jobs()` — APScheduler task every 1h; marks 2h+ processing jobs as failed
- `@api_bp.route('/job/<int:job_id>/status')` — polling endpoint returning job status JSON
- `flask reset-password <email>` CLI command
- `flask confirm-user <email>` CLI command

**Modify `/api/upload`:** Remove thread spawning; create Job with `status='queued'`, set `file_path`, call `launch_worker_container()` if under limit, return `job_id` in response JSON.

### 3. [worker_entrypoint.py](worker_entrypoint.py) ← NEW FILE
Standalone script; receives `job_id` as CLI arg:
1. Imports `app` from `app.py` (no `app.run()` — only uses `app.app_context()`)
2. Sets Job to `'processing'`
3. Loads User's `hf_token` and `ollama_token`
4. Calls `FlaskAudioProcessor.process_video()` or `process_audio()` depending on file extension
5. Optionally calls `generate_minutes_with_ollama()` from `core_logic.py`
6. Updates Job to `'completed'` with `result_files` JSON list
7. Calls `_send_completion_email()` (silently skips if SMTP not configured)
8. Exits code 0 on success, 1 on failure

### 4. [docker-compose.yml](docker-compose.yml)
```yaml
volumes:
  - /var/run/docker.sock:/var/run/docker.sock   # ADD: DooD
environment:
  - ATM_WORKER_IMAGE=atm_web_app               # ADD
  - MAX_CONCURRENT_JOBS=3                       # ADD
```

### 5. [Dockerfile](Dockerfile)
Add `docker.io` to the apt-get install block so the `docker` CLI is available inside the Flask container.

### 6. [static/js/app.js](static/js/app.js)
- Remove `startLogStream()` / SSE `EventSource` code
- Add `startJobPolling(jobId)` — `setInterval` every 5s calling `/api/job/<id>/status`
- Add `stopPolling()` called on completion/failure/reset
- Modify upload success handler to capture `data.job_id` and call `startJobPolling()`
- Add `loadResultsFromJob(jobData)` to populate result cards from polling response

### 7. [.env.example](.env.example)
Document new vars: `MAX_CONCURRENT_JOBS`, `ATM_WORKER_IMAGE`, `SECRET_KEY` (move from hardcoded)

---

## Key Risks / Notes

| Risk | Mitigation |
|------|-----------|
| Docker socket permissions on Linux | `group_add: ["999"]` in compose if needed |
| WAL creates extra DB files (`-wal`, `-shm`) | Delete all 3 together if ever resetting DB |
| Race condition on job pickup | Set `status='processing'` in DB *before* `docker run` call |
| Worker can't find updated code | Must `docker-compose build` after code changes |
| `SECRET_KEY` hardcoded | Move to env var so web + worker use same key |

---

## Implementation Order

1. `models.py` — WAL + new Job fields (backward compatible, nullable columns)
2. `worker_entrypoint.py` — Create and test locally
3. `app.py` — Remove SSE, add container launcher, CLI commands, polling endpoint, modify upload
4. `Dockerfile` + `docker-compose.yml` — Add socket mount + docker CLI
5. `static/js/app.js` — Replace SSE with polling
6. `.env.example` — Document new vars

---

## Verification

```bash
# 1. Rebuild image after changes
docker-compose build

# 2. Start app
docker-compose up -d

# 3. Test password reset (Fix 1)
docker exec -it atm_web_app flask reset-password user@infinite.com
docker exec -it atm_web_app flask confirm-user user@infinite.com

# 4. Log in and upload a test file → verify:
#    - Job appears in history with status='queued' then 'processing'
#    - A new container appears: docker ps (should show atm_web_app worker)
#    - Container exits after processing
#    - Job status changes to 'completed'
#    - Result files downloadable

# 5. Upload 4 files simultaneously → verify:
#    - Only MAX_CONCURRENT_JOBS containers run at once
#    - Remaining jobs stay 'queued' until slots free

# 6. Run existing tests
pytest tests/ -v
```
