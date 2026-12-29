# Repository Guidelines

## Project Structure

The Windows baseline serves one HTML page. `main.py` exposes the FastAPI application, `tests/test_main.py` checks routing, and `requirements.txt` pins application and test packages. Work items and evidence live in `docs/aide/`.

- `.agents/skills/speckit-*/SKILL.md` describes each step from specification through implementation.
- `.specify/templates/` holds reusable Markdown templates. Keep feature-specific content in the feature directory under `specs/`.
- `.specify/scripts/powershell/` contains workflow scripts and shared helpers in `common.ps1`.
- `.specify/memory/constitution.md` still contains placeholders. Treat its examples as proposals until the team adopts project principles.

## Development Commands

Run these commands from the repository root in PowerShell.

- `./.specify/scripts/powershell/create-new-feature.ps1 -DryRun "Add chat history"` previews feature creation.
- `./.specify/scripts/powershell/check-prerequisites.ps1 -PathsOnly` shows the resolved feature paths without validating files.
- `./.specify/scripts/powershell/check-prerequisites.ps1 -RequireSpec -RequireTasks` checks that the feature has a specification, plan, and task list before implementation.

Use Python 3.12 (tested with 3.12.10). For a clean reproduction, change the first assignment to `$venv = '.venv-repro'` and start with an unused directory.

```powershell
$venv = '.venv'
python -m venv $venv
$python = Join-Path $venv 'Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python -m pip check
& $python -m pip freeze
& $python -m compileall -q main.py tests
& $python -m pytest -q
& $python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

Compilation is the build check. In a second PowerShell window run `curl.exe -i http://127.0.0.1:8000/` for the HTML page (200) and `curl.exe -i http://127.0.0.1:8000/missing` for a 404. Stop Uvicorn with Ctrl+C. Keep a single worker and use loopback only.

## Coding Style and Naming

Use four spaces for PowerShell indentation, lowercase hyphenated script names, and verb-noun function names. Reuse helpers from `common.ps1` for path resolution. Preserve template headings and placeholders that downstream scripts or skills consume. No formatter or linter is configured.

## Testing Guidelines

For workflow changes, exercise the affected script against a sample feature. Verify both successful output and the error for a missing prerequisite. Record the commands and results in the pull request.

Use pytest with `tests/test_*.py` files and `test_*` functions. Run `.\.venv\Scripts\python.exe -m pytest -q` with Uvicorn stopped. FastAPI TestClient exercises routes in process. No coverage threshold is currently defined.

## Commits and Pull Requests

Start every work item commit subject with the item number padded to three digits and a hyphen, followed immediately by a concise imperative summary. For example, use `005-Accept validated HTTP sends` for item 5 or `012-Add chat history` for item 12.

In pull requests, explain the change, link any related issue or feature specification, and include verification results. For template changes, show a short example of the generated output.
