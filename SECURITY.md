# Security Policy

`main` is the only supported branch.

Please **do not** open a public issue for a security hole. Report it privately to the repository owner, with the affected file, the steps to reproduce
it and what an attacker could do. There is no fixed answer time: this is a small project.

No secrets are committed here. `settings.env`, `certs/` and `state/` are ignored by git; the `security` workflow scans the full history on every push.
