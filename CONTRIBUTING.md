# Contributing

Thanks for your interest in improving this repository. It documents a
reference architecture and the measured evidence behind it for self-hosted
AI inference, so contributions are expected to be precise and general
rather than numerous.

## Ground rules

1. **Run the quality gate first.** Every change must pass:

   ```sh
   ./scripts/check
   ```

   This runs the structural validators, example dry-run checks, the disclosure
   audit, and the negative-control tests. A change that breaks the gate will
   not be merged.

2. **Keep examples generic.** Example files use placeholders and example-only
   values by design. Never contribute real hostnames, personal filesystem
   paths, private network addresses, account identifiers, credentials, or
   production configuration values. The disclosure audit enforces the
   committed generic pattern set; maintainers may additionally run owner-local
   patterns (see `scripts/disclosure-audit.local.example.json`).

3. **No third-party code or models.** Engine source trees, model weights, and
   vendored binaries do not belong in this repository. Upstream projects are
   referenced by link with attribution.

4. **Metrics ship with their limitations.** Any performance figure must state
   its source, its verification level, and the limitation that bounds it.
   Historical single-host measurements are labeled as such. Do not contribute
   numbers that cannot be traced to a cited artifact.

5. **Distinguish authorship.** The inference engines discussed are third-party
   projects. Documentation must keep a clear line between upstream engine
   authors and the deployment/measurement/operations work documented here.

6. **CPU-only by default.** Anything that runs in CI or in `scripts/check`
   must work without a GPU, without network access, and without model
   downloads.

7. **One consumer per file.** New documents must name the reader question they
   answer. Content that exists only for volume will be declined.

## Pull requests

- Keep changes focused; separate cosmetic passes from behavioral ones.
- Update `CHANGELOG.md` under an `[Unreleased]` heading for user-visible changes.
- Update the affected documentation in the same change (terminology is
  consistent across the tree by design; see the glossary in
  `docs/architecture.md`).
- If you add or change an executable example, add or update its dry-run
  coverage and a negative control where practical.
- The `Dataset:` statistics marker in `README.md` is recomputed from the
  canonical CSVs by the quality gate (`research-counts`); update it in
  the same change as any dataset edit.

## Commit style

Imperative-mood subject lines, roughly 72 characters or fewer. Reference the
area of the tree in the subject when it helps (for example `docs: ...`,
`examples/systemd: ...`, `scripts: ...`).

## Publication status

This repository is public. Changes are proposed through pull requests
like any other public project; please do not fork-and-publish sanitized
copies of derived material without the owner's approval.