# AspireMCP — Native Control for Vectric Aspire

**Status:** Public alpha / community review. AspireMCP is an independent, community project for controlling a running Vectric Aspire desktop session through its native Windows UI. It is not an official Vectric product and is not affiliated with or endorsed by Vectric Ltd.

The goal is to let an MCP-compatible assistant inspect Aspire and operate complete workflows—drawing, editing, creating and previewing toolpaths, and eventually exporting—without relying on Lua gadgets. This repository is the initial control layer, not yet a guarantee of complete or production-ready coverage.

## Design

AspireMCP is a Windows-only MCP server using **stdio transport**. It finds a running `Aspire.exe`, reads its visible window/control state, captures the visible Aspire window, and sends native mouse and keyboard input. The MCP client starts the server as a child process; no network listener, API token, Aspire plugin, or third-party Python package is required.

The server does **not** write process memory, inject code, load a DLL into Aspire, patch the executable, or depend on Aspire's Lua gadget interface. Aspire's own UI remains the control surface. Because Aspire uses custom UI controls, screenshots and coordinate-based interaction are supported alongside native control inspection.

## Verified development workflow

Tested on Windows 11 with Aspire 9.514:

1. Inspected the running Aspire process and captured the visible UI.
2. Opened a new 100 × 100 mm job.
3. Drew a centered 10 × 10 mm rectangle.
4. Created and previewed `Profile 1` with a 1 mm cut depth and the default 0.25-inch end mill.

The test document is disposable and was not saved or exported. This verifies one end-to-end path; it does not imply that every Aspire operation has been mapped or validated.

## Requirements

- Windows 10 or 11, 64-bit.
- Python 3.10 or newer.
- Vectric Aspire installed and running in the same interactive desktop session.
- An MCP host that supports stdio servers.

The server uses only the Python standard library.

## Install and configure

1. Clone the repository and keep Aspire open in the same Windows session as the MCP host.

```powershell
git clone https://github.com/RMAAPK/AspireMCP.git
cd AspireMCP
```

2. Add AspireMCP to the MCP host's configuration. Example:

```json
{
  "mcpServers": {
    "aspiremcp": {
      "command": "python",
      "args": ["C:\\Users\\YOUR_USER\\Desktop\\AspireMCP\\server.py"]
    }
  }
}
```

Replace `YOUR_USER` and the path as needed, then restart/reload the MCP host. If `python` is not on `PATH`, set `command` to the full path of `python.exe`. `run_server.bat` is also provided for hosts that launch Windows batch files through `cmd.exe`.

The server is intended to be launched by the MCP host. It reads JSON-RPC messages from standard input and writes protocol responses to standard output; diagnostic output is kept off the protocol stream.

## MCP tools

| Tool | Purpose |
| --- | --- |
| `aspire_status` | Find Aspire processes and visible top-level windows; reports whether the UI thread responds. |
| `aspire_controls` | Inspect native child-window handles, control IDs, captions, visibility, and bounds. |
| `aspire_screenshot` | Capture the visible desktop region occupied by Aspire as a PNG image. |
| `aspire_click` | Click the Aspire window using screenshot-relative pixel coordinates. |
| `aspire_click_control` | Click a uniquely matched native control using its control ID and optional exact text/class filters. |
| `aspire_scroll` | Send mouse-wheel input at screenshot-relative coordinates. |
| `aspire_type_text` | Type Unicode text into the currently focused Aspire control. |
| `aspire_press_keys` | Send a key or shortcut, such as `CTRL+N`, `TAB`, `ESC`, or `CTRL+SHIFT+S`. |

For multiple Aspire instances, pass the desired `pid` to the tools. Inspect `aspire_status`, then use `aspire_screenshot` and `aspire_controls` before acting. Click/scroll coordinates use the PNG's **actual pixel dimensions** and its top-left corner as `(0, 0)`; an MCP client's preview may scale the image. Screenshots are taken from the visible desktop, so an overlapping window can obscure the capture.

## Safety and limitations

- Click, scroll, text, and key tools send real UI input and can modify the active job. Use a disposable copy for experiments.
- AspireMCP does not automatically save, overwrite, export, choose a post-processor, or send a job to a CNC machine. Review toolpaths and simulation in Aspire; verify units, material, tool, cut depth, machine limits, and post-processor before any physical machining.
- The generic UI tools can still reach destructive commands if instructed to do so. An MCP agent should obtain explicit user approval before saving over files, exporting, or initiating machine-related actions.
- GUI actions first perform a bounded responsiveness check. If Aspire is paused at an x64dbg breakpoint or otherwise unresponsive, the server returns an error rather than waiting indefinitely. Resume Aspire before retrying.
- Aspire 9.5 custom controls and layout/DPI differences can make selectors or coordinates version- and screen-dependent. The current tools are a control substrate; semantic, parameterized actions and regression tests are planned.
- No Aspire binaries, Vectric assets, proprietary source, or reverse-engineered internal addresses are included in this repository.
- Use Aspire only under a valid license and follow Vectric's terms. The MIT license below covers only original AspireMCP code; it does not grant rights to Aspire, Vectric materials, or Vectric trademarks.

## Development and smoke check

From the repository root:

```powershell
python -m py_compile server.py
```

For an end-to-end check, start the MCP host with AspireMCP configured, call `aspire_status`, and capture a screenshot before sending any input. Test drawing/toolpath flows only in a new, unsaved job until the workflow has been verified.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for the planned milestones. The next priorities are reliable semantic selectors, explicit validation/confirmation for state-changing actions, repeatable tests on disposable jobs, and broader Aspire-version coverage.

## License

AspireMCP is licensed under the MIT License. See [LICENSE](LICENSE). Aspire and Vectric are trademarks of their respective owners; this project is independent and unofficial.
