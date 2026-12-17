# Security policy

This repository documents infrastructure hardening patterns. It is not a
security product, and nothing here should be treated as a guaranteed security
boundary. The guidance is written for operators of self-hosted inference
infrastructure and assumes a single-administrator threat model unless stated
otherwise.

## Secret handling

- Never commit secrets. The repository ships environment-file *examples* only
  (`*.env` example files under `examples/`); real environment files are
  gitignored and belong outside version control.
- Serve inference endpoints on loopback interfaces by default. Publish an
  endpoint only with a deliberate decision, a documented exposure surface,
  and a documented authentication mechanism.
- Keep credentials in a dedicated secrets store or environment injection
  mechanism of your choice; the examples deliberately contain no credential
  values and no credential-handling code.
- Service units in `examples/systemd/` run as a dedicated unprivileged service
  user with `NoNewPrivileges`, a restrictive `UMask`, and sandboxing
  directives. Review the hardening assumptions in `examples/systemd/README.md`
  before adapting them to your engine (some engines require writable paths
  that the defaults deny).

## Disclosure audit: scope and limits

`scripts/disclosure-audit` scans the repository for identifiers that must not
be published: private hostnames and host-identifier patterns, personal
filesystem paths, private infrastructure addresses, account identifiers,
private email addresses, hardware UUIDs, credential-shaped strings, private
key material, and internal project or benchmark codenames. It checks tracked
file contents, file names, and in-tree generated artifacts.

What the audit does **not** detect:

- Semantic leaks: accurate descriptions of private infrastructure that avoid
  every pattern (for example, a paraphrased hostname or a topology described
  in prose). Remedy: human review of every derived artifact before publication.
- Content in gitignored files (by design — for example the owner-local
  audit configuration). Untracked-but-not-ignored files are scanned in
  git mode; publication workflows archive tracked content only, so
  review the archive member list.
- Binary blobs and opaque generated files whose text is not recoverable by
  pattern match. Remedy: regenerate from source under review; for charts and
  diagrams, re-audit rendered output, not only source labels.
- Email-shaped strings whose domain ends in a systemd unit-type segment
  (service, timer, socket, mount, target, slice, path, scope): these are
  suppressed as unit references (for example `lane-a@instance.service`),
  so a genuine address ending in such a segment (for example
  `ops@infra.path`) would be missed. Remedy: human review; add an
  owner-local canary pattern if your deployment uses such domains.
- Commit messages, branch names, and tags: `git push` publishes them and
  the audit never scans them. The current history is verified clean, but a
  future commit message containing a private identifier would ship
  unscanned. Remedy: review commit messages and branch names against the
  same pattern set (owner-local config recommended) before any push.
- Findings quality: the audit prints masked excerpts only. Credential-shaped
  matches are fully redacted in output; identifier matches show a short
  prefix plus length so you can locate them without echoing the value.

The committed pattern set is generic by design. Repository-specific patterns
belong in the optional gitignored local configuration
(`scripts/disclosure-audit.local.json`; see the shipped
`scripts/disclosure-audit.local.example.json` template). A clone without
that local file audits the generic patterns only, which is a stated
limitation of the audit.

Owner-authorized public attributions are expected to pass clean: the owner's
name and brand ("Austin Thorne", "Thorne Tech", "thornetech"), the intended
repository URL, and approved upstream project references.

## Audit configuration failures are hard errors

An empty, malformed, or syntactically invalid pattern configuration is a
hard error (exit code 2); the audit does not continue with reduced
coverage. The same applies to invalid regular expressions in any pattern
file.

## Reporting a vulnerability

Please do not open public issues for security-sensitive findings. Use the
repository's private vulnerability reporting (GitHub security advisories) when
it is enabled for the project; until then, contact the repository owner
through the owner's GitHub profile. Include: affected paths, the class of
problem, and reproduction steps that do not require secret values.