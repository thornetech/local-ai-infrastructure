# Docker UI-layer example

One minimal, optional container: a chat UI in front of your serving lanes.
This is a **reference configuration**, deliberately small. Serving itself is
NOT containerized here — the reference architecture runs serving as hardened
systemd units (`../systemd/`). That asymmetry is a decision, not an
oversight:

- Serving lanes need GPU pinning, dedicated service users, mount
  dependencies, bounded restarts, and sandboxing — all first-class systemd
  features on a single host.
- The UI is stateless apart from its own database; a container with a named
  volume is the simplest correct packaging for it.

If your deployment is fully containerized, the same compose file pattern
applies — point `LLM_API_BASE_URL` at whatever network path reaches your
serving endpoint.

## Network model (read this first)

**Host loopback vs container loopback are different interfaces.** A process
bound to `127.0.0.1` on the host accepts connections only from processes in
the host's network namespace. A container on a bridge network has its own
network namespace: its `127.0.0.1` is the container, not the host, and its
traffic to the host arrives via the bridge gateway address — which a
loopback-only bind does not accept.

Consequences for a loopback-only serving architecture:

| Model | UI reaches loopback-only backend? | Published ports | Verdict |
|---|---|---|---|
| Bridge network (default) | **No** — the host bind refuses bridge traffic | `127.0.0.1:3000:8080` style works for the UI itself | Not viable with loopback-only backends |
| Host networking (`network_mode: host`) | **Yes** — the container shares the host stack, so `http://127.0.0.1:<port>` is the host's loopback service | none applicable (no NAT, no port publishing) | **Shipped design** — with `HOST=127.0.0.1` the UI binds loopback only |
| Backend bound to a non-loopback interface | Yes | as desired | Violates loopback-only endpoint discipline; deliberate decision only, with authentication and firewall controls |

The shipped `compose.yaml` uses host networking **with an explicitly
loopback-bound UI**: the pinned image's start script reads `HOST` and
defaults it to `0.0.0.0` (verified against the pinned tag's source,
`backend/start.sh`), and the example sets `HOST=${UI_BIND_HOST:-127.0.0.1}`,
so under host networking the UI listens on loopback only and is not
reachable on non-loopback host interfaces. Host networking is retained
because it is the only model under which the UI can reach loopback-only
serving endpoints at all.

Verification note: the loopback bind is an upstream-supported
configuration at the pinned tag (`HOST` env read by the image's start
script). Re-verify it against the image's documentation or source
whenever you upgrade the pinned tag. A loopback reverse proxy in front
of the UI is optional hardening (TLS, authentication), not the exposure
control: with `HOST=0.0.0.0` a reverse proxy would not prevent direct
access to the application on every host interface.

If a future image upgrade removes or renames this support, re-evaluate
the network model before shipping: a host-networked UI without an
explicit loopback bind is exposed on every host interface by default.
The repository's compose validator enforces an explicit loopback bind
for host-networked services, so a regression fails the gate rather than
shipping silently.

Do not "fix" a UI-to-backend connectivity problem by rebinding serving
endpoints to `0.0.0.0`. Fix the network model or the exposure policy
deliberately.

## Files

| File | Purpose |
|---|---|
| `compose.yaml` | The example: one UI service, host networking, named volume, env-driven image and endpoint |
| `.env.example` | Template for the real `.env` (gitignored): version-pinned image + endpoint URL |

## Setup

```sh
cd examples/docker
cp .env.example .env
# Edit .env:
#  - UI_IMAGE: version-pinned Open WebUI image; verify the tag against
#    the project's releases.
#  - LLM_API_BASE_URL: your serving endpoint (default assumes lane-a from
#    ../systemd/ at 127.0.0.1:8081).
docker compose up -d
docker compose ps
docker compose logs -n 50 ui
```

The UI becomes reachable where its image listens (default: host port 8080
under host networking — see "Network model" above). Open it in a browser
only after deciding the exposure question.

### Endpoint configuration

The compose file maps the `.env` variable `LLM_API_BASE_URL` to the image's
`OPENAI_API_BASE_URL` — the widely documented environment variable name for
this image family's OpenAI-compatible backend connection (the UI project in
this example is Open WebUI, `ghcr.io/open-webui/open-webui`, version-pinned
directly. Upstream's current reference documents both names: the singular
`OPENAI_API_BASE_URL` (configures the OpenAI base API URL) and the plural
`OPENAI_API_BASE_URLS` (semicolon-separated balanced URLs, defaulting to
the singular's value); verify the name against your pinned version's
docs. UI image environment contracts change across versions: if your
pinned version honors different names, or prefers connections configured
in the admin UI, follow the image's documentation. The compose file passes
the endpoint through one variable precisely so that a version change
touches one place.

### Removal

```sh
docker compose down          # stops and removes the container; the named
                             # volume ui-data SURVIVES (UI state kept)
docker compose down --volumes   # DESTRUCTIVE: also deletes ui-data
                             # (UI database, uploads, settings). Do not run
                             # unless you intend to discard that state.
```

## Persistence and backup

The named volume `ui-data` holds the UI's database and uploads. Include it
in backup planning as application state (not model data): see
`docs/operations/backup-and-power.md` and the backup-planning example in
`../scripts/`. For this image family the conventional in-container path is
`/app/backend/data`; verify against your pinned image's documentation.

## Validation scope (what this repo does and does not check)

The repository quality gate (`../../scripts/check`) validates this example
**statically**:

- `docker compose config` parse in an isolated temporary copy (with `.env`
  synthesized from the shipped example) where Docker Compose is available;
  otherwise structural YAML rules where a YAML parser is importable, and
  an honest SKIPPED (never a silent pass) where neither is.
- Structural rules: version-pinned image reference (no `:latest`, no bare
  name), loopback-only endpoint URL, named volume declared, no privileged
  mode, no host bind mounts. Embedded-credential detection is not a
  compose-validator rule: it lives in the repository disclosure audit,
  whose credentials category covers known token shapes (for example
  `ghp_`, `sk-`, `AKIA…`, PEM headers) — arbitrary embedded secrets
  (for example `user:pass@` URLs or a literal `OPENAI_API_KEY=hunter2`)
  are not covered by any automated rule; review them by hand (see
  `SECURITY.md`).

The gate does **not** pull the image or run the UI: runtime validation
requires downloading a third-party image, which the gate deliberately
avoids (CPU-only, no-network rule). Running the example on your machine —
with your own pinned tag and your own endpoint — is the reader's step, and
the procedure above is what to follow. This example has not been presented
as "tested against a live UI" anywhere in this repository; the network
model above is the basis for the claim that it is *functional*, and the
endpoint-configuration caveat is the basis for the claim that it may need
one version-specific adjustment.

## Deliberate absences

- No GPU device requests (the UI does not need a GPU; serving does, and it
  runs outside this container).
- No credentials, tokens, or secret mounts.
- No orchestration beyond a single compose project (no swarm, no k8s).
- No production endpoints: the default URL points at the example lane-a
  port, and nothing in this repository starts or probes a real serving lane.