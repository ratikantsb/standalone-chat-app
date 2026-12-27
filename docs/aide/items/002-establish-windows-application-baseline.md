# Item 002: Establish the Windows application baseline

## Description

Follow [queue 001](../queue/queue-001.md#item-002-establish-the-windows-application-baseline) to replace the disposable file server from [item 001](001-trace-local-http-exchange.md) with a reproducible FastAPI application. Serve one HTML page from one Uvicorn process on Windows. Leave the message contract, room storage, polling and browser scripting for later items.

## Acceptance criteria

- [x] A fresh Python 3.12 virtual environment installs from a committed `requirements.txt` with exact compatible versions of FastAPI, Uvicorn, pytest, HTTPX and their runtime and test dependencies. No global installs are needed.
- [x] One Uvicorn worker serves `main:app` on `127.0.0.1:8000` without reload. The root page displays “Standalone Chat” and a missing route returns 404.
- [x] Two pytest tests using FastAPI's TestClient cover the root status, HTML content type and heading, and the missing route status. Both pass with Uvicorn stopped.
- [x] A second new environment reproduces package versions, tests and live HTTP results using only the documented instructions.
- [x] Update [AGENTS.md](../../../AGENTS.md) with the actual layout, Windows setup, build check, launch, shutdown, pytest command and naming convention. Remove obsolete statements about missing application code and commands.
- [x] Record the learner's explanation of which process would own an in-memory room, what happens on restart and what would change with two workers.

## Dependencies

[Item 001](001-trace-local-http-exchange.md) established the difference between an HTTP 404 and a refused connection. Use the [Stage 1 roadmap](../roadmap.md#stage-1--polling-between-two-browsers) and [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy).

## Implementation steps

1. Check familiarity with Django views, test clients and virtual environments. Before coding, predict which tests can run with the listener stopped. Compare the previous static server with an application route. Agree on a learner-owned exercise such as writing the missing-route test. Review the attempt before offering a solution.
2. Create an isolated environment. Install and verify compatible packages, then capture exact pins from that environment. Exclude virtual environments, bytecode and pytest caches from Git.
3. Add `main.py` with a FastAPI instance named `app` and a minimal HTML response at `GET /`. Add `tests/test_main.py` with descriptive `test_*` functions.
4. Run the automated checks and live probes below. Stop the server and diagnose the difference between a failed connection and a missing route.
5. Update AGENTS.md and reproduce the documented workflow in a fresh environment. Record versions, observed results, unsuccessful attempts and decisions here.

## Testing prerequisites

### Required services

Only the local Uvicorn process is needed for live checks. Use the exact Uvicorn version pinned in `requirements.txt` during implementation and record it below. The launch command binds TCP port 8000 on IPv4 loopback. No Docker image, database, broker, external API or separate service is required.

### Environment configuration

Use native Windows PowerShell from the repository root, Python 3.12 with pip and venv (item 001 used 3.12.10), a browser and access to the pinned packages through an index or local cache. Leave port 8000 free for live checks. No secrets, environment variables, activation script or local configuration files are needed.

Once implementation supplies the pinned file, use an unused environment path.

```powershell
python --version
$venv = '.venv'
python -m venv $venv
$python = Join-Path $venv 'Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python -m pip check
& $python -m pip freeze
& $python -m compileall -q main.py tests
& $python -m pytest -q
```

### Launch and shutdown

```powershell
& $python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

Leave this terminal open during live checks. Press Ctrl+C to stop it.

## Testing strategy

Use in-process tests for routing and response content. Use real HTTP requests to check the listener and repeat item 001's failure diagnosis. In a second PowerShell window run these probes while the server is running.

```powershell
curl.exe -i http://127.0.0.1:8000/
curl.exe -i http://127.0.0.1:8000/missing
Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object LocalAddress, OwningProcess
```

### Expected outcomes

| Check | Expected evidence |
| --- | --- |
| Dependency and build checks | No broken requirements, compilation exits successfully |
| pytest | Both route tests pass without a listener |
| GET / | 200 OK, text/html content type, visible Standalone Chat heading |
| GET /missing | 404 Not Found from the running application |
| Listener | Application PID listens only on 127.0.0.1 at port 8000 |
| After shutdown | Fresh curl request fails to connect without an HTTP status. pytest still passes |

### Manual validation checklist

- [x] Build succeeds. Run the setup block through compilation and inspect the installed pins.
- [x] Tests pass with `& $python -m pytest -q` before launch.
- [x] Services started. Run the Uvicorn launch command above and check the listener address and PID.
- [x] Application runs. Open `http://127.0.0.1:8000/` and capture the rendered page.
- [x] Feature verified. Run both curl probes and compare their statuses with the access log.
- [x] Data verified. Confirm the returned HTML includes the heading and compare `pip freeze` with the pinned file. No persistent data is created.
- [x] Health check passes. The root URL returns 200 and displays Standalone Chat.
- [x] Stop Uvicorn, repeat the root probe and rerun pytest. Explain the differing outcomes.
- [x] Repeat setup with `$venv = '.venv-repro'` in place of the first assignment, using a new directory. Compare versions and repeat the tests, launch, live checks and shutdown. Verify generated files stay out of Git.

## Project-specific adaptations

Compilation and import through pytest serve as the build check for this Python application. The root page serves as the health probe. Add the learner's prediction, debugging attempt and two-worker explanation to the evidence below. Rate each outcome as pending, with hints or independent.

## Validation Results

- [x] Service started: Uvicorn 0.58.0 on 127.0.0.1:8000, PIDs 12732 and 9912 in successive runs
- [x] Application started successfully
- [x] Database tables verified: N/A
- [x] Seed data verified: N/A
- [x] API endpoints verified: GET / and GET /missing
- [x] Screenshots captured: [Chrome page capture](002-home.png)
- [x] Clean environment reproduced: 27 December 2026, Windows build 26300, Python 3.12.10. Both environments matched all 23 pins. Compilation and pip check succeeded. Each pytest run reported 2 passed, 1 warning before launch and after shutdown.
- [x] Learning reviewed: See the dated review below.

## Decisions & Trade-offs

27 December 2026 · The learner knows Django views and virtual environments and has less experience with test clients. They independently predicted that TestClient works with Uvicorn stopped and chose the missing-route test. Unlike the file lookup in item 001, the root request now selects a Python handler, similar to a Django view. Inline HTML keeps the single static page independent of template tooling.

## Completion reminder

Update [progress.md](../progress.md#stage-1--polling-between-two-browsers) for item 002 only (📋 → 🚧 → ✅). Mark it in progress at execution, then link dated evidence and mark it complete once the acceptance criteria are met. Keep Stage 1 open.


## Review and evidence

27 December 2026. Both runs served HTML with the expected heading. Uvicorn access logs matched curl for GET / (200) and GET /missing (404). The listening PID matched the server PID on loopback only. Automated checks used netstat and terminated each server process tree. Curl then failed with exit code 7. Interactive Ctrl+C was not tested.

- Independent prediction and restart reasoning. TestClient can call the application without a live listener. A worker's list disappears on restart.
- Missing-route test with hints. The learner's GET and 404 assertion passed. Their additional JSON check expected a custom message, while the unregistered route returned `{"detail":"Not Found"}`. Keep the status assertion because this item specifies no error schema.
- Worker ownership with a follow-up prompt. The learner explained that each process owns its own list and identified the resulting stateful behavior. Worker 2 cannot read worker 1's append. Retain one worker for the temporary room. Revisit shared storage before scaling.
- The sandbox blocked package downloads and stalled Windows asyncio during internal socket creation. Retried on native Windows outside the sandbox. No application workaround was needed.
- The pinned HTTPX 0.29.0 works with Starlette 1.11.2, which warns that its HTTPX integration is deprecated. Keep the specified client for this baseline and evaluate the suggested httpx2 migration before upgrading Starlette.
