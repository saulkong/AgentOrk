# Security Policy

## Supported versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security-sensitive reports.

1. Email the maintainers (add your contact in the repository settings or use GitHub **Private vulnerability reporting** if enabled).
2. Include steps to reproduce, impact, and affected versions.
3. Allow reasonable time to patch before public disclosure.

We will acknowledge receipt within a few business days and coordinate a fix and release when appropriate.

## Scope notes

- AgentOrk runs **user-configured shell commands** from workflow YAML. Treat workflow files and agent commands as trusted input, or run runs in isolated environments.
- HTTP API can be protected with `AGENTORK_API_KEY`; do not expose `agentork serve` to the public internet without authentication.
