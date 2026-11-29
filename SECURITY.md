# Security policy

AspireMCP is an early local desktop automation tool. A compromised or misconfigured MCP client can send real input to Aspire, so only connect trusted MCP clients and review action requests before approving saves, exports, or machine-related operations.

## Scope and current protections

- The server uses stdio and does not open a network port or require an API token.
- It targets a running `Aspire.exe` process and sends visible UI input; it does not inject code or write process memory.
- A bounded UI responsiveness check is used before actions, including when Aspire is stopped in a debugger.
- No CNC machine output has been validated as safe. The project is not a substitute for operator review or machine-specific safety checks.

## Reporting a vulnerability

Please do not post credentials, personal data, or a weaponized exploit in a public issue. If GitHub private vulnerability reporting is enabled for the repository, use it. Otherwise, contact the repository maintainer privately through GitHub and include the affected version, impact, and minimal reproduction. Do not include proprietary Aspire files or customer job designs.
