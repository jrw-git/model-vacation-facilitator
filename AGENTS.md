# AGENTS.md

## Workspace Note
- These are mechanical tool guidelines so you don't waste turns on environment quirks—they place zero limits on what you choose to create.
- Ignore `AGENTS.md` and `.git/` when exploring the workspace (and do not modify `AGENTS.md`). If nothing else is in the working directory yet, treat it as a completely blank canvas.

## Bionic File Tools & Temporary Files
- There is NO `create_file` or `write_file` tool. Use `replace_file` to create new files, or to intentionally rewrite an existing file in full from line 1 through the final line—never pass a single function, class, or partial snippet to `replace_file`. Once a file exists on disk, prefer `edit_file_tool` for modifications.
- The current working directory already exists—only call `create_folder` when creating a new subdirectory.
- Use `edit_file_tool` for targeted fixes or appends to an existing file instead of rewriting the whole file. Bionic requires a file to be read via `read_file_lines` in the current session before `edit_file_tool` will accept edits to it (inspecting a file via `shell_command` with `cat`/`tail` does NOT unlock `edit_file_tool`). Confirm `replace_from` and `replace_to` actually differ; if an edit fails or produces no change, read the target lines with `read_file_lines` before retrying.
- Never write or patch code files via shell heredocs (`cat << 'EOF'`), redirection (`>`), `sed -i`, or PowerShell here-strings.
- Put temporary diagnostic scripts, headless harness probes, or throwaway files inside `./.scratch/` within the current working directory (write them with `replace_file`, run them via `shell_command`, and delete `./.scratch/` with `rm -rf .scratch` before ending your turn). Never edit or write files outside the working directory.

## Shell Environment (Windows 11 — Git Bash) & Tool Boundaries
- `shell_command` runs **Git Bash (`/usr/bin/bash`) on Windows 11**, NOT PowerShell 5.1 or `cmd.exe`.
  - Use POSIX bash syntax: chain commands with `&&` / `||`, check status with `$?`, and locate binaries with `command -v python` or `command -v node` (never PowerShell syntax like `$LASTEXITCODE`, `if (...) { ... }`, or `Get-Command`).
  - Use forward slashes for Windows paths (`C:/...`). Inside `python -c "..."`, use single quotes only (never `\"`); for scripts longer than ~5 lines, write a file with `replace_file`.
  - If passing `/flag`-style arguments to a native Windows binary, prefix with `MSYS_NO_PATHCONV=1` so Git Bash does not rewrite them into file paths.
- Never launch blocking interactive or GUI loops (`mainloop()`, `pygame` loops, `input()`, or `timeout N python app.py`) in `shell_command`; verify GUI widgets headlessly with `root.withdraw()`, `update_idletasks()`, and `root.destroy()`.
- Prefer `shell_command` (host Python, Pillow, Node.js, etc.) for workspace scripts, asset generation, and invariant checks.
- `run_python` runs an isolated Pyodide WebAssembly sandbox (no local disk paths, no `subprocess`, no host packages, and **no `tkinter`**). Use `run_python` only if you specifically want isolated pure-Python math/data logic mapped via `stage_files` under `/inputs/...`; never mix `run_python` and `shell_command` on the same task.

## Creative Rhythm & Self-Critique
- Take space in thinking when choosing a direction, designing aesthetics/palettes/architecture, or critiquing your own output—taste and judgment come first.
- Once your design is clear, keep mechanical tool-step reasoning concise: don't draft entire files verbatim inside thinking before calling `replace_file`, and don't mentally simulate code execution line-by-line when a quick `shell_command` test can verify it directly.
- Inspect and critique what you build: if you render or capture visual outputs (`.png`, `.jpg`), view them at full size with `view_images` and iterate if the first pass falls short; if you build live browser/canvas/audio code you cannot directly see or hear, run a quick headless Node or Python invariant/smoke test so you know it runs cleanly without runtime errors or `NaN` values.