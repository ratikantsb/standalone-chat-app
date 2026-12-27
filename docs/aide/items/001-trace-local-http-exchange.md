# Item 001: Trace a local HTTP exchange

## Description

[Queue 001](../queue/queue-001.md#item-001-trace-a-local-http-exchange) opens [Stage 1](../roadmap.md#stage-1--polling-between-two-browsers) with a disposable static file. Use two browser profiles to trace requests to one Windows process. Then sketch how the proposed shared room would work. FastAPI setup begins in item 002. Sending, polling and room state are outside this experiment.

## Acceptance criteria

- [x] Record predictions before running the server. Who initiates a send and each read? What will each browser observe after shutdown?
- [x] Capture a successful GET and a missing file GET in each profile. Match method, path and status to the server console and describe each response body.
- [x] Show that a fresh request from each profile after shutdown fails without an HTTP status. Explain how this differs from a missing file using the recorded evidence.
- [x] Draw both clients, the TCP connections over IP loopback, the listening address and port, and the HTTP request and response directions. Label the observed file server separately from the proposed room. Identify which process would own room state and how browser B would learn of a send by A.
- [x] Link dated evidence, the learner's explanation, review feedback and the resulting decision below. Record gaps and repeat any failed checks.

## Dependencies

No earlier item is required. Follow the [mentoring cycle](../vision.md#15-development-and-mentoring-philosophy). Check familiarity with URLs, ports, processes and the browser Network panel using a familiar Django request.

## Implementation steps

1. Link this item in [Stage 1 progress](../progress.md#stage-1--polling-between-two-browsers). Record predictions and compare opening a file directly with requesting it over HTTP. Which boundaries can each demonstrate?
2. Agree on the learner's exercise before giving a worked example. Have the learner draw a first draft and choose how to distinguish a missing resource from an unreachable process.
3. Prepare the temporary file and run the checks below. Review the learner's trace against the console before offering corrections.
4. Revise the drawing for the proposed room. Ask what would change if B stopped requesting updates while A kept sending. Record the trade-off between periodic reads and waiting for a manual refresh.
5. Repeat the checks after restarting the server. Stop it and remove only the disposable file and its empty directory.

## Testing prerequisites

### Required services

The only service is Python 3.12.10's standard-library HTTP server on IPv4 loopback TCP port 8000. The launch command below starts it. No Docker image, database, external API or queue is needed.

### Environment configuration

Use native Windows PowerShell, Python on PATH and two separate browser profiles with developer tools. Port 8000 must be free. No custom environment variables, secrets or configuration files are required. Run from the repository root in one shell. Keep the generated folder outside the repository.

```powershell
python --version
$traceDir = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$traceFile = Join-Path $traceDir.FullName 'trace.txt'
Set-Content -LiteralPath $traceFile -Value 'hello loopback' -Encoding ascii -NoNewline
Get-ChildItem -LiteralPath $traceDir.FullName
Get-Content -LiteralPath $traceFile
```

### Launch

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory $traceDir.FullName
```

If binding fails, check port availability before retrying. Confirm the console reports 127.0.0.1 and port 8000.

## Testing strategy

Use the Network panel and console as independent records. In both profiles open developer tools before navigation, disable caching and preserve the log. Inspect document requests, ignoring incidental favicon traffic. Record the method, URL, remote address if available, status or error, and body for each attempt. Use distinct query strings to identify the clients.

### Manual validation checklist

- [x] Build succeeds (N/A for the standard-library exercise).
- [x] Tests pass (manual checks below, no pytest suite yet).
- [x] Data verified. The setup commands list only `trace.txt` and print `hello loopback`.
- [x] Services started and application runs. Execute the launch command above and confirm the listener.
- [x] Health check passes. Open `http://127.0.0.1:8000/trace.txt?client=A` in A and change A to B in B. Check the responses against the table.
- [x] Feature verified. Repeat in both profiles with `missing.txt` in place of `trace.txt`. Compare all four requests with the console.
- [x] Press Ctrl+C in PowerShell. Request the original URLs with `&trial=stopped` appended. Record the errors. Restart, repeat both live checks with fresh query strings, then stop again.
- [x] After saving evidence, run `Remove-Item -LiteralPath $traceFile` followed by `[System.IO.Directory]::Delete($traceDir.FullName)` in the same shell.

### Expected outcomes

Consult after recording predictions.

| Request in each profile | Network panel | Server console |
| --- | --- | --- |
| Live GET /trace.txt | 200 OK and exactly `hello loopback` | Matching GET and 200 |
| Live GET /missing.txt | 404 and a file error page | Matching GET and 404 |
| Fresh GET after stop | Connection failure, no HTTP response | No new request |
| Restart | Both live results repeat | Matching entries resume |

## Project-specific adaptations

The static file doubles as the health probe. Browser traces and console entries replace build and framework checks for this item. Record synthetic observations only. Keep predictions separate from results.

## Validation Results

- [x] Service started: Python HTTP server on 127.0.0.1:8000
- [x] Application started successfully
- [x] Database tables verified: N/A
- [x] Seed data verified: N/A
- [x] API endpoints verified: N/A, static file checks above
- [x] Screenshots captured: N/A, no UI changes

| Evidence | Dated notes or link |
| --- | --- |
| Prior knowledge, predictions and agreed exercise | 27 December 2026 · Before launch, the learner chose the Network tab and predicted 404 for a missing file and connection errors for both clients after shutdown, possibly connection refused. Direct access reads disk. HTTP asks a server. A and B initiate their own requests and the server holds the proposed message. |
| Windows, Python and browser versions, observations and retries | 27 December 2026 · Windows PowerShell, Python 3.12.10. Successfully bound and released 127.0.0.1:8000. Windows build 26300, Chrome 159.0.8154.113. See trace below. |
| Diagram and independent explanation | 27 December 2026 · Independent verbal account of request ownership and server state. The learner traced both clients through the server with no direct A-to-B connection. See the mentor sketch below. Layer roles reviewed with hints. |
| Debugging attempt, review and changed assumption | 27 December 2026 · Independent diagnosis confirmed. A 404 requires an HTTP response. Refusal occurs before HTTP. Independent trade-off answer. B sees retained messages on the next manual refresh. Less frequent requests reduce traffic and server work, but the view can stay stale indefinitely and requires user action. |

Rate each learning outcome as pending, with hints or independent. Revisit gaps before dependent work.

### Browser trace, 27 December 2026

Two isolated headless Chrome profiles with caching disabled. Each URL used `?client=A` or `?client=B` plus `&trial=live`, `&trial=stopped` or `&trial=restart`. Both profiles gave identical results.

| GET path | Live | Stopped | Restart |
| --- | --- | --- | --- |
| /trace.txt | 200, `hello loopback` | `net::ERR_CONNECTION_REFUSED`, no HTTP status | 200, same text |
| /missing.txt | 404, HTML reporting File not found | Untested | 404, same error page |

All eight HTTP responses matched Python's method, path, client, trial and status at 127.0.0.1:8000. Neither stopped request reached Python. Excluded favicon requests. Server stopped and both temporary directories removed.

### Mentor sketch based on the learner's explanation

Review on 27 December 2026. Each browser uses TCP/IP in both directions. IP routes packets to the loopback address 127.0.0.1 on this machine. TCP connects each client to port 8000 and provides a reliable, ordered byte stream. HTTP defines the requests and responses carried by that stream. The arrows show the request and its reply.

```text
Observed
A -- GET --> Python file server 127.0.0.1:8000 -- 200 or 404 --> A
B -- GET --> same file server                  -- 200 or 404 --> B

Proposed, separate experiment
A -- send --> room process 127.0.0.1:8000 -- acknowledgement --> A
B -- poll --> same process, shared memory -- messages -------> B
```

## Decisions & Trade-offs

27 December 2026 - Keep polling as the Stage 1 baseline because B needs automatic updates. Measure idle request volume and delivery delay before choosing an interval. Manual refresh remains useful for demonstrating stale state.

27 December 2026 · The first sandboxed Chrome launch failed during GPU initialization. Retried outside the sandbox with GPU acceleration disabled. Used Chrome DevTools Protocol network events and process termination to automate the Network panel and Ctrl+C checks. This verified fresh connections after shutdown. It did not test interactive DevTools use or graceful shutdown.

27 December 2026 · Checked port availability with a temporary socket so the learner can predict the results before the first HTTP request. The check leaves the port free and does not guarantee availability at launch.

## Completion reminder

Update [progress.md](../progress.md) for item 001 (📋 → 🚧 → ✅). Mark it in progress when the exercise starts and complete when the criteria are met. Link dated results and keep Stage 1 open for the remaining queue items.
