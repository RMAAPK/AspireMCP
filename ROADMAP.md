# Roadmap

AspireMCP is an early, Windows-only project. This roadmap describes intended work, not delivery dates or guarantees. Priorities may change as compatibility and safety are tested.

## Done: native-control foundation

- [x] MCP stdio server with process discovery and 8 basic tools.
- [x] Visible-window screenshots, native control enumeration, mouse/keyboard input, and scrolling.
- [x] Bounded responsiveness probe to avoid sending input while Aspire is paused in a debugger.
- [x] Verified disposable workflow on Aspire 9.5: create a job, draw a rectangle, create and preview a profile toolpath.

## Next: robustness and observability

- [ ] Add automated protocol/smoke tests and structured error coverage.
- [ ] Improve selectors for Aspire's custom panels, dialogs, DPI scaling, and multiple windows.
- [ ] Detect job state, active units, material size/thickness, selected vectors, and toolpath state without relying only on screenshots.
- [ ] Add bounded waits for dialogs, calculations, and preview completion.

## Workflow coverage

- [ ] Parameterized job setup with unit and size validation.
- [ ] Vector creation and editing workflows (rectangle, circle, line, text, transforms, selection).
- [ ] Tool selection and validated profile, pocket, drilling, V-carve, and other toolpath workflows.
- [ ] Toolpath preview/simulation and structured reporting of warnings/errors.
- [ ] File open/save/export workflows with explicit confirmation before overwrites or machine-ready output.

## Distribution and compatibility

- [ ] Test a documented Aspire-version matrix and fail clearly on unsupported versions.
- [ ] Add packaging/one-click setup and a client-specific MCP configuration guide.
- [ ] Add security and release checklists before any public release.

## Safety gates

- Never send a toolpath to a physical machine as part of unattended tests.
- Require explicit user approval before saving over files, exporting machine code, or taking other irreversible actions.
- Validate units, material, cutter, cut depth, safe Z, and post-processor before presenting a toolpath as ready to machine.
- Do not bypass licensing, DRM, or access controls; do not include Aspire binaries or Vectric proprietary assets in this repository.
