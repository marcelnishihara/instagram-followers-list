---
name: validate-browser-env
description: >-
  Audit and validate Antigravity CLI permissions, the Linux DevTools bridge,
  and WSL2-to-Windows networking before running /browser automation tasks.
---

# Skill: Browser Environment Validation (`/browser`)

## Purpose
Perform a fast, read-only, non-destructive check of the three layers required for Antigravity CLI (running inside WSL2) to control Google Chrome on Windows via `/browser`.

## When to Use
- Before starting a `/browser` automation batch (e.g., `instagram-cleanup`).
- After rebooting Windows, switching machines, or updating Chrome / WSL2.
- Whenever `/browser` fails with `Could not find DevToolsActivePort`.

## Execution Rules
1. **Read-Only:** Do not modify configuration files, restart WSL, or launch new browser instances.
2. **Avoid Slow Interop:** Do not invoke `powershell.exe` or `tasklist.exe`, and do not recursively scan `/mnt/c/Users/`. Access the known Windows user path directly or use native Linux commands.
3. **Sequential Audit:** Check each layer in order and report `OK`, `BLOCKED`, or `FAIL`.

## Audit Checklist (3 Layers)

### Layer 1: Antigravity CLI Settings
- **Target:** `~/.gemini/antigravity-cli/settings.json`
- **Check:** Attempt to read the file (if blocked by a system protection boundary, report `BLOCKED` without attempting to bypass it). When accessible, confirm valid JSON and check `permissions.allow` / `mcpServers`.

### Layer 2: Local DevTools Bridge (WSL2)
- **Target:** `~/.config/google-chrome/DevToolsActivePort`
- **Check:** Confirm the file exists and is non-empty; read line 1 (TCP port, typically `9222`) and line 2 (WebSocket path, e.g., `/devtools/browser`).

### Layer 3: Mirrored Networking & Active Port
- **Targets:** `/mnt/c/Users/<WINDOWS_USER>/.wslconfig` (or `wslinfo --networking-mode`) and `127.0.0.1:9222` / `[::1]:9222`
- **Check:**
  - Confirm `networkingMode=mirrored` is active.
  - Probe the debugging port with a short timeout:
    ```bash
    curl -i -s --max-time 2 http://127.0.0.1:9222/json/version || curl -i -s --max-time 2 http://[::1]:9222/json/version
    ```
  - **Pass criteria:** Either JSON containing `webSocketDebuggerUrl` (`--remote-debugging-port`) or an HTTP response from Chrome such as `HTTP/1.1 404 Not Found` (`chrome://inspect/#remote-debugging`). Fail only on timeout or `Connection refused`.

## Output Format
Report a concise summary:
- **[OK / BLOCKED / FAIL] Layer 1 (Antigravity Settings):** `<status>`
- **[OK / FAIL] Layer 2 (DevToolsActivePort):** `<port and path>`
- **[OK / FAIL] Layer 3 (Network & Windows Chrome):** `<mirrored status and port 9222 response>`
- **Final Diagnosis:** State whether `/browser` is ready or which layer needs adjustment.
