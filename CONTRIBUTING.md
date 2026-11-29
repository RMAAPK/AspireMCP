# Contributing

Thanks for helping improve AspireMCP. It is an early Windows UI-control project; reliability and safety matter more than broad but unverified automation.

## Before opening a change

- Check existing issues and avoid duplicate work.
- Describe the Aspire version, Windows version, MCP host, display scaling, and a minimal reproduction.
- Do not include credentials, access tokens, private job files, customer designs, or proprietary Vectric assets in issues or pull requests.
- For UI automation changes, use a new disposable Aspire job. Do not test on a file that has unsaved user work.

## Development checks

The current server uses the Python standard library. Run:

```powershell
python -m py_compile server.py
```

Then launch it from an MCP host and verify `aspire_status`, `aspire_controls`, and `aspire_screenshot` before testing any input tool. Document the exact Aspire version and job settings used for a workflow test. Do not send machine-ready output to a physical CNC machine as a test.

## Design constraints

- Keep the MCP transport local stdio; do not add an unauthenticated network listener.
- Prefer visible, testable Windows UI operations and bounded waits.
- Do not add process-memory writes, code injection, binary patches, licensing circumvention, or reliance on undocumented proprietary internals.
- Treat save, overwrite, export, and machine-related actions as requiring explicit user confirmation.
- Aspire and Vectric names/logos belong to their respective owners; keep the project clearly independent and unofficial.

## Pull requests

Keep changes focused, explain their safety implications, update the README/roadmap, and include reproducible test steps. A feature is not complete until success and failure cases are described.
