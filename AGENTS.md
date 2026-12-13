# Repository Guidelines

## Project Structure

This repository contains the Spec Kit setup for a standalone chat app. Application source, tests, and assets have yet to be added.

- `.agents/skills/speckit-*/SKILL.md` describes each step from specification through implementation.
- `.specify/templates/` holds reusable Markdown templates. Keep feature-specific content in the feature directory under `specs/`.
- `.specify/scripts/powershell/` contains workflow scripts and shared helpers in `common.ps1`.
- `.specify/memory/constitution.md` still contains placeholders. Treat its examples as proposals until the team adopts project principles.

## Development Commands

Run these commands from the repository root in PowerShell.

- `./.specify/scripts/powershell/create-new-feature.ps1 -DryRun "Add chat history"` previews feature creation.
- `./.specify/scripts/powershell/check-prerequisites.ps1 -PathsOnly` shows the resolved feature paths without validating files.
- `./.specify/scripts/powershell/check-prerequisites.ps1 -RequireSpec -RequireTasks` checks that the feature has a specification, plan, and task list before implementation.

No application build or local launch command exists yet. Document both here when adding the application.

## Coding Style and Naming

Use four spaces for PowerShell indentation, lowercase hyphenated script names, and verb-noun function names. Reuse helpers from `common.ps1` for path resolution. Preserve template headings and placeholders that downstream scripts or skills consume. No formatter or linter is configured.

## Testing Guidelines

For workflow changes, exercise the affected script against a sample feature. Verify both successful output and the error for a missing prerequisite. Record the commands and results in the pull request. When introducing application tests, document the framework, test naming convention, and run command. No coverage threshold is currently defined.

## Commits and Pull Requests

The sole commit uses an imperative subject beginning with “Initialize.” Follow that style with a concise summary such as `Add chat history specification`. In pull requests, explain the change, link any related issue or feature specification, and include verification results. For template changes, show a short example of the generated output.