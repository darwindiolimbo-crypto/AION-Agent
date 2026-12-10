# AION OpenCode on GitHub-hosted runners

AION does not require an Ubuntu VPS, a persistent server, SSH credentials, or a self-hosted runner for repository code repairs.

## Execution model

1. Open **Actions → AION OpenCode Repair (GitHub-hosted runner) → Run workflow**.
2. Supply the numeric active Roblox task ID assigned to `aion_developer_repair`.
3. Describe the exact defect, evidence, expected behavior, and requested repair.
4. Keep the model on the configured Google/Gemini provider.
5. GitHub starts a fresh `ubuntu-latest` hosted runner, checks out `main`, installs OpenCode, and runs the bounded repair.
6. OpenCode may read and edit only the approved source/configuration/documentation/workflow paths. Task state, runtime/user data, secrets, credentials, production assets, and historical records remain protected.
7. OpenCode cannot stage, commit, push, deploy, publish, or trigger workflows. The trusted workflow wrapper checks the patch and, when there are allowed source changes, commits them to `main` and dispatches the task-scoped cloud worker.
8. A repair receipt is retained as a workflow artifact for 30 days.

## Permissions and safety

- No SSH key is generated or stored; there is no remote server to connect to.
- The hosted runner is temporary and is destroyed when the job ends. It is not a permanent interactive server.
- Gemini remains the reasoning provider. OpenCode is the code-editing executor.
- The wrapper uses the repository's configured `GEMINI_API_KEY` or `GOOGLE_API_KEY` Actions secret. Never place API keys in workflow inputs or source files.
- Tests and smoke tests are not run by this repair workflow.
- Work stays on `main`; no feature branches or worktrees are created.

## Limits

This provides a temporary cloud computer for repository work. It does not create a persistent Ubuntu VPS, an always-on SSH endpoint, or a permanent Workplace service. Video rendering and other long-running media jobs must use their own appropriately configured GitHub Actions workflows and available runner limits.
