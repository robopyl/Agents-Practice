# Environment

| Item | Value | Source |
|---|---|---|
| Operating system | Windows, Windows PowerShell 5.1 | terminal banner |
| Coding agent | Antigravity CLI 1.5.25 | `agy --version` |
| Account and quota | Personal Google account, "Antigravity Starter Quota" | `agy` start screen |
| Model | Gemini 4 Hydrogen (High) | `agy` start screen and status bar |
| Agent mode | Auto: "edits & safe commands auto-approved" (default) | `agy` start screen |
| Local Python | 3.14.0 | agent's step 0 check (`python --version`) |
| pytest | 9.2.0, installed by us | `requirements-dev.txt`, agent's step 1 check |
| Docker | 29.10.1; Docker Desktop not running on 2026-12-12 at 22:00 | agent's step 0 check (`docker --version`, `docker info`) |
| Agent sandbox | No network; no write access to `.git`; no access to `~/.docker/config.json` | agent's step 0 and step 1 command results |
