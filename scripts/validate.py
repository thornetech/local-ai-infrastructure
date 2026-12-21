#!/usr/bin/env python3
"""Repository validators for the one-command quality gate.

Usage: validate.py <check-id> --root <path>

Each check prints one RESULT line first:
    RESULT <check-id> <PASS|FAIL|SKIPPED|BLOCKED> -- <summary>
followed by detail lines. Exit codes: 0 PASS, 1 FAIL, 3 SKIPPED,
4 BLOCKED (environment cannot run the check). Missing optional
tooling yields SKIPPED with a stated reason - never a silent pass.

Python standard library only. Deterministic and CPU-only.
"""

import argparse
import configparser
import contextlib
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

EXIT_PASS, EXIT_FAIL, EXIT_SKIP, EXIT_BLOCK = 0, 1, 3, 4
# The documented literal placeholder program path in the reference unit.
# The systemd-verify tolerance is scoped to exactly this path; anything
# else unexecutable (including ${VAR}-style program tokens) is a hard
# error. Keep in sync with examples/systemd/serving-lane@.service.
PLACEHOLDER_PROGRAM = "/opt/local-ai/engine/bin/serving-engine"
HOST_NOISE_PREFIX = "/usr/lib/systemd/"

LOOPBACK_HOSTS = {"127.0.0.1", "::1", "[::1]", "localhost"}


# ---------------------------------------------------------------- helpers

def repo_files(root, subdir=None, suffixes=None):
    """Walk the tree (excluding .git and caches); yield relative paths."""
    base = os.path.join(root, subdir) if subdir else root
    skip_dirs = {".git", "__pycache__", ".venv", "venv"}
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        for name in sorted(filenames):
            if suffixes and not name.endswith(tuple(suffixes)):
                continue
            full = os.path.join(dirpath, name)
            yield os.path.relpath(full, root)


def _shebang_is_shell(path):
    """True when the file's first line is a POSIX-shell shebang.

    Handles direct shebangs (#!/bin/bash) and env-form shebangs
    (#!/usr/bin/env bash), so extension-less shell entry points such as
    scripts/check are recognized as shell scripts.
    """
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            first = handle.readline()
    except OSError:
        return False
    if not first.startswith("#!"):
        return False
    parts = first[2:].split()
    if not parts:
        return False
    program = parts[0]
    if os.path.basename(program) == "env" and len(parts) > 1:
        program = parts[1]
    return os.path.basename(program).endswith("sh")


def shipped_shell_scripts(root):
    """Relative paths of every shipped shell script, sorted and unique.

    Single source of truth for the scripts the shell-syntax (bash -n) and
    shellcheck-optional checks must cover: *.sh files plus extension-less
    shell entry points (detected by shebang) under the shipped script
    directories. Both checks enumerate through this helper so their scope
    cannot drift apart.
    """
    rels = set()
    skip_dirs = {".git", "__pycache__", ".venv", "venv"}
    for subdir in ("examples/scripts", "scripts"):
        base = os.path.join(root, subdir)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
            for name in sorted(filenames):
                full = os.path.join(dirpath, name)
                if name.endswith(".sh") or _shebang_is_shell(full):
                    rels.add(os.path.relpath(full, root))
    return sorted(rels)


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return handle.read()


def parse_env_file(path):
    """Parse KEY=VALUE environment files (comments and blanks skipped)."""
    values = {}
    for line in read_text(path).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        values[key.strip()] = value.strip()
    return values


def parse_unit_file(path):
    """Parse a systemd unit file preserving duplicate keys.

    Returns {section: [(key, value), ...]}.
    """
    sections = {}
    current = None
    for line in read_text(path).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith((";", "#")):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1]
            sections.setdefault(current, [])
            continue
        if current is None or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        sections[current].append((key.strip(), value.strip()))
    return sections


def unit_directives(sections, section, key):
    return [value for k, value in sections.get(section, []) if k == key]


def unit_value(sections, section, key, default=None):
    values = unit_directives(sections, section, key)
    return values[-1] if values else default


def emit(check_id, status, summary, details=()):
    print(f"RESULT {check_id} {status} -- {summary}")
    for line in details:
        print(f"  {line}")
    return {"PASS": EXIT_PASS, "FAIL": EXIT_FAIL,
            "SKIPPED": EXIT_SKIP, "BLOCKED": EXIT_BLOCK}[status]


def fail(check_id, details):
    return emit(check_id, "FAIL", f"{len(details)} issue(s)", details)


def fail_one(check_id, message):
    return emit(check_id, "FAIL", message, [message])


@contextlib.contextmanager
def isolated_state_dir():
    """Yield ``(env, root)`` for running validation subprocesses safely.

    The example scripts resolve their DEFAULT strike-state location from
    XDG_STATE_HOME (fallbacks: HOME/.local/state, then TMPDIR). Executing
    them with default arguments under the invoking user's environment
    would write synthetic state into that user's real state directory.
    This context manager creates a disposable directory and yields an
    environment COPY with XDG_STATE_HOME pointed at it: HOME and PATH
    stay intact so tool discovery and git functionality keep working,
    explicit --state-file arguments are unaffected by design, and the
    caller's own environment is never mutated. Cleanup happens on normal
    exit AND on exception (TemporaryDirectory semantics).
    """
    with tempfile.TemporaryDirectory(prefix="lai-validate-state-") as root:
        env = dict(os.environ)
        env["XDG_STATE_HOME"] = root
        yield env, root


# ---------------------------------------------------------------- checks

def check_shell_syntax(root):
    targets = shipped_shell_scripts(root)
    problems = []
    for rel in targets:
        proc = subprocess.run(["bash", "-n", os.path.join(root, rel)],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            problems.append(f"{rel}: {proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else 'bash -n failed'}")
    if problems:
        return fail("shell-syntax", problems)
    return emit("shell-syntax", "PASS", f"{len(targets)} shell file(s) parse clean")


def check_python_syntax(root):
    targets = [p for p in repo_files(root, "scripts", (".py",))]
    for name in ("disclosure-audit", "negative-controls"):
        path = os.path.join(root, "scripts", name)
        if os.path.isfile(path):
            targets.append(os.path.relpath(path, root))
    problems = []
    for rel in targets:
        try:
            with open(os.path.join(root, rel), "r", encoding="utf-8") as handle:
                compile(handle.read(), rel, "exec")
        except SyntaxError as exc:
            problems.append(f"{rel}: {exc}")
    if problems:
        return fail("python-syntax", problems)
    return emit("python-syntax", "PASS", f"{len(targets)} python file(s) compile clean")


REQUIRED_FILES = [
    "README.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md",
    ".gitignore", ".github/workflows/ci.yml",
    "docs/architecture.md", "docs/hardware-reference.md", "docs/reproducing.md",
    "docs/diagrams/reference-architecture.svg",
    "docs/decision-records/001-two-lanes-one-gpu-each.md",
    "docs/decision-records/002-expert-split-not-tensor-parallel.md",
    "docs/decision-records/003-kv-int8-for-1m-context.md",
    "docs/decision-records/004-speculative-decoder-selection.md",
    "docs/decision-records/005-production-gate-beats-peak-throughput.md",
    "docs/decision-records/006-128gb-coexistence-budget.md",
    "docs/operations/service-management.md", "docs/operations/gpu-allocation.md",
    "docs/operations/backup-and-power.md", "docs/operations/troubleshooting.md",
    "docs/operations/worked-example.md", "docs/operations/monitoring-integration.md",
    "examples/systemd/README.md", "examples/systemd/serving-lane@.service",
    "examples/systemd/lane-defs/common.env",
    "examples/systemd/lane-defs/lane-a.env",
    "examples/systemd/lane-defs/lane-b.env",
    "examples/docker/README.md", "examples/docker/compose.yaml",
    "examples/docker/.env.example",
    "examples/scripts/README.md",
    "examples/scripts/backup-plan.sh", "examples/scripts/model-inventory.sh",
    "examples/scripts/backup-verify.sh", "examples/scripts/restore-rehearsal.sh",
    "examples/scripts/power-monitor.sh", "examples/scripts/shutdown-decision.sh",
    "bench/README.md",
    "docs/performance/README.md", "docs/performance/findings.md",
    "docs/performance/methodology.md", "docs/performance/limitations.md",
    "docs/performance/hardware-and-software.md",
    "docs/performance/power-and-efficiency.md",
    "docs/performance/negative-results.md", "docs/performance/corrections.md",
    "docs/performance/data/schema.md",
    "docs/performance/data/evidence-index.csv",
    "docs/performance/data/measurements.csv",
    "docs/performance/case-studies/dual-gpu-pcie-tradeoff.md",
    "docs/performance/case-studies/production-gate-case-study.md",
    "docs/performance/case-studies/one-million-context-single-gpu.md",
    "docs/performance/case-studies/quantization-and-efficiency.md",
    "docs/performance/charts/generate.py", "docs/performance/charts/README.md",
    "bench/harness/fixture_runner.py", "bench/harness/README.md",
    "bench/fixtures/measurements.jsonl", "bench/sample-output/README.md",
    "scripts/check", "scripts/validate.py", "scripts/disclosure-audit",
    "scripts/negative-controls",
    "scripts/disclosure-patterns.json",
    "scripts/disclosure-audit.local.example.json",
]


def check_required_files(root):
    missing = [p for p in REQUIRED_FILES if not os.path.isfile(os.path.join(root, p))]
    if missing:
        return fail("required-files", [f"missing: {p}" for p in missing])
    return emit("required-files", "PASS", f"{len(REQUIRED_FILES)} required file(s) present")


def strip_code_fences(text):
    out, in_fence = [], False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


def heading_slugs(text):
    slugs = set()
    for line in strip_code_fences(text).splitlines():
        match = re.match(r"^(#{1,6})\s+(.*)$", line)
        if not match:
            continue
        title = match.group(2).strip()
        slug = re.sub(r"[^\w\s-]", "", title.lower())
        slug = re.sub(r"\s+", "-", slug.strip())
        slugs.add(slug)
    return slugs


def check_markdown_links(root):
    problems = []
    checked = 0
    slug_cache = {}
    for rel in repo_files(root, None, (".md",)):
        path = os.path.join(root, rel)
        base_dir = os.path.dirname(path)
        text = strip_code_fences(read_text(path))
        slugs = heading_slugs(read_text(path))
        for match in LINK_RE.finditer(text):
            target = match.group(1)
            if SCHEME_RE.match(target) or target.startswith("#"):
                continue
            file_part, _, fragment = target.partition("#")
            if not file_part:
                if fragment and fragment not in slugs:
                    problems.append(f"{rel}: same-file anchor not found: #{fragment}")
                checked += 1
                continue
            resolved = os.path.normpath(os.path.join(base_dir, file_part))
            checked += 1
            if not os.path.exists(resolved):
                problems.append(f"{rel}: broken relative link: {target}")
                continue
            if fragment and resolved.lower().endswith(".md"):
                target_slugs = slug_cache.get(resolved)
                if target_slugs is None:
                    target_slugs = heading_slugs(read_text(resolved))
                    slug_cache[resolved] = target_slugs
                if fragment not in target_slugs:
                    problems.append(f"{rel}: cross-file anchor not found: {target}")
    if problems:
        return fail("markdown-links", problems)
    return emit("markdown-links", "PASS", f"{checked} relative link(s) resolve")


LANE_REQUIRED_KEYS = ["LANE_GPU", "LANE_HOST", "LANE_PORT",
                      "LANE_MODEL_PATH", "LANE_MAX_RUNNING",
                      "LANE_ENGINE_EXTRA_ARGS"]
COMMON_REQUIRED_KEYS = ["MODEL_MOUNT_POINT", "MODEL_STORAGE_DIR"]


def check_example_env_files(root):
    problems = []
    common_path = os.path.join(root, "examples/systemd/lane-defs/common.env")
    common = parse_env_file(common_path)
    for key in COMMON_REQUIRED_KEYS:
        if not common.get(key):
            problems.append(f"common.env: missing or empty {key}")
    for name in ("lane-a.env", "lane-b.env"):
        values = parse_env_file(os.path.join(root, "examples/systemd/lane-defs", name))
        for key in LANE_REQUIRED_KEYS:
            if not values.get(key):
                problems.append(f"{name}: missing or empty {key}")
        try:
            port = int(values.get("LANE_PORT", "0"))
            if not 1 <= port <= 65535:
                problems.append(f"{name}: LANE_PORT out of range: {values.get('LANE_PORT')}")
        except ValueError:
            problems.append(f"{name}: LANE_PORT not an integer: {values.get('LANE_PORT')}")
        try:
            running = int(values.get("LANE_MAX_RUNNING", "0"))
            if running < 1:
                problems.append(f"{name}: LANE_MAX_RUNNING must be >= 1")
        except ValueError:
            problems.append(f"{name}: LANE_MAX_RUNNING not an integer")
    docker_env = parse_env_file(os.path.join(root, "examples/docker/.env.example"))
    image = docker_env.get("UI_IMAGE", "")
    if not image or ":" not in image or image.endswith(":latest"):
        problems.append("docker .env.example: UI_IMAGE must be version-pinned (no :latest)")
    base_url = docker_env.get("LLM_API_BASE_URL", "")
    if not base_url.startswith(("http://127.0.0.1:", "http://localhost:", "http://[::1]:")):
        problems.append("docker .env.example: LLM_API_BASE_URL must point at a loopback endpoint")
    bind = docker_env.get("UI_BIND_HOST", "")
    if bind not in LOOPBACK_HOSTS:
        problems.append(
            "docker .env.example: UI_BIND_HOST must be a loopback value "
            "(loopback-bound UI by default; host-networked exposure control)")
    if problems:
        return fail("example-env-files", problems)
    return emit("example-env-files", "PASS", "example env files complete and well-typed")


def check_systemd_template(root):
    path = os.path.join(root, "examples/systemd/serving-lane@.service")
    sections = parse_unit_file(path)
    problems = []
    required = {
        "Unit": ["Description", "RequiresMountsFor", "StartLimitIntervalSec", "StartLimitBurst"],
        "Service": ["Type", "User", "Group", "EnvironmentFile", "UMask",
                    "NoNewPrivileges", "ExecStartPre", "ExecStart", "Restart",
                    "RestartSec", "TimeoutStopSec", "KillMode"],
        "Install": ["WantedBy"],
    }
    for section, keys in required.items():
        for key in keys:
            if not unit_directives(sections, section, key):
                problems.append(f"[{section}]: missing {key}=")
    if unit_value(sections, "Service", "NoNewPrivileges") != "true":
        problems.append("[Service]: NoNewPrivileges must be true")
    if unit_value(sections, "Service", "KillMode") != "control-group":
        problems.append("[Service]: KillMode must be control-group")
    if unit_value(sections, "Service", "UMask") != "0077":
        problems.append("[Service]: UMask must be 0077")
    if unit_value(sections, "Service", "Restart") != "on-failure":
        problems.append("[Service]: Restart must be on-failure")
    env_files = unit_directives(sections, "Service", "EnvironmentFile")
    if len(env_files) < 2:
        problems.append("[Service]: expected common + per-lane EnvironmentFile lines")
    for line in env_files:
        if line.startswith("-"):
            problems.append(f"[Service]: EnvironmentFile must be required (no '-' prefix): {line}")
    # Program-path position must be the documented literal placeholder:
    # systemd forbids a variable there, and the verify-optional tolerance
    # is scoped to exactly this path.
    exec_start = unit_value(sections, "Service", "ExecStart", "")
    program = exec_start.split()[0] if exec_start else ""
    if program != PLACEHOLDER_PROGRAM:
        problems.append(
            f"[Service]: ExecStart program path must be the documented placeholder {PLACEHOLDER_PROGRAM!r} (got {program!r})")
    # Multi-flag variable must use the unbraced separate-word form: a
    # braced ${VAR} is always exactly one argument (systemd.service(5)).
    if re.search(r"\$\{LANE_ENGINE_EXTRA_ARGS\}", exec_start):
        problems.append(
            "[Service]: ${LANE_ENGINE_EXTRA_ARGS} braced form collapses the multi-flag value into a single argument; use the unbraced $LANE_ENGINE_EXTRA_ARGS separate-word form")
    if not re.search(r"(?<!\S)\$LANE_ENGINE_EXTRA_ARGS(?!\S)", exec_start):
        problems.append("[Service]: ExecStart must expand $LANE_ENGINE_EXTRA_ARGS as an unbraced separate word")
    # Percent-specifier rule: systemd expands % specifiers in Exec* and
    # Description lines (systemd.unit(5) SPECIFIERS; systemd.service(5)
    # "The command line accepts '%' specifiers"). This template intends
    # only %% (literal percent) and %i (instance name); any other percent
    # sequence would be silently expanded (e.g. %m -> machine ID) before
    # the shell runs. The mountpoint guard uses mountpoint -q precisely to
    # avoid needing a literal percent in a stat format string.
    percent_sections = (("Unit", "Description"),)
    percent_keys = [("Service", k) for k in ("ExecStart", "ExecStartPre",
                                             "ExecStartPost", "ExecStop",
                                             "ExecStopPost", "ExecReload")]
    for section, key in percent_sections:
        for value in unit_directives(sections, section, key):
            for match in re.finditer(r"%(.)?", value):
                if match.group(1) not in (None, "%", "i"):
                    problems.append(
                        f"[{section}]: {key}= contains unintended percent sequence "
                        f"{match.group(0)!r}; systemd would expand it (literal "
                        "percent must be written %%)")
    for section, key in percent_keys:
        for value in unit_directives(sections, section, key):
            for match in re.finditer(r"%(.)?", value):
                if match.group(1) not in (None, "%", "i"):
                    problems.append(
                        f"[{section}]: {key}= contains unintended percent sequence "
                        f"{match.group(0)!r}; systemd would expand it before the "
                        "shell runs (literal percent must be written %%)")
    if problems:
        return fail("systemd-template", problems)
    return emit("systemd-template", "PASS", "template structure and hardening directives present")


def check_compose_syntax(root):
    compose_path = os.path.join(root, "examples/docker/compose.yaml")
    env_example = os.path.join(root, "examples/docker/.env.example")
    problems = []

    docker = shutil.which("docker")
    compose_bin = None
    if docker:
        proc = subprocess.run(["docker", "compose", "version"], capture_output=True, text=True)
        if proc.returncode == 0:
            compose_bin = ["docker", "compose"]

    yaml_loaded = None
    try:
        import yaml  # opportunistic; not required
        yaml_loaded = yaml.safe_load(read_text(compose_path))
    except ImportError:
        yaml_loaded = None
    except Exception as exc:  # malformed YAML is a failure either way
        problems.append(f"compose.yaml: YAML parse error: {exc}")

    if compose_bin and not problems:
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(compose_path, os.path.join(tmp, "compose.yaml"))
            shutil.copy(env_example, os.path.join(tmp, ".env"))
            proc = subprocess.run(compose_bin + ["-f", os.path.join(tmp, "compose.yaml"),
                                                 "config", "--quiet"],
                                  capture_output=True, text=True, cwd=tmp)
            if proc.returncode != 0:
                problems.append(f"docker compose config failed: {proc.stderr.strip()[:400]}")

    if yaml_loaded is not None and isinstance(yaml_loaded, dict):
        services = yaml_loaded.get("services") or {}
        if not services:
            problems.append("compose.yaml: no services defined")
        declared_volumes = set((yaml_loaded.get("volumes") or {}).keys())
        for name, service in services.items():
            image = str(service.get("image", ""))
            if ":" not in image or image.endswith(":latest"):
                problems.append(f"service {name}: image must be version-pinned: {image!r}")
            if service.get("privileged"):
                problems.append(f"service {name}: privileged mode is not allowed in examples")
            if not service.get("restart"):
                problems.append(f"service {name}: missing restart policy")
            for vol in service.get("volumes") or []:
                if isinstance(vol, str) and vol.startswith("/"):
                    problems.append(f"service {name}: host bind mounts are not allowed in examples: {vol}")
                elif isinstance(vol, str) and ":" in vol:
                    src = vol.split(":", 1)[0]
                    if not src.startswith("/") and src not in declared_volumes:
                        problems.append(f"service {name}: named volume not declared: {src}")
            # Network-model policy: a host-networked service shares the
            # host stack, so its listen address is a host-interface
            # exposure decision. The example therefore requires the UI to
            # bind loopback explicitly (upstream-supported HOST env,
            # verified against the pinned tag's source) when using host
            # networking; published ports must be loopback-bound too.
            if service.get("network_mode") == "host":
                env_list = service.get("environment") or []
                host_entry = [e for e in env_list
                              if isinstance(e, str) and e.startswith("HOST=")]
                if not host_entry:
                    problems.append(
                        f"service {name}: host-networked service must set HOST to a "
                        "loopback bind (upstream-supported env verified at the pinned "
                        "tag) or must not use host networking")
                else:
                    value = host_entry[0].split("=", 1)[1]
                    if value not in LOOPBACK_HOSTS and not re.fullmatch(
                            r"\$\{UI_BIND_HOST:-127\.0\.0\.1\}", value):
                        problems.append(
                            f"service {name}: HOST bind must default to loopback: {value!r}")
            for port_entry in service.get("ports") or []:
                port_str = str(port_entry)
                # Bracket-aware host extraction: "[::1]:3000:8080" hosts
                # on "::1"; plain "127.0.0.1:3000:8080" on "127.0.0.1".
                bracketed = re.match(r"^\[([^\]]+)\]", port_str)
                host_part = bracketed.group(1) if bracketed else port_str.split(":", 1)[0]
                if host_part not in LOOPBACK_HOSTS:
                    problems.append(
                        f"service {name}: published ports must be loopback-bound on "
                        f"the host side: {port_str!r}")
            for var_name, modifier in re.findall(
                    r"\$\{([A-Z_][A-Z0-9_]*)(:?[-?][^}]*)?\}",
                    read_text(compose_path)):
                env_values = parse_env_file(env_example)
                if not modifier:
                    if var_name not in env_values:
                        problems.append(f"compose.yaml: ${{{var_name}}} has no default and is not in .env.example")
                elif "?" in modifier:
                    if var_name not in env_values:
                        problems.append(f"compose.yaml: ${{{var_name}}} is required but not documented in .env.example")
    if problems:
        return fail("compose-syntax", problems)
    if yaml_loaded is None:
        if compose_bin:
            return emit("compose-syntax", "SKIPPED",
                        "docker compose schema check passed; structural policy rules not run (no YAML parser importable)")
        return emit("compose-syntax", "SKIPPED",
                    "docker compose unavailable and no YAML parser importable; structural rules not run")
    return emit("compose-syntax", "PASS",
                "compose parses; structural rules satisfied" +
                (" (docker compose config run)" if compose_bin else ""))


def check_svg_diagram(root):
    path = os.path.join(root, "docs/diagrams/reference-architecture.svg")
    import xml.etree.ElementTree as ET
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        return fail_one("svg-diagram", f"SVG is not well-formed XML: {exc}")
    root_el = tree.getroot()
    tag = root_el.tag.split("}")[-1]
    problems = []
    if tag != "svg":
        problems.append(f"root element is {tag}, expected svg")
    if not root_el.get("viewBox"):
        problems.append("svg root missing viewBox")
    for el in root_el.iter():
        el_tag = el.tag.split("}")[-1]
        if el_tag in ("script", "foreignObject", "handler"):
            problems.append(f"sanitization-unsafe element: {el_tag}")
        for attr in el.attrib:
            if attr.lower().startswith("on"):
                problems.append(f"sanitization-unsafe event attribute: {attr}")
    text_elements = [el for el in root_el.iter() if el.tag.split("}")[-1] == "text"]
    if not text_elements:
        problems.append("no <text> elements: diagram has no labels")
    for el in text_elements:
        if not el.get("font-family"):
            problems.append("text element missing font-family (consistent typography rule)")
        if not el.get("font-size"):
            problems.append("text element missing font-size")
    if problems:
        return fail("svg-diagram", problems)
    return emit("svg-diagram", "PASS",
                f"well-formed; {len(text_elements)} labeled text element(s); sanitization-safe")


def check_dry_run_behavior(root):
    scripts_dir = os.path.join(root, "examples/scripts")
    fixtures = os.path.join(scripts_dir, "fixtures")
    problems = []

    def hash_tree(base):
        digest = hashlib.sha256()
        for rel in sorted(os.path.relpath(os.path.join(dp, f), base)
                          for dp, _, fs in os.walk(base) for f in fs):
            digest.update(rel.encode())
            digest.update(hashlib.sha256(open(os.path.join(base, rel), "rb").read()).digest())
        return digest.hexdigest()

    before = hash_tree(fixtures)

    expectations = {
        "backup-plan.sh": ["tier\t", "mini-tree/config"],
        "model-inventory.sh": ["sha256", "example-model-a.basalt"],
        "backup-verify.sh": ["VERIFY-OK", "snapshots verified: 2/2"],
        "restore-rehearsal.sh": ["RESTORE-OK"],
        "power-monitor.sh": ["POWER-STATE: ON_LINE"],
        "shutdown-decision.sh": ["DECISION: ALL_CLEAR"],
    }
    # Validation isolation (Phase 6Q.1 Q-02): default example-script runs
    # must never touch the invoking user's real state directory; route
    # their default XDG_STATE_HOME resolution to a disposable directory.
    with isolated_state_dir() as (iso_env, _iso_root):
        for name, markers in expectations.items():
            proc = subprocess.run([os.path.join(scripts_dir, name)],
                                  capture_output=True, text=True, cwd=root,
                                  env=iso_env)
            if proc.returncode != 0:
                problems.append(f"{name}: exit {proc.returncode} in default dry-run mode")
                continue
            for marker in markers:
                if marker not in proc.stdout:
                    problems.append(f"{name}: expected marker missing: {marker!r}")

    # Two-strike decision scenario (transient state file; fixtures untouched).
    with tempfile.TemporaryDirectory() as tmp:
        state = os.path.join(tmp, "state")
        script = os.path.join(scripts_dir, "shutdown-decision.sh")
        fixture = os.path.join(fixtures, "ups-status-critical.txt")
        first = subprocess.run([script, "--status-file", fixture, "--state-file", state],
                               capture_output=True, text=True, cwd=root)
        second = subprocess.run([script, "--status-file", fixture, "--state-file", state],
                                capture_output=True, text=True, cwd=root)
        if "DECISION: WAIT_AND_RECHECK" not in first.stdout:
            problems.append("shutdown-decision: first strike did not yield WAIT_AND_RECHECK")
        if "DECISION: SHUTDOWN_NOW_RECOMMENDED" not in second.stdout:
            problems.append("shutdown-decision: second strike did not yield SHUTDOWN_NOW_RECOMMENDED")

    after = hash_tree(fixtures)
    if before != after:
        problems.append("fixtures were modified by dry-run execution")

    if problems:
        return fail("dry-run-behavior", problems)
    return emit("dry-run-behavior", "PASS",
                "all example scripts exit 0 with expected markers; two-strike logic confirmed; fixtures unchanged")


def check_endpoint_conflicts(root):
    problems = []
    seen = {}
    lane_dir = os.path.join(root, "examples/systemd/lane-defs")
    for name in sorted(os.listdir(lane_dir)) if os.path.isdir(lane_dir) else []:
        if not name.endswith(".env") or name == "common.env":
            continue
        values = parse_env_file(os.path.join(lane_dir, name))
        host = values.get("LANE_HOST", "")
        port = values.get("LANE_PORT", "")
        if host not in LOOPBACK_HOSTS:
            problems.append(f"{name}: LANE_HOST must be loopback, got {host!r}")
        key = (host, port)
        if key in seen:
            problems.append(f"endpoint conflict: {name} and {seen[key]} both use {host}:{port}")
        else:
            seen[key] = name
    if problems:
        return fail("endpoint-conflicts", problems)
    return emit("endpoint-conflicts", "PASS",
                f"{len(seen)} lane endpoint(s), loopback-only, unique")


def check_gpu_assignments(root):
    problems = []
    seen = {}
    lane_dir = os.path.join(root, "examples/systemd/lane-defs")
    for name in sorted(os.listdir(lane_dir)) if os.path.isdir(lane_dir) else []:
        if not name.endswith(".env") or name == "common.env":
            continue
        values = parse_env_file(os.path.join(lane_dir, name))
        raw = values.get("LANE_GPU", "")
        try:
            gpu = int(raw)
        except ValueError:
            problems.append(f"{name}: LANE_GPU not an integer: {raw!r}")
            continue
        if gpu < 0:
            problems.append(f"{name}: LANE_GPU must be >= 0: {raw}")
        if gpu in seen:
            problems.append(f"GPU conflict: {name} and {seen[gpu]} both claim GPU {gpu}")
        else:
            seen[gpu] = name
    if problems:
        return fail("gpu-assignments", problems)
    return emit("gpu-assignments", "PASS",
                f"{len(seen)} lane(s) claim distinct GPUs: {sorted(seen)}")


def check_required_settings(root):
    problems = []
    sections = parse_unit_file(os.path.join(root, "examples/systemd/serving-lane@.service"))
    if unit_value(sections, "Unit", "StartLimitBurst") not in ("3",):
        problems.append("[Unit]: StartLimitBurst should be a bounded small value (example: 3)")
    exec_start = unit_value(sections, "Service", "ExecStart", "")
    if "${" not in exec_start:
        problems.append("[Service]: ExecStart should assemble the command from environment variables")
    guards = unit_directives(sections, "Service", "ExecStartPre")
    if len(guards) < 2:
        problems.append("[Service]: expected at least two ExecStartPre guards (mountpoint + mutex pattern)")
    if problems:
        return fail("required-settings", problems)
    return emit("required-settings", "PASS", "unit settings and guard structure complete")


SHUTDOWN_CMD_RE = re.compile(
    r"^\s*(?:sudo\s+)?(?:shutdown|poweroff|halt|reboot)(?:\s|$)", re.MULTILINE)
SYSTEMCTL_SHUTDOWN_RE = re.compile(
    r"^\s*(?:sudo\s+)?systemctl\s+(?:stop|poweroff|halt|reboot|cold)(?:\s|$)", re.MULTILINE)


def check_safety_invariants(root):
    problems = []
    scripts_dir = os.path.join(root, "examples/scripts")
    for rel in repo_files(root, "examples/scripts", (".sh",)):
        text = read_text(os.path.join(root, rel))
        for pattern, label in ((SHUTDOWN_CMD_RE, "shutdown-command invocation"),
                               (SYSTEMCTL_SHUTDOWN_RE, "systemctl shutdown invocation")):
            match = pattern.search(text)
            if match:
                problems.append(f"{rel}: {label} found ({match.group(0).strip()!r}); "
                                "examples must never execute power actions")
    if problems:
        return fail("safety-invariants", problems)
    return emit("safety-invariants", "PASS",
                "no example script invokes shutdown/power-off/reboot commands")


def check_shellcheck_optional(root):
    if not shutil.which("shellcheck"):
        return emit("shellcheck-optional", "SKIPPED",
                    "shellcheck not installed; required shell check is bash -n (shell-syntax)")
    targets = shipped_shell_scripts(root)
    problems = []
    for rel in targets:
        proc = subprocess.run(["shellcheck", "-S", "warning", os.path.join(root, rel)],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            problems.append(f"{rel}:\n{proc.stdout.strip()[:800]}")
    if problems:
        return fail("shellcheck-optional", problems)
    return emit("shellcheck-optional", "PASS",
                f"shellcheck clean at warning severity+ ({len(targets)} scripts)")



def classify_verify_output(lines, returncode):
    """Classify systemd-analyze verify output. Pure function (unit-testable).

    Tolerated: an "is not executable" line naming exactly PLACEHOLDER_PROGRAM
    (the documented literal placeholder program path absent on the verify
    host) and host system-unit noise lines. Everything else is a hard error:
    other unexecutable-command lines (including ${VAR}-style program tokens,
    which systemd forbids in that position), any unexplained line when the
    verifier exits nonzero, and a nonzero exit with no explained output.
    """
    hard_errors, tolerated = [], []
    for line in lines:
        if line.startswith(HOST_NOISE_PREFIX):
            continue
        if " is not executable" in line:
            if PLACEHOLDER_PROGRAM in line:
                tolerated.append(line)
            else:
                hard_errors.append(line)
            continue
        if returncode != 0:
            hard_errors.append(line)
    if returncode != 0 and not hard_errors and not tolerated:
        hard_errors.append(
            f"systemd-analyze verify exited {returncode} with no explained output")
    return hard_errors, tolerated


def check_systemd_verify_optional(root):
    if not shutil.which("systemd-analyze"):
        return emit("systemd-verify-optional", "SKIPPED",
                    "systemd-analyze not installed; structural template check still ran (systemd-template)")
    unit = os.path.join(root, "examples/systemd/serving-lane@.service")
    with tempfile.TemporaryDirectory() as tmp:
        dest = os.path.join(tmp, "serving-lane@.service")
        shutil.copy(unit, dest)
        proc = subprocess.run(["systemd-analyze", "verify", dest],
                              capture_output=True, text=True)
    # verify may warn "Command <path> is not executable" when the program
    # path does not exist on the verify host. Classification (including the
    # placeholder-only tolerance and the unexplained-nonzero rule) lives in
    # classify_verify_output so it is unit-testable. verify writes its
    # diagnostics to stderr; stdout may be empty, so both are inspected.
    hard_errors, tolerated = classify_verify_output(
        (proc.stdout + proc.stderr).splitlines(), proc.returncode)
    if hard_errors:
        return fail("systemd-verify-optional", hard_errors[:10])
    summary = "systemd-analyze verify: no hard errors"
    if tolerated:
        summary += "; tolerated warning: literal placeholder program path absent on this host"
    return emit("systemd-verify-optional", "PASS", summary)


CHECKS = {
    "shell-syntax": check_shell_syntax,
    "python-syntax": check_python_syntax,
    "required-files": check_required_files,
    "markdown-links": check_markdown_links,
    "config-consistency": None,   # filled below
    "example-env-files": check_example_env_files,
    "systemd-template": check_systemd_template,
    "compose-syntax": check_compose_syntax,
    "svg-diagram": check_svg_diagram,
    "dry-run-behavior": check_dry_run_behavior,
    "endpoint-conflicts": check_endpoint_conflicts,
    "gpu-assignments": check_gpu_assignments,
    "required-settings": check_required_settings,
    "safety-invariants": check_safety_invariants,
    "shellcheck-optional": check_shellcheck_optional,
    "systemd-verify-optional": check_systemd_verify_optional,
}


def check_config_consistency(root):
    problems = []
    sections = parse_unit_file(os.path.join(root, "examples/systemd/serving-lane@.service"))
    common = parse_env_file(os.path.join(root, "examples/systemd/lane-defs/common.env"))

    # 1. Unit ${VAR} contract must be satisfiable from the env examples.
    env_keys = set(common.keys())
    lane_dir = os.path.join(root, "examples/systemd/lane-defs")
    for name in os.listdir(lane_dir) if os.path.isdir(lane_dir) else []:
        if name.endswith(".env") and name != "common.env":
            env_keys |= set(parse_env_file(os.path.join(lane_dir, name)).keys())
    unit_text = read_text(os.path.join(root, "examples/systemd/serving-lane@.service"))
    unit_code = "\n".join(line for line in unit_text.splitlines()
                          if not line.strip().startswith("#"))
    for var in set(re.findall(r"\$\{([A-Z_][A-Z0-9_]*)\}", unit_code)):
        if var not in env_keys:
            problems.append(f"unit references ${{{var}}} but no env example defines it")

    # 2. RequiresMountsFor == MODEL_MOUNT_POINT; guard validates the
    #    mountpoint and the model directory beneath/at it.
    mounts = unit_value(sections, "Unit", "RequiresMountsFor", "")
    mount_point = common.get("MODEL_MOUNT_POINT", "")
    storage = common.get("MODEL_STORAGE_DIR", "")
    if mounts != mount_point:
        problems.append(f"RequiresMountsFor={mounts!r} != MODEL_MOUNT_POINT={mount_point!r}")
    if mount_point and storage:
        if storage != mount_point and not storage.startswith(mount_point.rstrip("/") + "/"):
            problems.append(
                f"MODEL_STORAGE_DIR={storage!r} is neither MODEL_MOUNT_POINT={mount_point!r} nor beneath it")
    guards = unit_directives(sections, "Service", "ExecStartPre")
    mount_guard = [g for g in guards if "MODEL_MOUNT_POINT" in g]
    if not mount_guard:
        problems.append("no ExecStartPre guard references MODEL_MOUNT_POINT (mountpoint guard missing)")
    else:
        if "mountpoint -q" not in mount_guard[0]:
            problems.append(
                "mount guard must validate actual mountpoint-ness with "
                "'mountpoint -q' (a literal '%m' stat format would be "
                "expanded by systemd as the machine ID specifier)")
        if "MODEL_STORAGE_DIR" not in mount_guard[0]:
            problems.append("mount guard must also check MODEL_STORAGE_DIR exists beneath the mount point")

    # 3. Lane definition filenames must match the unit's %i.env pattern.
    env_file_lines = unit_directives(sections, "Service", "EnvironmentFile")
    lane_line = [line for line in env_file_lines if "%i.env" in line]
    if not lane_line:
        problems.append("unit missing per-lane EnvironmentFile (%i.env)")
    else:
        for name in os.listdir(lane_dir) if os.path.isdir(lane_dir) else []:
            if name.endswith(".env") and name != "common.env":
                instance = name[:-4]
                if f"/{instance}.env" not in lane_line[0].replace("%i", instance):
                    problems.append(f"lane definition {name} does not match unit %i.env pattern")

    # 4. Compose ${VAR} references must have defaults or .env.example entries.
    compose_text = read_text(os.path.join(root, "examples/docker/compose.yaml"))
    docker_env = parse_env_file(os.path.join(root, "examples/docker/.env.example"))
    for var, modifier in re.findall(r"\$\{([A-Z_][A-Z0-9_]*)(:?[-?][^}]*)?\}", compose_text):
        if not modifier and var not in docker_env:
            problems.append(f"compose.yaml ${{{var}}} unresolved: no default, not in .env.example")
        elif "?" in modifier and var not in docker_env:
            problems.append(f"compose.yaml ${{{var}}} is required but not documented in .env.example")

    if problems:
        return fail("config-consistency", problems)
    return emit("config-consistency", "PASS",
                "unit/env contracts, mount-path synchronization, and compose references consistent")


CHECKS["config-consistency"] = check_config_consistency

# -------------------------------------------------- evidence track

EVIDENCE_ID_RE = re.compile(r"^(?:RC1-[RS]\d{2,3}|CMP7-\d{3}|NGC-\d{3}|"
                            r"REC[4578THN]-\d{2,3}|V80-\d{3}|DF2-\d{3}|"
                            r"MGG-\d{3}|"
                            # 2026-12-21 evidence-integration phase 2:
                            # recovery-series records (schema.md documents
                            # the RCV-<FAM>-nn namespace; collision-checked
                            # against every pre-existing id column).
                            r"RCV-[A-Z0-9]+-\d{2})$")
MEASUREMENT_ID_RE = re.compile(r"^M\d{3,}$")
# 2026-12-20 research-integrity extension: the three campaigns merged
# after the dataset freeze (Basalt v0.8.0 single-GPU era, DFlash2 domain
# adaptation, Muse Glimmer vs Qwen4) join the campaign vocabulary.
CAMPAIGN_VOCAB = {"DEC1-HISTORICAL", "DEC4-FLASHNEXT", "DEC5-QWEN4",
                  "DEC7-ENGINE-PACK", "DEC8-NEXTGEN", "NINFER-ERA",
                  "V080-SINGLE-GPU", "DF2-DOMAIN-ADAPT", "MGG-VS-QWEN4"}
CAMPAIGN_TOKENS = ("DEC1", "DEC4", "DEC5", "DEC7", "DEC8", "NINFER",
                   "V080", "DF2", "MGG")
VERIFICATION_CLASSES = {"MEASURED", "INDEPENDENTLY RE-DERIVED",
                        "HISTORICALLY DOCUMENTED", "DERIVED", "ESTIMATED",
                        "UNVERIFIED", "EXCLUDED"}
VERIFICATION_LEVELS = {"direct-open", "scout-cited", "scout-cited+spot",
                       "recomputed", "derived-arithmetic", "script-verified"}
UNIT_VOCAB = {"%", "B", "B/token", "GB/s", "GiB", "GB", "J", "kJ", "KB/token",
              "kWh", "MiB", "ms", "s", "tok/s", "us", "W", "Wh", "x",
              "codes (of 3)", "tasks (of 18)", "unit tests / solved",
              "tasks (of 12)", "codes", "sizes", "useful/h", "score",
              "J/token", "cells",
              # Phase 6J additions (schema.md documents each):
              "tokens", "tokens/draft", "C", "windows", "tasks", "count",
              "ms/window",
              # 2026-12-20 research-integrity additions (schema.md
              # documents each):
              "nats", "probes (of 7)", "probes (of 10)", "probes (of 2)",
              "tasks (of 16)", "checks (of 14)", "prompts (of 5)",
              # 2026-12-21 evidence-integration phase-2 additions
              # (schema.md documents each; source-honest measurement
              # units; the flag unit is categorical, not physical):
              "KiB/s", "lines", "samples", "gates passed (of 4)",
              "flag (1=true 0=false)"}
NONNUMERIC_UNITS = {"unit tests / solved"}
POWER_UNITS = {"W", "Wh", "J", "kJ", "kWh", "J/token"}
SCOPE_TOKENS = ("scope", "telemetry", "gpu", "wall", "configured", "limit",
                "estimate", "illustrative", "campaign", "recorded")
EVIDENCE_INDEX_COLS = ["evidence_id", "campaign", "purpose",
                       "verification_class", "limitations", "source_ref"]
MEASUREMENT_COLS = ["measurement_id", "evidence_id", "campaign", "metric",
                    "unit", "verification_class", "verification_level",
                    "source_ref"]
# Phase 6J additive columns (present since the 6J expansion; empty is allowed
# on every column except data_class, which is migrated for all rows).
MEASUREMENT_6J_COLS = ["data_class", "gpu_config", "gpu_scope", "concurrency",
                       "concurrency_semantics", "spec_config", "cache_state",
                       "stat_summary", "variability_sd", "comparison_class",
                       "telemetry_ref", "sampling_interval_s", "experiment_id"]
# 2026-12-20 research-integrity extension (schema.md: "Research-integrity
# metadata extension"): additive columns distinguishing model identity,
# quantization dimensions (weight vs KV-cache are NEVER merged), engine and
# serving configuration, hardware state, workload token accounting, and
# evaluation disposition. Empty = unrecorded; the explorer and exports
# surface the explicit unrecorded state rather than hiding rows.
MEASUREMENT_RI_COLS = [
    "model_family", "model_exact", "model_variant", "architecture",
    "total_params_b", "active_params_b", "variant_class", "pack_provider",
    "calibration_variant", "drafter_model",
    "weight_quant", "dense_quant", "kv_quant", "activation_quant",
    "drafter_quant",
    "engine_build", "serving_mode", "max_running_requests", "batch_config",
    "spec_method", "spec_width", "spec_depth", "tuning_config",
    "gpu_model", "gpu_count", "vram_capacity_mib", "pcie_config",
    "p2p_status", "power_limit_w", "hardware_tuning",
    "context_nominal", "context_actual_tokens", "output_tokens",
    "disposition",
]
RI_VOCABS = {
    "architecture": {"moe", "dense"},
    "variant_class": {"base", "fine-tune", "model-soup", "reconverted",
                      "section-transplant", "control"},
    "pack_provider": {"RadixArk", "engine-author", "Meta", "derived"},
    "calibration_variant": {"modelopt-calibrated", "error-feedback-gptq",
                            "nvfp4-qat-release", "unrecorded"},
    "drafter_model": {"dflash2-395m", "dflash2-395m-finetuned",
                      "dflash2-meta-assistant", "mtp", "none"},
    "weight_quant": {"nvfp4", "mxfp8"},
    "dense_quant": {"q6_k", "q8_0", "int8-row"},
    "kv_quant": {"int8", "fp16", "nvfp4"},
    "drafter_quant": {"bf16-raw", "q8_0-tensors"},
    "serving_mode": {"bench", "gate-serve", "serve"},
    "spec_method": {"dflash2", "mtp", "plain", "none", "suffix-drafts"},
    "gpu_model": {"RTX 5090"},
    "pcie_config": {"gen4-x16"},
    "p2p_status": {"patched-enabled"},
    "hardware_tuning": {"lact-nonstock"},
    "disposition": {"pass", "fail", "rejected", "not-promoted", "promoted",
                    "negative-result", "control"},
    "gpu_count": {"1", "2"},
}
RI_NUMERIC_COLS = ["total_params_b", "active_params_b",
                   "max_running_requests", "spec_width", "spec_depth",
                   "context_actual_tokens", "power_limit_w",
                   "vram_capacity_mib"]
DATA_CLASSES = {"empirical", "repetition", "telemetry-summary",
                "historical-reference", "synthetic"}
GPU_CONFIGS = {"single", "dual-peer", "dual-layer-split",
               "independent-instances", "n-a"}
GPU_SCOPES = {"gpu0", "gpu1", "gpu0+1", "n-a"}
CONCURRENCY_SEMANTICS = {"offered-slots", "active-slots", "stream-window",
                         "instances", "n-a"}
CACHE_STATES = {"cold", "warm", "mixed", "n-a"}
STAT_SUMMARIES = {"single", "median", "mean", "best-of-3", "2-run-mean",
                  "band", "window-aggregate", "recorded"}
COMPARISON_CLASSES = {"absolute", "equivalent-workload",
                      "controlled-single-variable", "context-scaling",
                      "hardware-scaling", "different-workload",
                      "historical-reference"}
# Observed telemetry sampling intervals (s), verified 2026-12-15 from raw
# timestamps: DEC5 ~1.001 per-GPU, DEC7 1.825 observed (the campaign's "1 Hz"
# was the CONFIGURED interval; correction C33), DEC8 1.000.
SAMPLING_INTERVALS_S = {"1.0", "1.001", "1.825", "1.000"}
CASE_STUDY_FILES = [
    "docs/performance/case-studies/dual-gpu-pcie-tradeoff.md",
    "docs/performance/case-studies/production-gate-case-study.md",
    "docs/performance/case-studies/one-million-context-single-gpu.md",
    "docs/performance/case-studies/quantization-and-efficiency.md",
]
# Phase 6J: the 15 research categories (mission §10) — all generated by
# docs/performance/categories/generate_categories.py; README must link all.
CATEGORY_FILES = [
    "docs/performance/categories/01-model-engine-comparisons.md",
    "docs/performance/categories/02-decode-throughput.md",
    "docs/performance/categories/03-prefill-throughput.md",
    "docs/performance/categories/04-single-vs-dual-gpu.md",
    "docs/performance/categories/05-context-length-scaling.md",
    "docs/performance/categories/06-quantization.md",
    "docs/performance/categories/07-speculative-decoding.md",
    "docs/performance/categories/08-concurrent-serving.md",
    "docs/performance/categories/09-gpu-power-consumption.md",
    "docs/performance/categories/10-vram-and-system-memory.md",
    "docs/performance/categories/11-quality-and-reliability.md",
    "docs/performance/categories/12-engine-upgrade-regressions.md",
    "docs/performance/categories/13-cpu-and-system-tuning.md",
    "docs/performance/categories/14-p2p-and-pcie.md",
    "docs/performance/categories/15-negative-inconclusive.md",
    "docs/performance/categories/16-whole-system-ac-wall-power.md",
]
FIXTURE_SUBCOMMANDS = ["summarize", "compare", "efficiency", "gate",
                       "report", "validate-records"]


def _read_csv_rows(path, check_id, problems):
    import csv as _csv
    if not os.path.isfile(path):
        problems.append(f"missing dataset file: {os.path.relpath(path, _REPO_ROOT[0])}")
        return None
    with open(path, newline="", encoding="utf-8") as handle:
        reader = _csv.DictReader(handle)
        rows = list(reader)
        fields = reader.fieldnames or []
    return rows, fields


_REPO_ROOT = [None]


def _is_number(text):
    try:
        float(str(text).replace(",", ""))
        return True
    except (TypeError, ValueError):
        return False


def _num(text):
    return float(str(text).replace(",", ""))


def check_evidence_dataset(root):
    """Schema, uniqueness, FK integrity, units, ranges, percent sanity,
    derivation labels, campaign disjointness, synthetic separation, and
    power-scope rules over docs/performance/data/*.csv."""
    _REPO_ROOT[0] = root
    problems = []
    idx_path = os.path.join(root, "docs/performance/data/evidence-index.csv")
    meas_path = os.path.join(root, "docs/performance/data/measurements.csv")
    loaded_idx = _read_csv_rows(idx_path, "evidence-dataset", problems)
    loaded_meas = _read_csv_rows(meas_path, "evidence-dataset", problems)
    if problems:
        return fail("evidence-dataset", problems)
    idx_rows, idx_fields = loaded_idx
    meas_rows, meas_fields = loaded_meas

    for col in EVIDENCE_INDEX_COLS:
        if col not in idx_fields:
            problems.append(f"evidence-index.csv missing column: {col}")
    for col in MEASUREMENT_COLS:
        if col not in meas_fields:
            problems.append(f"measurements.csv missing column: {col}")
    for col in MEASUREMENT_6J_COLS:
        if col not in meas_fields:
            problems.append(f"measurements.csv missing Phase 6J column: {col}")
    for col in MEASUREMENT_RI_COLS:
        if col not in meas_fields:
            problems.append(f"measurements.csv missing research-integrity "
                            f"column: {col}")
    if problems:
        return fail("evidence-dataset", problems)

    index_ids = {}
    for row in idx_rows:
        eid = (row.get("evidence_id") or "").strip()
        if not EVIDENCE_ID_RE.match(eid):
            problems.append(f"evidence-index: bad evidence_id {eid!r}")
            continue
        if eid in index_ids:
            problems.append(f"evidence-index: duplicate evidence_id {eid}")
        index_ids[eid] = row
        camp = (row.get("campaign") or "").strip()
        if camp not in CAMPAIGN_VOCAB:
            problems.append(f"{eid}: unknown campaign {camp!r}")
        vclass = (row.get("verification_class") or "").strip()
        if vclass not in VERIFICATION_CLASSES:
            problems.append(f"{eid}: unknown verification_class {vclass!r}")
        if not (row.get("source_ref") or "").strip():
            problems.append(f"{eid}: empty source_ref")

    meas_ids = set()
    _dup_seen = {}
    for row in meas_rows:
        mid = (row.get("measurement_id") or "").strip()
        eid = (row.get("evidence_id") or "").strip()
        metric = (row.get("metric") or "").strip()
        unit = (row.get("unit") or "").strip()
        value = (row.get("value") or "").strip()
        vmin = (row.get("value_min") or "").strip()
        vmax = (row.get("value_max") or "").strip()
        vclass = (row.get("verification_class") or "").strip()
        vlevel = (row.get("verification_level") or "").strip()
        camp = (row.get("campaign") or "").strip()
        derivation = (row.get("derivation") or "").strip()
        limits = (row.get("limitations") or "").strip()

        if not MEASUREMENT_ID_RE.match(mid):
            problems.append(f"measurements: bad measurement_id {mid!r}")
        elif mid in meas_ids:
            problems.append(f"measurements: duplicate measurement_id {mid}")
        meas_ids.add(mid)
        if eid not in index_ids:
            problems.append(f"{mid}: dangling evidence_id {eid!r}")
            continue
        if camp and camp != index_ids[eid].get("campaign", ""):
            problems.append(f"{mid}: campaign {camp!r} != evidence record "
                            f"{index_ids[eid].get('campaign')!r}")
        if camp == "SYNTHETIC-FIXTURE" or eid.startswith("SYNTH"):
            problems.append(f"{mid}: synthetic data in the measured dataset "
                            "(fixtures belong in bench/fixtures only)")
        if vclass not in VERIFICATION_CLASSES:
            problems.append(f"{mid}: unknown verification_class {vclass!r}")
        if vlevel not in VERIFICATION_LEVELS:
            problems.append(f"{mid}: unknown verification_level {vlevel!r}")
        if unit not in UNIT_VOCAB:
            problems.append(f"{mid}: unknown unit {unit!r}")
        if vclass == "DERIVED" and not derivation:
            problems.append(f"{mid}: DERIVED row without derivation arithmetic")

        # value/range sanity
        has_range = bool(vmin or vmax)
        if has_range and value:
            problems.append(f"{mid}: cannot carry both value and value_min/max")
        if not value and not (vmin and vmax):
            problems.append(f"{mid}: row carries neither value nor a "
                            "complete value_min/value_max range")
        for label, text in (("value", value), ("value_min", vmin),
                            ("value_max", vmax)):
            if not text:
                continue
            if unit in NONNUMERIC_UNITS:
                continue
            if not _is_number(text):
                problems.append(f"{mid}: {label} {text!r} not numeric "
                                f"(unit {unit!r})")
        if has_range:
            if vmin and vmax and _is_number(vmin) and _is_number(vmax):
                if _num(vmin) > _num(vmax):
                    problems.append(f"{mid}: value_min > value_max")
            if not (vmin and vmax):
                problems.append(f"{mid}: range needs both value_min and value_max")

        # percent sanity (value or range endpoints)
        if unit.startswith("%"):
            metric_l = metric.lower()
            for text in (value, vmin, vmax):
                if not text or not _is_number(text):
                    continue
                v = _num(text)
                # "degradation" is a signed-delta family: a degradation
                # percent may legitimately be negative (2026-12-21 review;
                # published negative deltas already use delta-family names).
                if any(k in metric_l for k in ("delta", "change", "deficit",
                                                 "loss", "gain", "regression",
                                                 "improvement", "degradation")):
                    if v < -100:
                        problems.append(f"{mid}: delta percent {v} below -100")
                elif any(k in metric_l for k in ("pct", "share", "acceptance",
                                               "reuse", "hit")):
                    if not (0 <= v <= 100):
                        problems.append(f"{mid}: share-like percent {v} outside 0..100")
                elif not (-1000 < v < 100000):
                    problems.append(f"{mid}: percent {v} implausible")

        # incompatible-baseline guard (cross-campaign splicing)
        baseline = (row.get("baseline") or "").strip()
        row_camp_tok = camp.split("-")[0] if camp else ""
        for tok in CAMPAIGN_TOKENS:
            if tok in baseline.upper() and row_camp_tok and tok != row_camp_tok:
                problems.append(f"{mid}: baseline references campaign {tok} "
                                f"but row campaign is {camp!r} "
                                "(incompatible baseline)")

        # power/energy dimensional consistency + scope labeling
        metric_l = metric.lower()
        if ("power" in metric_l or metric_l.endswith("_w")) and unit != "W":
            problems.append(f"{mid}: power metric with unit {unit!r} (must be W)")
        if ("energy" in metric_l or "_wh" in metric_l or "j_per" in metric_l
                or metric_l.endswith("_j")):
            if any(k in metric_l for k in ("delta", "pct", "change")):
                pass  # a percentage OF energy: unit % handled above
            elif unit not in {"Wh", "J", "kJ", "kWh", "J/token"}:
                problems.append(f"{mid}: energy metric with unit {unit!r}")
        if unit in POWER_UNITS:
            limits_l = limits.lower()
            if not limits:
                problems.append(f"{mid}: power/energy row without scope "
                                "labeling (limitations empty)")
            elif not any(tok in limits_l for tok in SCOPE_TOKENS):
                problems.append(f"{mid}: power/energy row limitations lack a "
                                "measurement-scope label")

        # energy conversion arithmetic in derivations (3600 / 3.6e6 factors)
        for m in re.finditer(r"([\d][\d.,]*)\s*J\s*=\s*([\d][\d.,]*)\s*kWh",
                             derivation):
            j_val, kwh_val = _num(m.group(1)), _num(m.group(2))
            if j_val and kwh_val == 0:
                problems.append(f"{mid}: J->kWh conversion divides by "
                                f"zero: {derivation!r}")
            elif j_val and abs(j_val / kwh_val - 3.6e6) > 1.0:
                problems.append(f"{mid}: J->kWh conversion off: {derivation!r}")
        for m in re.finditer(r"([\d][\d.,]*)\s*Wh\s*=\s*([\d][\d.,]*)\s*J",
                             derivation):
            wh_val, j_val = _num(m.group(1)), _num(m.group(2))
            if wh_val and j_val == 0:
                problems.append(f"{mid}: Wh->J conversion divides by "
                                f"zero: {derivation!r}")
            elif wh_val and abs(j_val / wh_val - 3600.0) > 0.5:
                problems.append(f"{mid}: Wh->J conversion off: {derivation!r}")

        # ---- Phase 6J additive-column checks ----
        data_class = (row.get("data_class") or "").strip()
        if not data_class:
            problems.append(f"{mid}: empty data_class (every row carries one)")
        elif data_class not in DATA_CLASSES:
            problems.append(f"{mid}: unknown data_class {data_class!r}")
        gpu_config = (row.get("gpu_config") or "").strip()
        if gpu_config and gpu_config not in GPU_CONFIGS:
            problems.append(f"{mid}: unknown gpu_config {gpu_config!r}")
        gpu_scope = (row.get("gpu_scope") or "").strip()
        if gpu_scope and gpu_scope not in GPU_SCOPES:
            problems.append(f"{mid}: unknown gpu_scope {gpu_scope!r}")
        conc = (row.get("concurrency") or "").strip()
        if conc and not re.fullmatch(r"\d+", conc):
            problems.append(f"{mid}: concurrency {conc!r} not an integer")
        conc_sem = (row.get("concurrency_semantics") or "").strip()
        if conc_sem and conc_sem not in CONCURRENCY_SEMANTICS:
            problems.append(f"{mid}: unknown concurrency_semantics "
                            f"{conc_sem!r}")
        if conc_sem and conc_sem != "n-a" and not conc:
            problems.append(f"{mid}: concurrency_semantics {conc_sem!r} "
                            "without a concurrency count")
        cache_state = (row.get("cache_state") or "").strip()
        if cache_state and cache_state not in CACHE_STATES:
            problems.append(f"{mid}: unknown cache_state {cache_state!r}")
        stat_summary = (row.get("stat_summary") or "").strip()
        if stat_summary and stat_summary not in STAT_SUMMARIES:
            problems.append(f"{mid}: unknown stat_summary {stat_summary!r}")
        vsd = (row.get("variability_sd") or "").strip()
        if vsd:
            if not _is_number(vsd) or _num(vsd) < 0:
                problems.append(f"{mid}: variability_sd {vsd!r} not a "
                                "non-negative number")
        cclass = (row.get("comparison_class") or "").strip()
        if cclass and cclass not in COMPARISON_CLASSES:
            problems.append(f"{mid}: unknown comparison_class {cclass!r}")
        samp = (row.get("sampling_interval_s") or "").strip()
        if samp:
            if not _is_number(samp) or _num(samp) <= 0:
                problems.append(f"{mid}: sampling_interval_s {samp!r} not a "
                                "positive number")
            elif samp not in SAMPLING_INTERVALS_S:
                problems.append(f"{mid}: sampling_interval_s {samp!r} not an "
                                "era-verified interval (DEC5 ~1.001, DEC7 "
                                "1.825 observed per C33, DEC8 1.000)")
        exp_id = (row.get("experiment_id") or "").strip()
        if exp_id and not re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)*", exp_id):
            problems.append(f"{mid}: experiment_id {exp_id!r} not a stable "
                            "UPPER-SLUG")
        if vlevel == "script-verified":
            if not exp_id:
                problems.append(f"{mid}: script-verified row without "
                                "experiment_id")
            if data_class and data_class != "empirical":
                problems.append(f"{mid}: script-verified measurement row "
                                f"carries data_class {data_class!r}")
        # ---- 2026-12-20 research-integrity column checks ----
        for col, vocab in RI_VOCABS.items():
            val = (row.get(col) or "").strip()
            if val and val not in vocab:
                problems.append(f"{mid}: {col} {val!r} outside the "
                                "documented research-integrity vocabulary")
        for col in RI_NUMERIC_COLS:
            val = (row.get(col) or "").strip()
            if val and not _is_number(val):
                problems.append(f"{mid}: {col} {val!r} not numeric")
        # quantization-dimension separation: the recorded free-text
        # configuration and the structured columns must agree, and weight
        # vs KV-cache quantization are never merged into one field.
        ql = (row.get("quantization") or "").lower()
        wq = (row.get("weight_quant") or "").strip()
        kvq = (row.get("kv_quant") or "").strip()
        if "mxfp8 experts" in ql and wq and wq != "mxfp8":
            problems.append(f"{mid}: weight_quant {wq!r} contradicts the "
                            "recorded MXFP8 experts configuration")
        if "nvfp4 experts" in ql and wq and wq != "nvfp4":
            problems.append(f"{mid}: weight_quant {wq!r} contradicts the "
                            "recorded NVFP4 experts configuration")
        if re.search(r"kv int8", ql) and kvq and kvq != "int8":
            problems.append(f"{mid}: kv_quant {kvq!r} contradicts the "
                            "recorded KV int8 configuration")
        if re.search(r"kv fp16", ql) and kvq and kvq != "fp16":
            problems.append(f"{mid}: kv_quant {kvq!r} contradicts the "
                            "recorded KV fp16 configuration")
        if re.search(r"kv nvfp4", ql) and kvq and kvq != "nvfp4":
            problems.append(f"{mid}: kv_quant {kvq!r} contradicts the "
                            "recorded KV nvfp4 configuration")
        # duplicate-ingestion guard: rows identical across ALL config-
        # distinguishing fields are double-ingestions. The key includes
        # gpu_config, gpu_scope, quantization, engine_version, concurrency,
        # spec_config, cache_state, and baseline so legitimately distinct
        # rows (GPU0 vs GPU1 peaks; single vs pass-2 families; A vs C
        # engines; int8 vs fp16) are NOT false-flagged, while a true
        # double-ingestion of the same logical measurement is caught.
        dup_key = (camp, exp_id, metric,
                   (row.get("workload") or "").strip(),
                   (row.get("context_length") or "").strip(), unit,
                   (row.get("gpu_config") or "").strip(),
                   (row.get("gpu_scope") or "").strip(),
                   (row.get("quantization") or "").strip(),
                   (row.get("engine_version") or "").strip(),
                   (row.get("concurrency") or "").strip(),
                   (row.get("spec_config") or "").strip(),
                   (row.get("cache_state") or "").strip(),
                   (row.get("baseline") or "").strip(),
                   # 2026-12-21 identity-contract extension: tuning_config
                   # carries engine-flag / worker-count conditions (e.g. the
                   # DEC5 cpu-workers sweep); identical values across
                   # distinct tuning configurations are distinct
                   # measurements, not double-ingestions.
                   (row.get("tuning_config") or "").strip(),
                   value or f"{vmin}..{vmax}")
        # Count-unit rows are harness diagnostic counters (overlap_pairs,
        # errors, window/task counts); identical values across config
        # variants (e.g. DEC7 2-slot vs 8-slot) are expected, not
        # double-ingestions. The duplicate guard applies to primary
        # measurements (non-count units).
        if exp_id and unit != "count":
            if dup_key in _dup_seen:
                problems.append(f"{mid}: duplicate measurement key "
                                f"{dup_key!r} (also {_dup_seen[dup_key]})")
            else:
                _dup_seen[dup_key] = mid

    if problems:
        return fail("evidence-dataset", problems)
    return emit("evidence-dataset", "PASS",
                f"{len(index_ids)} evidence records, {len(meas_rows)} "
                "measurements: schema/uniqueness/units/ranges/derivations ok")


# ---- 2026-12-20 research-integrity integration contract ------------------
RI_CAMPAIGNS = ("V080-SINGLE-GPU", "DF2-DOMAIN-ADAPT", "MGG-VS-QWEN4")


def _ri_fnum(x):
    """Mirror of integrate_recent_campaigns.fnum (recorded precision)."""
    if isinstance(x, bool):
        return "1" if x else "0"
    if isinstance(x, int):
        return str(x)
    fx = float(x)
    if fx.is_integer():
        return str(int(fx))
    return repr(fx)


def _ri_bench_fields():
    """campaign-JSON bench field -> (metric, unit, context-field)."""
    m = {}
    for d in ("16384", "32768", "65536", "131072", "262144", "524288"):
        m[f"pp{d}_tps"] = ("prefill_tps", "tok/s", d)
    for fx in ("conv", "struct", "prose"):
        m[f"tg_{fx}_tps"] = ("decode_tps_" + fx, "tok/s", None)
        m[f"tg_{fx}_acc"] = ("accept_pct_" + fx, "%", None)
        m[f"tg_{fx}_dlen"] = ("draft_len_" + fx, "tokens/draft", None)
    m["peak_vram_mib"] = ("vram_peak_mib", "MiB", None)
    m["peak_power_w"] = ("power_peak_w", "W", None)
    m["avg_power_w"] = ("power_avg_w", "W", None)
    m["peak_temp_c"] = ("temp_peak_c", "C", None)
    m["ready_s"] = ("ready_s", "s", None)
    return m


def check_dataset_integration(root):
    """The 2026-12-20 integration contract over the canonical dataset:
    every campaign JSON record's values are present in the CSVs
    (re-derivation), every new-era campaign is discoverable, model /
    variant classification is consistent, DERIVED arithmetic identities
    recompute, and the generated explorer payload carries the full
    canonical field surface (so every known model/quantization appears
    in the runtime-derived filters)."""
    import csv
    import json
    problems = []
    data_dir = os.path.join(root, "docs/performance/data")
    meas_path = os.path.join(data_dir, "measurements.csv")
    idx_path = os.path.join(data_dir, "evidence-index.csv")
    tel_path = os.path.join(data_dir, "telemetry-summaries.csv")
    expl_path = os.path.join(root, "docs/performance/explorer",
                             "index.html")
    for p in (meas_path, idx_path, tel_path, expl_path):
        if not os.path.isfile(p):
            problems.append(f"dataset-integration: missing {p}")
    if problems:
        return fail("dataset-integration", problems)

    def jload(name):
        with open(os.path.join(data_dir, name), encoding="utf-8") as fh:
            return json.load(fh)

    with open(meas_path, newline="", encoding="utf-8") as fh:
        meas = list(csv.DictReader(fh))
    with open(idx_path, newline="", encoding="utf-8") as fh:
        evid = list(csv.DictReader(fh))
    with open(tel_path, newline="", encoding="utf-8") as fh:
        tels = list(csv.DictReader(fh))

    def has(eid=None, exp=None, metric=None, value=None, unit=None,
            context=None, campaign=None):
        for r in meas:
            if eid is not None and r.get("evidence_id") != eid:
                continue
            if exp is not None and r.get("experiment_id") != exp:
                continue
            if campaign is not None and r.get("campaign") != campaign:
                continue
            if metric is not None and r.get("metric") != metric:
                continue
            if value is not None and r.get("value") != value:
                continue
            if unit is not None and r.get("unit") != unit:
                continue
            if context is not None and r.get("context_length") != context:
                continue
            return r
        return None

    # 1. campaign discoverability -----------------------------------------
    for camp in RI_CAMPAIGNS:
        if not any(r.get("campaign") == camp for r in evid):
            problems.append(f"campaign {camp}: no evidence record "
                            "(not discoverable)")
        if not any(r.get("campaign") == camp for r in meas):
            problems.append(f"campaign {camp}: no measurement row "
                            "(not discoverable)")

    # 2. campaign JSON re-derivation ---------------------------------------
    fields = _ri_bench_fields()

    def check_bench(rec, eid, exp, label):
        for key, (metric, unit, ctx) in fields.items():
            if key not in rec:
                continue
            if not has(eid=eid, exp=exp, metric=metric,
                       value=_ri_fnum(rec[key]), unit=unit, context=ctx):
                problems.append(f"{label}: {key}={rec[key]!r} not found "
                                f"as {metric} ({unit}) under {eid}/"
                                f"{exp} — canonical value missing or "
                                "tampered")

    j_single = jload("basalt-v0.8.0-single-gpu.json")
    for rec in j_single:
        check_bench(rec, "V80-001", "V080-MATRIX",
                    f"v0.8.0 matrix run {rec.get('run_id')}")
    j_tuning = jload("basalt-v0.8.0-lossless-tuning.json")
    for rec in j_tuning:
        check_bench(rec, "V80-002", "V080-TUNING",
                    f"tuning run {rec.get('run_id')}")
    j_rc = jload("basalt-v0.8.0-radixark-reconvert.json")
    check_bench(j_rc["bench_reconvert"]["record"], "V80-004",
                "V080-RECONVERT", "re-conversion bench")
    j_7of7 = jload("basalt-v0.8.0-radixark-7of7.json")
    check_bench(j_7of7["speed"]["v1_bench"], "V80-006", "V080-V1-BENCH",
                "v1-gguf bench")

    # gate + negative-result records
    for val in ("7", "6"):
        if not has(eid="V80-003", metric="tool_probe_passed", value=val):
            problems.append(f"V80-003: tool-probe result {val}/7 missing")
    if not has(eid="V80-003", metric="acceptance_functional_passed",
               value="14"):
        problems.append("V80-003: 14/14 functional acceptance missing")
    if not has(eid="V80-003", metric="tool_probe_P3_multistep_passed",
               value="0"):
        problems.append("V80-003: official-pack P3 failure record missing")
    if not has(eid="V80-005", metric="winner_variants_passed", value="0"):
        problems.append("V80-005: 7-of-7 no-winner record missing")
    for pct in ("24.37", "98.49", "2.74"):
        if not has(eid="V80-005", metric="section_diff_differing_pct",
                   value=pct):
            problems.append(f"V80-005: section diff {pct}% missing")
    if not has(eid="V80-004", metric="hypothesis_reliability_transfer",
               value="0"):
        problems.append("V80-004: reliability-refuted verdict missing")

    j_df2 = jload("dflash2-domain-adaptation.json")
    for m in j_df2["phase26_model_soup_pareto"]:
        for key in ("mid_loop_t06", "mid_loop_t0", "end_of_user_t06",
                    "end_of_user_t0"):
            if not has(exp="DF2-SOUP",
                       metric="heldout_tps_" + key,
                       value=_ri_fnum(m[key])):
                problems.append(f"DF2-SOUP {m['model']}: heldout "
                                f"{key}={m[key]} missing")
        for fx in ("prose", "conv", "struct"):
            if not has(exp="DF2-SOUP", metric="decode_tps_" + fx,
                       value=_ri_fnum(m[f"tg_{fx}_tps"])):
                problems.append(f"DF2-SOUP {m['model']}: tg_{fx} missing")
    for run in j_df2["basalt_v010_verification"]["runs"]:
        if not has(exp="DF2-V010", metric="prefill_tps", context="16384",
                   value=_ri_fnum(run["pp16384_tps"])):
            problems.append(f"DF2-V010 {run['pack']}: pp16384 missing")
        for fx in ("conv", "struct", "prose"):
            if not has(exp="DF2-V010", metric="decode_tps_" + fx,
                       value=_ri_fnum(run[f"tg_{fx}_tps"])):
                problems.append(f"DF2-V010 {run['pack']}: tg_{fx} missing")
    for delta in ("+6.7", "+8.2", "+6.3"):
        if not has(metric="decode_tps_delta_vs_v080_stock_pct",
                   value=delta):
            problems.append(f"DF2: v0.10.0 engine speedup {delta}% missing")
    e2e_metrics = {
        "+71.3": "prefill_tps_delta_end_to_end_pct",
        "+31.7": "decode_tps_delta_end_to_end_struct_pct",
        "+25.0": "decode_tps_delta_end_to_end_conv_pct",
        "+22.2": "decode_tps_delta_end_to_end_prose_pct",
    }
    for delta, metric in e2e_metrics.items():
        if not has(metric=metric, value=delta):
            problems.append(f"DF2: end-to-end gain {delta}% missing")
    for delta in ("-16.7", "-14.5", "-37.4"):
        if not has(metric="decode_tps_regression_vs_stock_pct",
                   value=delta):
            problems.append(f"DF2: phase-2 regression {delta}% missing")
    if not has(metric="heldout_end_of_user_t0_regression_pct",
               value="-15.8"):
        problems.append("DF2: phase-2 held-out regression -15.8% missing")

    j_mgg = jload("muse-glimmer-vs-qwen4.json")
    res = j_mgg["muse_glimmer_results"]
    for letter in ("A", "B", "C"):
        r = res[f"arm_{letter}"]
        for depth, val in r["pp_tok_s"].items():
            if not has(eid="MGG-002", metric="prefill_tps",
                       context=str(depth), value=_ri_fnum(val)):
                problems.append(f"MGG-002 arm {letter}: pp{depth} missing")
        for fx in ("conv", "struct", "prose"):
            t = r[f"tg_{fx}"]
            if not has(eid="MGG-002", metric="decode_tps_" + fx,
                       value=_ri_fnum(t["tok_s"])):
                problems.append(f"MGG-002 arm {letter}: tg_{fx} missing")
            if int(j_mgg["bench_protocol"]["arms"]
                   [0]["spec"]) and letter != "C":
                if not has(eid="MGG-002", metric="accept_pct_" + fx,
                           value=_ri_fnum(t["accept_pct"])):
                    problems.append(f"MGG-002 arm {letter}: accept_{fx} "
                                    "missing")
    for letter, samples in (("A", 55), ("B", 352), ("C", 119)):
        t = res["telemetry_summary"][f"arm_{letter}"]
        row = next((x for x in tels
                    if x.get("telemetry_id") == f"TELMGG-{letter}"), None)
        if row is None:
            problems.append(f"MGG-003: telemetry window TELMGG-{letter} "
                            "missing")
            continue
        if row.get("samples") != str(samples):
            problems.append(f"TELMGG-{letter}: samples {row.get('samples')}"
                            f" != {samples}")
        if row.get("avg_w") != _ri_fnum(t["power_draw_w"]["mean"]):
            problems.append(f"TELMGG-{letter}: avg_w drift")
        if row.get("max_w") != _ri_fnum(t["power_draw_w"]["max"]):
            problems.append(f"TELMGG-{letter}: max_w drift")
    deep = j_mgg["deep_eval"]
    for key in ("muse_glimmer_15_30b", "qwen4_35b_a3b_soup50"):
        blk = deep[key]
        if not has(exp="MGG-EVAL", metric="eval_tasks_passed",
                   value=str(blk["eval_passed"])):
            problems.append(f"MGG-005 {key}: eval score missing")
        for cell in blk["concurrency"]:
            # aggregate rows carry the concurrency column, not the
            # context column; match on value + concurrency.
            ok = any(
                r.get("metric") == "aggregate_tps"
                and r.get("value") == _ri_fnum(cell["agg_tok_s"])
                and r.get("concurrency") == str(cell["concurrency"])
                and r.get("experiment_id") == "MGG-CONCURRENCY"
                for r in meas)
            if not ok:
                problems.append(
                    f"MGG-006 {key} c={cell['concurrency']}: "
                    f"aggregate {cell['agg_tok_s']} missing")
        for n in blk["niah"]:
            if not has(exp="MGG-NIAH", metric="niah_retrieval_wall_s",
                       value=_ri_fnum(n["wall_s"])):
                problems.append(f"MGG-007 {key} {n['target_k']}K: wall "
                                "missing")
            if not has(exp="MGG-NIAH", metric="prompt_tokens",
                       value=str(n["prompt_tokens"])):
                problems.append(f"MGG-007 {key} {n['target_k']}K: actual "
                                "token count missing")

    # actual-token column coverage (the nominal-vs-actual rule)
    actual = {r.get("context_actual_tokens", "") for r in meas}
    for need in ("26473", "105340", "210473", "420762", "27489",
                 "109786", "219490"):
        if need not in actual:
            problems.append(f"MGG-007: actual token count {need} missing "
                            "from context_actual_tokens")
    if not has(exp="MGG-RELIABILITY", metric="tool_probe_passed",
               value="5"):
        problems.append("MGG-008: strict 5/7 tool-suite record missing")
    if not has(exp="MGG-RELIABILITY", metric="vision_probes_passed",
               value="2"):
        problems.append("MGG-008: vision 2/2 record missing")

    # 3. DERIVED arithmetic identities recompute ----------------------------
    ratio_re = re.compile(
        r"([+-]?[\d,]+(?:\.\d+)?)\s*/\s*([+-]?[\d,]+(?:\.\d+)?)"
        r"\s*-\s*1\s*=\s*([+-][\d.]+)\s*%")
    sub_re = re.compile(r"([+-]?[\d,]+)\s*-\s*([\d,]+)\s*=\s*"
                        r"([+-][\d,]+)")
    checked = 0
    for r in meas:
        if r.get("verification_class") != "DERIVED":
            continue
        deriv = r.get("derivation", "") or ""
        m = ratio_re.search(deriv)
        if m:
            a = float(m.group(1).replace(",", ""))
            b = float(m.group(2).replace(",", ""))
            x = float(m.group(3))
            if b != 0 and abs((a / b - 1) * 100 - x) > 0.051:
                problems.append(f"{r.get('measurement_id')}: derivation "
                                f"{m.group(0)!r} does not recompute "
                                f"({(a / b - 1) * 100:+.2f}% vs {x:+.2f}%)")
            checked += 1
            continue
        m = sub_re.search(deriv)
        if m:
            a = int(m.group(1).replace(",", ""))
            b = int(m.group(2).replace(",", ""))
            c = int(m.group(3).replace(",", ""))
            if a - b != c:
                problems.append(f"{r.get('measurement_id')}: derivation "
                                f"{m.group(0)!r} does not recompute "
                                f"({a - b} != {c})")
            checked += 1

    # 4. model / variant classification consistency -------------------------
    for r in meas:
        mid = r.get("measurement_id", "?")
        fam = (r.get("model_family") or "").strip()
        arch = (r.get("architecture") or "").strip()
        if fam == "Qwen4-35B-A3B":
            if arch != "moe" or r.get("total_params_b") != "35" \
                    or r.get("active_params_b") != "3":
                problems.append(f"{mid}: Qwen4 row misclassified "
                                f"(arch={arch!r})")
        elif fam == "Muse-Glimmer-1.5-30B":
            if arch != "dense" or r.get("total_params_b") != "30":
                problems.append(f"{mid}: Muse row misclassified "
                                f"(arch={arch!r})")
        elif fam == "Qwen3.8-FlashNext":
            if arch:
                problems.append(f"{mid}: FlashNext architecture recorded "
                                "though unrecorded in campaign artifacts")
        mv = (r.get("model_variant") or "").strip()
        vc = (r.get("variant_class") or "").strip()
        if mv.startswith("soup") and vc != "model-soup":
            problems.append(f"{mid}: soup variant {mv} not classified "
                            f"model-soup (got {vc!r})")
        if "reconvert" in mv and vc != "reconverted":
            problems.append(f"{mid}: reconvert variant not classified")
        if "7of7-var" in mv and vc != "section-transplant":
            problems.append(f"{mid}: transplant variant not classified")
        if (r.get("disposition") or "") == "control" \
                and "v0.7.1" not in (r.get("engine_version") or ""):
            problems.append(f"{mid}: control disposition without a "
                            "v0.7.1 engine version")

    # 5. explorer payload field coverage ------------------------------------
    with open(expl_path, encoding="utf-8") as fh:
        etext = fh.read()
    m6 = re.search(
        r'<script type="application/json" id="explorer-data">(.*?)</script>',
        etext, re.S)
    if not m6:
        problems.append("explorer payload script tag not found")
    else:
        payload = json.loads(m6.group(1).replace("<\\/", "</"))
        pfields = payload.get("fields", [])
        need_fields = set(MEASUREMENT_COLS + MEASUREMENT_6J_COLS
                          + MEASUREMENT_RI_COLS)
        missing = need_fields - set(pfields)
        if missing:
            problems.append(f"explorer payload missing canonical fields: "
                            f"{sorted(missing)[:6]}")
        meta = payload.get("meta", {})
        if meta.get("measurement_count") != len(meas):
            problems.append("explorer payload measurement_count drift")
        if meta.get("evidence_count") != len(evid):
            problems.append("explorer payload evidence_count drift")
        # every known classification value must be reachable in the
        # payload (the runtime filter options derive from it)
        if pfields:
            for col in ("model_family", "model_exact", "model_variant",
                        "weight_quant", "kv_quant", "architecture",
                        "disposition", "engine_version"):
                if col not in pfields:
                    continue
                ci = pfields.index(col)
                payload_vals = {row[ci] for row in payload.get(
                    "measurements", []) if ci < len(row)}
                csv_vals = {(r.get(col) or "").strip() for r in meas}
                csv_vals.discard("")
                gap = csv_vals - payload_vals
                if gap:
                    problems.append(f"explorer payload missing values for "
                                    f"{col}: {sorted(gap)[:5]}")

    if problems:
        return fail("dataset-integration", problems)
    return emit("dataset-integration", "PASS",
                f"{len(evid)} evidence records / {len(meas)} measurements: "
                "campaign re-derivation, classification consistency, "
                f"derived arithmetic ({checked} identities), and explorer "
                "payload coverage ok")


CHECKS["dataset-integration"] = check_dataset_integration

def check_claim_references(root):
    """Every evidence/measurement ID cited in public docs must resolve;
    V-row (private audit scheme) citations are rejected."""
    problems = []
    idx_path = os.path.join(root, "docs/performance/data/evidence-index.csv")
    meas_path = os.path.join(root, "docs/performance/data/measurements.csv")
    if not os.path.isfile(idx_path) or not os.path.isfile(meas_path):
        return fail("claim-references",
                    ["dataset files missing (run evidence-dataset for detail)"])
    import csv as _csv
    with open(idx_path, newline="", encoding="utf-8") as handle:
        idx_ids = {r["evidence_id"] for r in _csv.DictReader(handle)}
    with open(meas_path, newline="", encoding="utf-8") as handle:
        meas_ids = {r["measurement_id"] for r in _csv.DictReader(handle)}
    token_re = re.compile(r"\b(?:RC1-[RSV]\d{2,3}|CMP7-\d{3}|NGC-\d{3}|"
                          r"REC[4578THN]-\d{2,3}|V80-\d{3}|DF2-\d{3}|"
                          r"MGG-\d{3}|M\d{3,})\b")
    checked = 0
    targets = ["README.md", "bench/README.md", "docs/reproducing.md"]
    for rel in repo_files(root, "docs/performance", (".md",)):
        targets.append(rel)
    for rel in targets:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        text = strip_code_fences(read_text(path))
        for match in token_re.finditer(text):
            token = match.group(0)
            checked += 1
            if token.startswith("RC1-V"):
                problems.append(f"{rel}: cites private-audit scheme {token}; "
                                "cite shipped dataset IDs (RC1-R/RC1-S)")
            elif token.startswith("M") and token[1:].isdigit():
                if token not in meas_ids:
                    problems.append(f"{rel}: dangling measurement ref {token}")
            elif token.startswith(("RC1-", "CMP7-", "NGC-", "REC")):
                if token not in idx_ids:
                    problems.append(f"{rel}: dangling evidence ref {token}")
    if problems:
        return fail("claim-references", problems)
    return emit("claim-references", "PASS",
                f"{checked} evidence/measurement citation(s) resolve")


def check_tp_claims(root):
    """Tensor-parallelism mentions must be guarded (no/never/zero/rejected/
    evaluated/absent/lack) within 300 chars - no unsupported TP claims."""
    problems = []
    guard_tokens = ("no ", "never", "not ", "zero", "reject", "evaluat",
                    "absent", "lack", "without", "none")
    targets = ["README.md"]
    for rel in repo_files(root, "docs/performance", (".md",)):
        targets.append(rel)
    for rel in targets:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        text = strip_code_fences(read_text(path))
        for match in re.finditer(r"[Tt]ensor.?[Pp]arallel", text):
            window = text[max(0, match.start() - 300):match.end() + 300].lower()
            if not any(tok in window for tok in guard_tokens):
                problems.append(f"{rel}: unguarded tensor-parallel mention "
                                f"near {match.group(0)!r}")
    if problems:
        return fail("tp-claims", problems)
    return emit("tp-claims", "PASS", "tensor-parallel mentions guarded")


def check_chart_data(root):
    """Chart-data CSVs parse, carry non-empty source references, and chart
    SVGs are script-free with accessibility elements."""
    problems = []
    data_dir = os.path.join(root, "docs/performance/data/chart-data")
    charts_dir = os.path.join(root, "docs/performance/charts")
    if not os.path.isdir(data_dir):
        return fail("chart-data", ["docs/performance/data/chart-data missing"])
    csv_count = 0
    for name in sorted(os.listdir(data_dir)):
        if not name.endswith(".csv"):
            continue
        csv_count += 1
        path = os.path.join(data_dir, name)
        try:
            with open(path, newline="", encoding="utf-8") as handle:
                import csv as _csv
                reader = _csv.DictReader(handle)
                fields = reader.fieldnames or []
                rows = list(reader)
        except Exception as exc:
            problems.append(f"{name}: parse error {exc!r}")
            continue
        src_col = next((c for c in fields if "source" in c.lower()), None)
        if src_col is None:
            problems.append(f"{name}: no source column")
            continue
        for i, row in enumerate(rows, 2):
            if not (row.get(src_col) or "").strip():
                problems.append(f"{name}:{i}: empty source reference")
    if not os.path.isdir(charts_dir):
        problems.append("docs/performance/charts missing")
    else:
        svg_count = 0
        for name in sorted(os.listdir(charts_dir)):
            if not name.endswith(".svg"):
                continue
            svg_count += 1
            text = read_text(os.path.join(charts_dir, name))
            if "<title" not in text or "<desc" not in text:
                problems.append(f"charts/{name}: missing <title>/<desc> "
                                "accessibility elements")
            if re.search(r"<script|onload=|onerror=", text, re.IGNORECASE):
                problems.append(f"charts/{name}: script content not allowed")
        if svg_count == 0:
            problems.append("charts/: no SVG charts present")
        # registry enforcement: every committed chart SVG must appear in
        # the generate.py CHARTS registry, and every registry entry must
        # have a committed SVG; an orphan SVG would never be regenerated
        # or byte-checked by the regeneration gate
        gen_path = os.path.join(charts_dir, "generate.py")
        if os.path.isfile(gen_path):
            registry = set(re.findall(r'\("([A-Za-z0-9_.-]+\.svg)"',
                                      read_text(gen_path)))
            on_disk = {n for n in os.listdir(charts_dir) if n.endswith(".svg")}
            orphans = sorted(on_disk - registry)
            missing = sorted(registry - on_disk)
            if orphans:
                problems.append("chart SVGs absent from generate.py CHARTS "
                                f"registry: {orphans}")
            if missing:
                problems.append("generate.py CHARTS entries without a "
                                "committed SVG: " + str(missing))
    if csv_count == 0:
        problems.append("chart-data/: no CSV files present")
    if problems:
        return fail("chart-data", problems)
    return emit("chart-data", "PASS",
                f"{csv_count} chart-data CSV(s) sourced; chart SVGs "
                "registry-consistent, script-free and accessible")


def check_chart_regeneration(root):
    """Deterministic regeneration: generate.py --check must pass."""
    gen = os.path.join(root, "docs/performance/charts/generate.py")
    if not os.path.isfile(gen):
        return fail("chart-regeneration",
                    ["docs/performance/charts/generate.py missing"])
    try:
        proc = subprocess.run(
            [sys.executable, os.path.join("docs/performance/charts", "generate.py"),
             "--check"],
            cwd=root, capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return fail("chart-regeneration", ["generate.py --check timed out"])
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
        return fail("chart-regeneration",
                    ["generate.py --check exited "
                     f"{proc.returncode}; stale or inconsistent charts:"] + tail)
    return emit("chart-regeneration", "PASS",
                "charts regenerate byte-identically from chart-data")


def check_explorer_fidelity(root):
    """The benchmark explorer's embedded data must agree with the canonical
    dataset. generate_explorer.py --check regenerates index.html
    byte-identically (catching hand-edits and stale data), and the embedded
    measurement count is asserted equal to measurements.csv. The explorer is
    research-only; synthetic fixture output (bench/) is out of scope."""
    gen = os.path.join(root, "docs/performance/explorer/generate_explorer.py")
    html = os.path.join(root, "docs/performance/explorer/index.html")
    if not os.path.isfile(gen):
        return fail("explorer-fidelity",
                    ["docs/performance/explorer/generate_explorer.py missing"])
    if not os.path.isfile(html):
        return fail("explorer-fidelity",
                    ["docs/performance/explorer/index.html missing"])
    try:
        proc = subprocess.run(
            [sys.executable,
             os.path.join("docs/performance/explorer", "generate_explorer.py"),
             "--check"],
            cwd=root, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return fail("explorer-fidelity",
                    ["generate_explorer.py --check timed out"])
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-8:]
        return fail("explorer-fidelity",
                    ["generate_explorer.py --check exited "
                     f"{proc.returncode}; explorer data drift:"] + tail)
    problems = []
    try:
        import csv as _csv
        import json as _json
        with open(os.path.join(root, "docs/performance/data/measurements.csv"),
                  encoding="utf-8", newline="") as fh:
            n_meas = sum(1 for _ in _csv.DictReader(fh))
        text = read_text(html)
        m = re.search(
            r'<script type="application/json" id="explorer-data">(.*?)</script>',
            text, re.DOTALL)
        if not m:
            problems.append("explorer-data script tag not found in index.html")
        else:
            data = _json.loads(m.group(1))
            n_embed = len(data.get("measurements", []))
            if n_embed != n_meas:
                problems.append(
                    f"embedded measurement count {n_embed} != measurements.csv "
                    f"{n_meas}")
            # 2026-12-20: the evidence catalog embedded alongside the
            # measurement rows must agree with evidence-index.csv.
            with open(os.path.join(root, "docs/performance/data",
                                   "evidence-index.csv"),
                      encoding="utf-8", newline="") as fh:
                n_ev = sum(1 for _ in _csv.DictReader(fh))
            n_ev_embed = data.get("meta", {}).get("evidence_count")
            if n_ev_embed != n_ev:
                problems.append(
                    f"embedded evidence count {n_ev_embed} != "
                    f"evidence-index.csv {n_ev}")
    except Exception as exc:  # parse failure is a real fidelity problem
        problems.append(f"explorer data parse error: {exc!r}")
    if problems:
        return fail("explorer-fidelity", problems)
    return emit("explorer-fidelity", "PASS",
                "explorer regenerates byte-identically; embedded data matches "
                "measurements.csv")


def check_explorer_semantics(root):
    """6J.1 explorer-integrity contracts: GPU-classification precedence
    (measurement gpu_config authoritative; conservative evidence fallback),
    dataset-wide evidence/measurement placement consistency, bucket
    retention (single / dual / independent-instances / unknown), and the
    comparison-typing contract (material conditions incl. offered
    concurrency classified before any delta)."""
    problems = []
    gen = os.path.join(root, "docs/performance/explorer",
                       "generate_explorer.py")
    if not os.path.isfile(gen):
        return fail("explorer-semantics", ["generate_explorer.py missing"])
    src = read_text(gen)

    # 1. Classification precedence: gpuConfig() must read the measurement
    # gpu_config before falling back to the evidence gpu_placement text.
    m = re.search(r"function gpuConfig\(r\)\{(.*?)\n  \}", src, re.S)
    if not m:
        problems.append("gpuConfig() not found in generate_explorer.py")
    else:
        body = m.group(1)
        i_cfg, i_place = body.find("r.gpu_config"), body.find("r.gpu_placement")
        if i_cfg < 0:
            problems.append("gpuConfig() no longer reads the measurement "
                            "gpu_config (classification precedence lost)")
        elif i_place >= 0 and i_cfg > i_place:
            problems.append("gpuConfig() reads gpu_placement before the "
                            "measurement gpu_config (precedence inverted)")

    # 2. Comparison-typing + classification + export contracts.
    need = ["Offered concurrency", "concurrency_semantics", "cache_state",
            "stat_summary", "sampling_interval_s", "gpu_scope", "gpu_config",
            "spec_config", "baseline", "experiment_id",
            "Controlled configuration comparison",
            "Context-scaling comparison",
            "Concurrency-scaling comparison",
            "Different-workload comparison",
            "Confounded comparison",
            "co-varies with material configuration changes",
            "(ctxDiffers&&concDiffers)||covary",
            "Comparison refused",
            'value="independent-instances"',
            'value="unspecified"',
            '"gpu_classification"',
            # 2026-12-20 redesign mechanism contracts: URL-shareable
            # state, hash navigation, exports, comparison selection,
            # numeric-aware sorting, and the explicit unrecorded state.
            "location.hash", "hashchange", "writeHash", "exportCsv",
            "exportJson", "toggleCompare", "sortVal", "(unrecorded)"]
    for token in need:
        if token not in src:
            problems.append(f"explorer semantics contract token missing: "
                            f"{token!r}")

    # 3. Dataset-wide: gpu_config vocabulary, evidence-vs-measurement
    # placement consistency, and bucket retention (mirror of the explorer
    # rules — the Python twin of gpuConfig()).
    import csv as _csvx

    def _bucket_from_text(text):
        gl = text.lower()
        if gl == "" or gl == "n/a" or gl == "per-record" or \
                "not recorded" in gl or "unknown" in gl:
            return "unspecified"
        if "independent" in gl:
            return "independent-instances"
        has_dual = re.search(r"\bdual\b|\bpeer\b", gl)
        has_single = re.search(r"\bsingle\b", gl)
        if has_dual and has_single:
            return "unspecified"
        if has_dual:
            return "dual"
        if has_single:
            return "single"
        return "unspecified"

    def _authoritative(row, placement):
        cfg = (row.get("gpu_config") or "").strip().lower()
        if cfg in ("dual-peer", "dual") or "layer-split" in cfg:
            return "dual"
        if cfg == "single":
            return "single"
        if "independent" in cfg:
            return "independent-instances"
        return _bucket_from_text(placement)

    meas_path = os.path.join(root, "docs/performance/data",
                             "measurements.csv")
    evi_path = os.path.join(root, "docs/performance/data",
                            "evidence-index.csv")
    with open(meas_path, encoding="utf-8", newline="") as fh:
        meas = list(_csvx.DictReader(fh))
    with open(evi_path, encoding="utf-8", newline="") as fh:
        evi = {r["evidence_id"]: r for r in _csvx.DictReader(fh)}
    vocab = {"", "single", "dual-peer", "dual-layer-split",
             "independent-instances", "n-a"}
    joined = {}
    indep = 0
    for r in meas:
        mid = (r.get("measurement_id") or "").strip()
        cfg = (r.get("gpu_config") or "").strip()
        if cfg and cfg not in vocab:
            problems.append(f"{mid}: gpu_config {cfg!r} outside the documented "
                            "vocabulary")
        eid = (r.get("evidence_id") or "").strip()
        placement = (evi.get(eid, {}).get("gpu_placement") or "").strip()
        bucket = _authoritative(r, placement)
        if bucket == "independent-instances":
            indep += 1
        info = joined.setdefault(eid, {"cfgs": set(), "text": placement,
                                       "blank_wls": set()})
        info["cfgs"].add(cfg)
        if not cfg:
            info["blank_wls"].add((r.get("workload") or "").strip())
    for eid, info in sorted(joined.items()):
        gl = info["text"].lower()
        cfgs = info["cfgs"] - {""}
        if "dual-peer" in cfgs and re.search(r"\bsingle\b", gl) and \
                not re.search(r"\bdual\b|\bpeer\b", gl):
            problems.append(f"{eid}: single-only gpu_placement text under "
                            f"dual-peer rows ({info['text'][:60]!r}) — "
                            "misleading evidence-level description")
        if "single" in cfgs and re.search(r"\bdual\b|\bpeer\b", gl) and \
                not re.search(r"\bsingle\b", gl):
            problems.append(f"{eid}: dual-only gpu_placement text under "
                            f"single rows ({info['text'][:60]!r}) — "
                            "misleading evidence-level description")
        single_only = bool(re.search(r"\bsingle\b", gl)) and \
            not re.search(r"\bdual\b|\bpeer\b", gl)
        dual_only = bool(re.search(r"\bdual\b|\bpeer\b", gl)) and \
            not re.search(r"\bsingle\b", gl)
        if single_only and any(
                re.search(r"\bdual\b|\bpeer\b|instance0|instance1|independent",
                          w, re.I) for w in info["blank_wls"]):
            problems.append(f"{eid}: single-only gpu_placement text under "
                            "blank-config rows whose workload describes a "
                            f"dual/peer/independent topology "
                            f"({info['text'][:60]!r}) — misleading "
                            "evidence-level description")
        if dual_only and any(re.search(r"\bsingle\b", w, re.I)
                             for w in info["blank_wls"]):
            problems.append(f"{eid}: dual-only gpu_placement text under "
                            "blank-config rows whose workload describes a "
                            f"single topology ({info['text'][:60]!r}) — "
                            "misleading evidence-level description")
    if indep == 0:
        problems.append("no rows bucket to independent-instances — the "
                        "distinction would be lost")
    if problems:
        return fail("explorer-semantics", problems)
    return emit("explorer-semantics", "PASS",
                "explorer classification precedence + evidence/measurement "
                "placement consistency + comparison-typing contracts intact "
                f"({len(meas)} measurements, {len(joined)} evidence joins, "
                f"{indep} independent-instance rows)")


def check_source_ref_format(root):
    """6J.2 F-1: measurement source_ref citations must use the portable
    campaign-relative form without redundant arm-token duplication
    (evidence/<dir>/<arm>/<arm>-fn). The arm letter belongs in the
    filename prefix only; a path segment repeated as the next segment's
    filename prefix is a parser construction error (the 976-row DEC8
    class). Wildcard/aggregate/logical citations are exempt by shape
    (they cannot match the '/X/X-' duplication pattern)."""
    problems = []
    meas_path = os.path.join(root, "docs/performance/data/measurements.csv")
    loaded = _read_csv_rows(meas_path, "source-ref-format", problems)
    if problems:
        return fail("source-ref-format", problems)
    rows, fields = loaded
    if "source_ref" not in fields:
        return fail("source-ref-format",
                    ["measurements.csv missing column: source_ref"])
    dup = re.compile(r"/([^/*?\s]+)/\1-")
    bad_rows = [r for r in rows
                if dup.search(r.get("source_ref", "") or "")]
    if bad_rows:
        examples = sorted({r["source_ref"] for r in bad_rows})[:3]
        problems.append(
            f"{len(bad_rows)} measurement source_ref citation(s) carry "
            "redundant arm-token subdirectories (construction-error "
            "class); examples: " + "; ".join(examples))
        return fail("source-ref-format", problems)
    return emit("source-ref-format", "PASS",
                f"all {len(rows)} measurement source_ref citations free "
                "of redundant token duplication (arm letter in filename "
                "prefix only)")


def check_editorial_standards(root):
    """Permanent editorial standard (owner directive, Phase 6J.2): every
    repository-facing text file must use precise, professional
    terminology; one informal placeholder term is prohibited
    case-insensitively. The term is assembled at runtime so no shipped
    file ever embeds the literal prohibited word."""
    term = "vi" + "bes"
    pat = re.compile(re.escape(term), re.I)
    skip_ext = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".zip",
                ".gz", ".xz", ".bz2", ".tar", ".7z", ".pdf", ".woff",
                ".woff2", ".ttf", ".pyc"}
    problems = []
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            if os.path.splitext(fn)[1].lower() in skip_ext:
                continue
            try:
                if os.path.getsize(p) > 10 * 1024 * 1024:
                    continue
                text = read_text(p)
            except (OSError, UnicodeError, ValueError):
                continue
            scanned += 1
            for i, line in enumerate(text.splitlines(), 1):
                if pat.search(line):
                    problems.append(
                        f"{os.path.relpath(p, root)}:{i}: prohibited "
                        "editorial term present")
    if problems:
        shown = problems[:8]
        if len(problems) > 8:
            shown.append(f"... and {len(problems) - 8} more occurrence(s)")
        return fail("editorial-standards", shown)
    return emit("editorial-standards", "PASS",
                f"editorial standard holds: {scanned} text file(s) scanned "
                "case-insensitively, no prohibited informal term")


def check_pages_workflow(root):
    """Phase 6L deployment contract: the Pages workflow must stay
    least-privilege, SHA-pinned, main-only, validation-gated, race-safe,
    and allowlisted — every `uses:` ref pins a full 40-hex commit SHA;
    top-level permissions are contents: read with the deploy job adding
    only pages: write + id-token: write; no pull_request trigger; a
    non-cancelling concurrency guard; deploy needs validate; the artifact
    is a two-file allowlisted artifact (dashboard at the site root, the
    explorer under /explorer/) inspected (file count + per-file cmp) before
    upload."""
    problems = []
    wf = os.path.join(root, ".github", "workflows", "pages.yml")
    if not os.path.isfile(wf):
        return fail("pages-workflow",
                    [".github/workflows/pages.yml missing"])
    src = read_text(wf)
    for m in re.finditer(r"uses:\s*(\S+)", src):
        ref = m.group(1)
        if "@" not in ref:
            problems.append(f"uses without a pin: {ref}")
        else:
            sha = ref.split("@", 1)[1]
            if not re.fullmatch(r"[0-9a-f]{40}", sha):
                problems.append(f"uses not pinned to a full commit SHA: {ref}")
    if not re.search(r"^permissions:\n\s+contents: read", src, re.M):
        problems.append("top-level permissions are not contents: read")
    if "pages: write" not in src or "id-token: write" not in src:
        problems.append("deploy job missing pages/id-token permissions")
    if "pull_request" in src:
        problems.append("Pages workflow must not trigger on pull_request")
    if not re.search(r"branches:\s*\[main\]", src):
        problems.append("Pages workflow must trigger on main only")
    if "concurrency:" not in src or "cancel-in-progress: false" not in src:
        problems.append("Pages workflow needs a non-cancelling "
                        "concurrency guard")
    if not re.search(r"needs:\s*validate", src):
        problems.append("deploy job must need the validate job")
    if re.search(r"cp\s+-r", src):
        problems.append("artifact assembly must not copy recursively")
    if 'test "$(find _site -type f | wc -l)" -eq 2' not in src:
        problems.append("artifact two-file count assertion missing")
    if "./scripts/check" not in src:
        problems.append("validate job does not run ./scripts/check")
    if ("cmp _site/index.html docs/performance/dashboard/index.html" not in src
            or "cmp _site/explorer/index.html "
            "docs/performance/explorer/index.html" not in src):
        problems.append("two-file artifact inspection (count + per-file cmp) "
                        "missing")
    if problems:
        return fail("pages-workflow", problems)
    return emit("pages-workflow", "PASS",
                "Pages workflow: SHA-pinned actions, least privilege, "
                "main-only, validation-gated, race-safe, two-file "
                "allowlisted artifact with pre-publish inspection")


def _color_keys(chart):
    """Yield every color_key referenced by a chart spec."""
    for s in chart.get("series", []):
        if s.get("color_key"):
            yield s["color_key"]
    for it in chart.get("items", []):
        if it.get("color_key"):
            yield it["color_key"]
        for seg in it.get("segments", []):
            if seg.get("color_key"):
                yield seg["color_key"]
    for p in chart.get("points", []):
        if p.get("color_key"):
            yield p["color_key"]
    for c in chart.get("cells", []):
        if c.get("color_key"):
            yield c["color_key"]


def _csv_schema_problems(spec):
    """Validate one chart spec's embedded CSV export against its schema.

    hbar must export label,value,unit,min,max,note with one unit field per
    row (the original Phase 6M defect exported five fields under a
    six-field header); scalar rows carry the value with empty min/max;
    range rows carry an empty value with min/max; every row's field count
    equals the header's. Other types keep their documented column sets.
    """
    import csv as _csv
    import io as _io
    cid = spec.get("id", "?")
    text = spec.get("csv")
    if text is None:
        return [f"{cid}: missing embedded csv"]
    if text.strip() == "":
        return []
    rows = list(_csv.reader(_io.StringIO(text)))
    if not rows:
        return [f"{cid}: empty csv"]
    header = rows[0]
    n = len(header)
    problems = []
    for i, row in enumerate(rows[1:], 2):
        if len(row) != n:
            problems.append(
                f"{cid}: csv row {i} has {len(row)} fields, header {n}")
    t = spec.get("type")
    if t == "hbar":
        if header != ["label", "value", "unit", "min", "max", "note"]:
            problems.append(
                f"{cid}: hbar header != label,value,unit,min,max,note")
        for it, row in zip(spec.get("items", []), rows[1:]):
            if len(row) != 6:
                continue
            if row[2] != spec.get("unit", ""):
                problems.append(
                    f"{cid}: csv unit field {row[2]!r} != spec unit")
            v = it.get("value")
            has_range = (it.get("min") is not None
                         and it.get("max") is not None
                         and it.get("min") != it.get("max"))
            if has_range:
                if row[1] != "":
                    problems.append(
                        f"{cid}: range row {it['label']} must carry empty value")
                if row[3] == "" or row[4] == "":
                    problems.append(
                        f"{cid}: range row {it['label']} missing bounds")
            else:
                if v is not None and row[1] == "":
                    problems.append(
                        f"{cid}: scalar row {it['label']} missing value")
                if v is not None and row[1] != "" and float(row[1]) != float(v):
                    problems.append(
                        f"{cid}: scalar value mismatch for {it['label']}")
                if row[3] != "" or row[4] != "":
                    problems.append(
                        f"{cid}: scalar row {it['label']} must have empty bounds")
    elif t in ("line", "vbar"):
        expect = 1 + len(spec.get("series", []))
        if n != expect:
            problems.append(
                f"{cid}: header {n} fields != 1 + series "
                f"{len(spec.get('series', []))}")
    elif t == "scatter":
        if header != [spec.get("x", {}).get("label"),
                      spec.get("y", {}).get("label"), "label"]:
            problems.append(f"{cid}: scatter header mismatch")
    elif t == "heat":
        if header != ["y", "x", spec.get("unit", "")]:
            problems.append(f"{cid}: heat header mismatch")
    return problems


def check_facet_counts(root):
    """Dynamic facet-count contract (2026-12-20 owner review): the
    explorer's filter-option counts are conditioned on every OTHER
    active dimension plus the search query and numeric ranges; a
    dimension's own selection never zeroes its options (OR within a
    dimension), the full dataset vocabulary stays visible with zero
    counts, and the embedded payload equals the canonical CSV on every
    facet column. Counts are recomputed independently from
    measurements.csv; the generator's facet mechanism is pinned so a
    silent reversion to dataset-wide counts fails the gate."""
    problems = []
    meas = os.path.join(root, "docs/performance/data/measurements.csv")
    gen = os.path.join(root, "docs/performance/explorer",
                       "generate_explorer.py")
    ehtml = os.path.join(root, "docs/performance/explorer", "index.html")
    if not (os.path.isfile(meas) and os.path.isfile(gen)
            and os.path.isfile(ehtml)):
        return fail("facet-counts", [
            "measurements.csv, generate_explorer.py, or index.html missing"])

    import csv as _csvf
    from collections import Counter as _Counterf
    with open(meas, newline="", encoding="utf-8") as fh:
        rows = list(_csvf.DictReader(fh))
    if not rows:
        return fail("facet-counts", ["measurements.csv is empty"])

    # 1. Generator mechanism: the facet-count base must exist, be used
    # by the option counts, and render over the full-vocabulary
    # universe with a visible zero state.
    gsrc = read_text(gen)
    for token in ["function facetBasePasses(", "facetBasePasses(r,dim.id)",
                  "DIM_UNIVERSE", 'class="zero"',
                  "function rangeExclusion(", "function queryOk("]:
        if token not in gsrc:
            problems.append(f"facet mechanism token missing: {token!r}")

    # 2. Canonical spot intersections, independently computed from the
    # CSV (the numbers cited in the 2026-12-20 owner review).
    def _f(r, col):
        return (r.get(col, "") or "").strip()

    muse = [r for r in rows if _f(r, "model_family") == "Muse-Glimmer-1.5-30B"]
    wq = [r for r in rows if _f(r, "weight_quant") == "nvfp4"]
    kq = [r for r in rows if _f(r, "kv_quant") == "int8"]
    spot = {
        "family=Muse": len(muse),
        "weight_quant=nvfp4": len(wq),
        "kv_quant=int8": len(kq),
        "Muse AND nvfp4 AND int8": sum(
            1 for r in muse
            if _f(r, "weight_quant") == "nvfp4" and _f(r, "kv_quant") == "int8"),
    }
    expected = {"family=Muse": 105, "weight_quant=nvfp4": 3038,
                "kv_quant=int8": 1236, "Muse AND nvfp4 AND int8": 36}
    for k in sorted(expected):
        if spot[k] != expected[k]:
            problems.append(
                f"canonical intersection {k}: dataset has {spot[k]}, "
                f"contract expects {expected[k]} (a dataset change must be "
                f"reviewed and this contract updated deliberately)")
    # The review's facet scenario: with family=Muse and weight_quant=
    # nvfp4 active, the kv_quant=int8 option must show 36.
    if spot["Muse AND nvfp4 AND int8"] != 36:
        problems.append("facet scenario kv_quant=int8 under Muse+nvfp4 "
                        "does not yield 36")

    # 3. Facet invariants over a battery of dimensions and bases: the
    # conditioned counts must partition their base exactly and never
    # exceed the unconditional counts.
    facet_cols = ["model_family", "model_exact", "model_variant",
                  "weight_quant", "kv_quant", "metric", "campaign",
                  "unit", "disposition", "data_class", "serving_mode",
                  "gpu_model", "architecture", "p2p_status",
                  "cache_state", "drafter_model", "calibration_variant",
                  "pack_provider", "variant_class", "dense_quant",
                  "drafter_quant", "max_running_requests"]
    bases = [
        ("(none)", rows),
        ("family=Muse", muse),
        ("campaign=MGG-VS-QWEN4",
         [r for r in rows if _f(r, "campaign") == "MGG-VS-QWEN4"]),
        ("metric=decode_tps_conv",
         [r for r in rows if _f(r, "metric") == "decode_tps_conv"]),
    ]
    for col in facet_cols:
        uncond = _Counterf((_f(r, col) or "(unrecorded)") for r in rows)
        for blabel, brows in bases:
            cond = _Counterf((_f(r, col) or "(unrecorded)") for r in brows)
            if sum(cond.values()) != len(brows):
                problems.append(
                    f"facet partition broken: {col} under {blabel} sums to "
                    f"{sum(cond.values())}, base has {len(brows)} rows")
            for v, n in cond.items():
                if n > uncond.get(v, 0):
                    problems.append(
                        f"facet count exceeds unconditional: {col}={v!r} "
                        f"under {blabel}: {n} > {uncond.get(v, 0)}")

    # 4. Payload reconciliation: every facet column of the embedded
    # explorer payload must equal the canonical CSV as a multiset.
    import json as _jsonf
    import re as _ref
    with open(ehtml, encoding="utf-8") as fh:
        text = fh.read()
    m = _ref.search(
        r'<script type="application/json" id="explorer-data">(.*?)</script>',
        text, _ref.S)
    if not m:
        problems.append("explorer-data payload script not found")
    else:
        payload = None
        try:
            payload = _jsonf.loads(m.group(1).replace("<\\/", "</"))
        except ValueError as exc:
            problems.append(f"explorer-data payload does not parse: {exc}")
        if payload is not None:
            flds = payload.get("fields", [])
            cols = payload.get("measurements", [])
            for col in facet_cols:
                if col not in flds:
                    problems.append(f"payload lacks facet column {col!r}")
                    continue
                ci = flds.index(col)
                pvals = _Counterf(
                    ((a[ci] if ci < len(a) else "") or "(unrecorded)")
                    for a in cols)
                cvals = _Counterf(
                    (_f(r, col) or "(unrecorded)") for r in rows)
                if pvals != cvals:
                    diff = sorted(
                        k for k in set(pvals) | set(cvals)
                        if pvals.get(k, 0) != cvals.get(k, 0))
                    problems.append(
                        f"payload/CSV facet mismatch on {col!r}: "
                        f"{diff[:5]}")

    if problems:
        return fail("facet-counts", problems)
    return emit("facet-counts", "PASS",
                f"{len(rows)} rows; {len(facet_cols)} facet columns x "
                f"{len(bases)} bases; payload reconciled; spots "
                + ", ".join(f"{k}={v}" for k, v in sorted(spot.items())))




def check_dashboard_fidelity(root):
    """Phase 6M dashboard contract: the generated single-file dashboard must
    be byte-identical to a fresh deterministic regeneration, and its
    embedded payload must carry the canonical measurement count and
    contract-conforming chart specs (unique ids and fig numbers, valid
    sections and chart types, non-empty caveats/sources/underlying tables,
    known semantic color keys, vbar series aligned to ticks)."""
    import csv as _csv
    import json as _json
    dash = os.path.join(root, "docs", "performance", "dashboard")
    out = os.path.join(dash, "index.html")
    if not os.path.isfile(out):
        return fail("dashboard-fidelity", ["dashboard index.html missing"])
    proc = subprocess.run(
        [sys.executable, os.path.join(dash, "generate_dashboard.py"),
         "--check"], capture_output=True, text=True, cwd=root,
        timeout=120)
    problems = []
    if proc.returncode != 0:
        problems.append((proc.stdout or proc.stderr).strip()[:300]
                        or "dashboard regeneration mismatch")
    text = read_text(out)
    match = re.search(
        r'<script id="payload" type="application/json">(.*?)</script>',
        text, re.S)
    if not match:
        problems.append("payload script tag missing")
    else:
        payload = _json.loads(match.group(1).replace("<\\/", "</"))
        with open(os.path.join(root, "docs", "performance", "data",
                               "measurements.csv"), encoding="utf-8",
                  newline="") as fh:
            n_meas = sum(1 for _ in _csv.DictReader(fh))
        if payload.get("meta", {}).get("measurement_count") != n_meas:
            problems.append("payload measurement_count drifts from "
                            "measurements.csv")
        # 2026-12-20: the payload's evidence count must agree with
        # evidence-index.csv (dashboard and explorer reconcile with the
        # same canonical sources).
        with open(os.path.join(root, "docs", "performance", "data",
                               "evidence-index.csv"), encoding="utf-8",
                  newline="") as fh:
            n_ev = sum(1 for _ in _csv.DictReader(fh))
        if payload.get("meta", {}).get("evidence_count") != n_ev:
            problems.append("payload evidence_count drifts from "
                            "evidence-index.csv")
        # 2026-12-20: "recent-campaigns" joins the section vocabulary
        # (the v0.8.0 → v0.10.0 era section); the palette joins five
        # documented model-family/pack series keys (CSS variables
        # --c-muse/--c-qwen4/--c-radixark/--c-official/--c-soup and
        # PALETTE_VAR in generate_dashboard.py are kept in sync).
        sections = {"overview", "gpu-scaling", "context-scaling",
                    "concurrency", "engine-packs", "quantization",
                    "spec-decoding", "power", "reliability", "hardware",
                    "negative-results", "methodology", "limitations",
                    "whole-system", "recent-campaigns"}
        types = {"line", "hbar", "vbar", "scatter", "heat", "table"}
        colors = {"conv", "struct", "prose", "fn", "fc1", "q4opt", "kv8",
                  "kv16", "dflash", "mtp", "plain", "gpu0", "gpu1", "base",
                  "cand", "neutral", "limit", "single", "dual",
                  "muse", "qwen4", "radixark", "official", "soup"}
        ids, figs = set(), set()
        for c in payload.get("charts", []):
            cid = c.get("id", "")
            if cid in ids:
                problems.append(f"duplicate chart id: {cid}")
            ids.add(cid)
            if c.get("fig") in figs:
                problems.append(f"duplicate fig number: {c.get('fig')}")
            figs.add(c.get("fig"))
            if c.get("section") not in sections:
                problems.append(f"{cid}: unknown section")
            if c.get("type") not in types:
                problems.append(f"{cid}: unknown chart type")
            if not c.get("caveats"):
                problems.append(f"{cid}: missing caveats")
            if not c.get("sources"):
                problems.append(f"{cid}: missing sources")
            if not c.get("table") or not c["table"].get("rows"):
                problems.append(f"{cid}: missing underlying table")
            for key in _color_keys(c):
                if key not in colors:
                    problems.append(f"{cid}: unknown color key {key}")
            if c.get("type") == "vbar":
                n_ticks = len(c.get("x", {}).get("ticks", []))
                for s in c.get("series", []):
                    if len(s.get("values", [])) != n_ticks:
                        problems.append(
                            f"{cid}: series values length != tick count")
        def _walk_strings(obj):
            if isinstance(obj, str):
                yield obj
            elif isinstance(obj, list):
                for x in obj:
                    yield from _walk_strings(x)
            elif isinstance(obj, dict):
                for x in obj.values():
                    yield from _walk_strings(x)
        bad = [s for s in _walk_strings(payload.get("charts", []))
               if "<" in s]
        if bad:
            problems.append("chart spec strings contain '<' (unescaped "
                            f"static surface): {bad[0][:60]}")
        for c in payload.get("charts", []):
            problems.extend(_csv_schema_problems(c))
    if problems:
        return fail("dashboard-fidelity", problems)
    return emit("dashboard-fidelity", "PASS",
                f"dashboard regeneration byte-identical; {len(figs)} chart "
                "specs conform to the contract")



def check_fixture_runner(root):
    """CPU-only fixture runner: deterministic, exit-0, sample-output match,
    synthetic labeling enforced on fixtures, and every shipped .json
    document parses."""
    runner = os.path.join(root, "bench/harness/fixture_runner.py")
    if not os.path.isfile(runner):
        return fail("fixture-runner", ["bench/harness/fixture_runner.py missing"])
    problems = []
    _source_subs = {"summarize", "report", "validate-records"}
    for sub in FIXTURE_SUBCOMMANDS:
        outs = []
        for _ in range(2):
            proc = subprocess.run(
                [sys.executable, os.path.join("bench/harness", "fixture_runner.py"), sub],
                cwd=root, capture_output=True, text=True, timeout=120)
            if proc.returncode != 0:
                problems.append(f"fixture_runner {sub}: exit "
                                f"{proc.returncode}: {(proc.stderr or proc.stdout).strip().splitlines()[-1:]}")
                break
            outs.append(proc.stdout)
        if len(outs) == 2 and outs[0] != outs[1]:
            problems.append(f"fixture_runner {sub}: output not deterministic")
        if outs:
            # Emitted output is portable (forward-slash
            # repo-relative paths, no backslash separators).
            if "\\" in outs[0]:
                problems.append(f"fixture_runner {sub}: output contains a "
                                "backslash path separator (not portable)")
            if sub in _source_subs and \
                    "bench/fixtures/measurements.jsonl" not in outs[0]:
                problems.append(f"fixture_runner {sub}: source path is not "
                                "in portable forward-slash form")
    # Regression coverage: the separator normalizer handles
    # Windows-style and POSIX-style path representations on any host,
    # independent of the development directory.
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("fixture_runner_portable", runner)
    _mod = _ilu.module_from_spec(_spec)
    try:
        _spec.loader.exec_module(_mod)
        _bs = chr(92)  # backslash: the Windows path separator
        _win = _mod.portable_path(
            "bench" + _bs + "fixtures" + _bs + "measurements.jsonl",
            sep=_bs, altsep="/")
        if _win != "bench/fixtures/measurements.jsonl":
            problems.append(
                f"portable_path Windows-style normalization wrong: {_win!r}")
        _pos = _mod.portable_path("bench/fixtures/measurements.jsonl",
                                  sep="/", altsep=None)
        if _pos != "bench/fixtures/measurements.jsonl":
            problems.append(
                f"portable_path POSIX-style normalization wrong: {_pos!r}")
    except Exception as _exc:
        problems.append(f"portable_path unit test error: {_exc!r}")

    # sample-output match (files named <subcommand>.* in bench/sample-output)
    sample_dir = os.path.join(root, "bench/sample-output")
    compared = 0
    if os.path.isdir(sample_dir):
        for name in sorted(os.listdir(sample_dir)):
            if name == "README.md":
                continue
            ext = name.rsplit(".", 1)[1] if "." in name else ""
            stem = name.rsplit(".", 1)[0] if "." in name else name
            if stem not in FIXTURE_SUBCOMMANDS:
                continue
            expected_path = os.path.join(sample_dir, name)
            cmd = [sys.executable,
                   os.path.join("bench/harness", "fixture_runner.py"), stem]
            # The file extension selects the output form for format-capable
            # subcommands (summarize): .json -> machine JSON, .txt -> human
            # text. Extension-less captures run the subcommand's default.
            fmt = {"json": "json", "txt": "text"}.get(ext)
            if fmt:
                cmd += ["--format", fmt]
            proc = subprocess.run(cmd, cwd=root, capture_output=True,
                                  text=True, timeout=120)
            if proc.returncode != 0:
                if fmt:
                    problems.append(
                        f"bench/sample-output/{name}: runner --format {fmt} "
                        f"exited {proc.returncode}")
                continue  # bare-subcommand failure already reported above
            expected = read_text(expected_path)
            actual = proc.stdout
            if expected.strip() != actual.strip():
                problems.append(f"bench/sample-output/{name}: runner output "
                                "diverges from committed sample output")
            compared += 1
    # Every shipped .json document must parse: the
    # machine-readable samples and config JSON are data documents, not
    # free text; a .json that does not parse fails the gate.
    import json as _json_doc
    json_count = 0
    for rel in repo_files(root, suffixes=(".json",)):
        json_count += 1
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as handle:
                _json_doc.load(handle)
        except Exception as exc:
            problems.append(f"{rel}: shipped .json does not parse: {exc!r}")

    # fixture synthetic labeling
    fix_dir = os.path.join(root, "bench/fixtures")
    labeled = 0
    if os.path.isdir(fix_dir):
        import json as _json
        for name in sorted(os.listdir(fix_dir)):
            if not name.endswith(".jsonl"):
                continue
            with open(os.path.join(fix_dir, name), encoding="utf-8") as handle:
                for i, line in enumerate(handle, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = _json.loads(line)
                    except Exception as exc:
                        problems.append(f"fixtures/{name}:{i}: bad JSON {exc!r}")
                        continue
                    camp = str(rec.get("campaign", ""))
                    eid = str(rec.get("evidence_id", ""))
                    if camp != "SYNTHETIC-FIXTURE" or not eid.startswith("SYNTH"):
                        problems.append(f"fixtures/{name}:{i}: record lacks "
                                        "synthetic labeling (campaign="
                                        f"{camp!r}, evidence_id={eid!r})")
                    if camp in CAMPAIGN_VOCAB:
                        problems.append(f"fixtures/{name}:{i}: real campaign "
                                        "label in synthetic fixture")
                    labeled += 1
        if labeled == 0:
            problems.append("bench/fixtures: no .jsonl fixture records found")
    if problems:
        return fail("fixture-runner", problems)
    return emit("fixture-runner", "PASS",
                f"{len(FIXTURE_SUBCOMMANDS)} subcommands deterministic; "
                f"{compared} sample-output match(es); {labeled} fixture "
                f"record(s) synthetically labeled; {json_count} shipped "
                ".json document(s) parse")


def check_power_dimensions(root):
    """Power chapter scope discipline: the recovered/pending formulation
    and the wall-power boundary are present; non-existence phrasing about
    wall power is banned across the public tree; positive whole-system
    wall-power claims with numbers are forbidden; cost tables stay labeled
    illustrative."""
    problems = []
    power_doc = os.path.join(root, "docs/performance/power-and-efficiency.md")
    if not os.path.isfile(power_doc):
        return fail("power-dimensions",
                    ["docs/performance/power-and-efficiency.md missing"])
    text = read_text(power_doc)
    required = ["wall", "GPU", "telemetry", "illustrative", "$0.10",
                "configured", "recorded continuously", "retrospective",
                "AC input", "incremental consumption"]
    for token in required:
        if token.lower() not in text.lower():
            problems.append(f"power chapter missing required scope token: "
                            f"{token!r}")
    # positive whole-system wall-power claims with a numeric value are
    # forbidden (whole-system AC wall telemetry was recorded continuously
    # 2026-10-27 -> 2026-12-17; benchmark harnesses did not natively log
    # wall telemetry, so correlation is retrospective and published
    # findings live in the Whole-system AC wall-power category)
    bad = re.compile(r"(?:wall power|system draw)[^.|\n]{0,30}?"
                     r"(?:was|is|were|equals|of)\s+[\d]", re.IGNORECASE)
    # Non-existence phrasing about wall power is banned: telemetry was
    # recorded continuously (correlation retrospective); only that
    # formulation is accurate. "GPU telemetry is never wall power" and
    # "no wall-power figure is published" remain correct and pass.
    bad_absence = re.compile(
        r"no[^.\n]{0,40}(?:wall[- ]?power|wall[- ]?meter|whole[- ]system)"
        r"[^.\n]{0,40}?(?:exist|available|connected|instrumented)"
        r"|(?:wall[- ]?power|wall[- ]?meter|whole[- ]system)[^.\n]{0,60}?"
        r"(?:does not exist|do not exist|were not|was not|never measured|"
        r"never connected|never existed|not available)",
        re.IGNORECASE)
    for rel in ["docs/performance/power-and-efficiency.md"] + \
               [r for r in repo_files(root, "docs/performance", (".md",))]:
        body = read_text(os.path.join(root, rel))
        for match in bad.finditer(body):
            problems.append(f"{rel}: positive wall-power/system-draw claim "
                            f"with a number: {match.group(0)!r}")
    for rel in ["README.md"] + \
               [r for r in repo_files(root, "docs", (".md",))]:
        body = read_text(os.path.join(root, rel))
        for match in bad_absence.finditer(body):
            problems.append(f"{rel}: non-existence phrasing about wall "
                            f"power: {match.group(0)!r}")
    if problems:
        return fail("power-dimensions", problems)
    return emit("power-dimensions", "PASS",
                "power scope discipline: recovered/pending formulation + "
                "boundary present; no non-existence phrasing; no "
                "unsourced wall-power claims")


def check_required_caveats(root):
    """Every headline document carries its mandated caveat statements."""
    problems = []

    def _squash(text):
        return re.sub(r"\s+", " ", text).lower()

    def need(rel, needles):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            problems.append(f"{rel}: missing")
            return
        body = _squash(read_text(path))
        for needle in needles:
            if _squash(needle) not in body:
                problems.append(f"{rel}: required caveat missing: {needle!r}")

    need("docs/performance/findings.md",
         ["retrieval only", "not a clean GPU-count experiment",
          "NOT continuous batching"])
    need("docs/performance/limitations.md",
         ["## 1.", "## 6.", "UNRESOLVED"])
    need("docs/performance/negative-results.md",
         ["undiagnosed", "does not attribute"])
    need("docs/performance/corrections.md",
         ["128.9", "percent-of-baseline"])
    need("docs/performance/hardware-and-software.md",
         ["owner-reported", "unified 64 GiB pool"])
    need("docs/performance/README.md", ["cannot be claimed"])
    for rel in CASE_STUDY_FILES:
        need(rel, ["## Limitations", "## Decision"])
    if problems:
        return fail("required-caveats", problems)
    return emit("required-caveats", "PASS",
                "mandated caveat statements present in headline documents")


def check_gate_reliability(root):
    """Production-gate reliability math.

    Validates the machine-readable gate record in
    docs/performance/data/chart-data/production-gate.csv:
      - fractions quoted in notes recompute to the recorded scores;
      - gate rows assert value < threshold (they are failures);
      - the 0.926 hold-band floor is a TOOL-CLASS criterion only: the
        overall score (0.9333, 798/855) is compared solely against the
        >=0.95 gate and must never be described as below the floor
        (0.9333 > 0.926, so such a claim is arithmetically false too);
      - a tool-class score below the hold-band floor records a decisive
        FAIL disposition (not a HOLD).
    """
    problems = []
    csv_path = os.path.join(root, "docs", "performance", "data",
                            "chart-data", "production-gate.csv")
    if not os.path.isfile(csv_path):
        return fail("gate-reliability", ["production-gate.csv missing"])
    HOLD_BAND_FLOOR = 0.926  # tool-class criterion (C in-window bench outlier)
    try:
        import csv as _csv
        with open(csv_path, newline="", encoding="utf-8") as handle:
            rows = list(_csv.DictReader(handle))
    except Exception as exc:
        return fail("gate-reliability", [f"parse error {exc!r}"])
    gate_rows = {r.get("config"): r for r in rows if r.get("panel") == "gate"}
    for cfg in ("C_tool", "C_overall"):
        if cfg not in gate_rows:
            problems.append(f"gate row {cfg} missing")

    def _score(row):
        try:
            return float(row.get("value", "nan"))
        except ValueError:
            return float("nan")

    # Rule A: a fraction quoted in a note must recompute to the value.
    for cfg, row in gate_rows.items():
        note = row.get("note", "") or ""
        value = _score(row)
        m = re.search(r"(\d+)\s*/\s*(\d+)", note)
        if m and value == value:  # value not NaN
            num, den = int(m.group(1)), int(m.group(2))
            if den > 0:
                derived = num / den
                if abs(derived - value) > 0.001:
                    problems.append(
                        f"gate row {cfg}: fraction {num}/{den} = {derived:.4f} "
                        f"does not match recorded value {value}")
    # Rule B: gate scores are pass rates in (0, 1] and sit below the gate.
    for cfg, row in gate_rows.items():
        value = _score(row)
        try:
            threshold = float(row.get("threshold", "nan"))
        except ValueError:
            threshold = float("nan")
        if not (0 < value <= 1):
            problems.append(f"gate row {cfg}: value {value} not a pass rate in (0, 1]")
        elif value == value and threshold == threshold and not value < threshold:
            problems.append(
                f"gate row {cfg}: value {value} not below threshold {threshold} "
                "but the row asserts a gate failure")
    # Rule C: the hold-band floor is tool-class only; never applied to overall.
    overall = gate_rows.get("C_overall")
    if overall:
        note = overall.get("note", "") or ""
        if re.search(r"below[^;]*hold-band", note, re.IGNORECASE):
            problems.append(
                "gate row C_overall: the overall score is described as below "
                "the hold-band floor; the 0.926 floor is a tool-class "
                "criterion and does not apply to the overall score "
                "(0.9333 > 0.926)")
    # Rule D: tool-class below the hold-band floor is a decisive FAIL.
    tool = gate_rows.get("C_tool")
    if tool:
        tool_value = _score(tool)
        note = (tool.get("note", "") or "")
        if tool_value == tool_value and tool_value < HOLD_BAND_FLOOR \
                and "FAIL" not in note.upper():
            problems.append(
                "gate row C_tool: tool-class below the hold-band floor must "
                "record a decisive FAIL disposition (not HOLD)")
    if problems:
        return fail("gate-reliability", problems)
    return emit("gate-reliability", "PASS",
                "production-gate fractions, threshold comparisons, hold-band "
                "scope, and candidate disposition validated")


def check_arithmetic_notes(root):
    """Recompute the explicit arithmetic identities behind the corrected
    headline figures (C30-C32 class): every quoted ratio/energy identity
    must recompute within tolerance, dataset invariants must hold, and the
    excluded per-sample mechanism claim must not reappear as an
    explanation. Catches tampered or stale arithmetic after edits."""
    import csv as _csv
    problems = []

    def _read(rel):
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            return None
        with open(p, encoding="utf-8") as f:
            return f.read()

    # 1. FlashNext power/throughput ratio (power-comparisons.csv).
    #    Expectations derive from the CSV rows themselves, so a tampered
    #    value, identity, or rounded claim that is not consistently
    #    updated fails the gate.
    pc = _read("docs/performance/data/chart-data/power-comparisons.csv")
    if pc is None:
        problems.append("power-comparisons.csv missing")
    else:
        with open(os.path.join(
                root, "docs", "performance", "data", "chart-data",
                "power-comparisons.csv"), newline="", encoding="utf-8") as f:
            pc_rows = {(r["family"], r["config"]): r
                       for r in _csv.DictReader(f)}
        try:
            single = float(pc_rows[("flashnext", "single")]["value"])
            dual = float(pc_rows[("flashnext", "dual")]["value"])
        except (KeyError, ValueError, TypeError):
            problems.append("power-comparisons.csv: FlashNext single/dual "
                            "rows malformed")
            single = dual = None
        if single is not None:
            ratio = dual / single
            exp_round = f"{round(ratio, 2):.2f}"
            if exp_round not in pc:
                problems.append("power-comparisons.csv: rounded ratio "
                                f"{exp_round} missing from note")
            mr = re.search(r"rounds to\s+([\d.]+)", pc)
            if not mr:
                problems.append("power-comparisons.csv: 'rounds to' claim "
                                "missing from note")
            elif abs(float(mr.group(1)) - float(exp_round)) > 0.005:
                problems.append("power-comparisons.csv: rounded claim "
                                f"{mr.group(1)} != {exp_round}")
            m = re.search(rf"{dual:.1f}/{single:.1f}\s*=\s*([\d.]+)", pc)
            if not m:
                problems.append(
                    "power-comparisons.csv: ratio identity missing from "
                    f"note (expected {dual:.1f}/{single:.1f} = "
                    f"{ratio:.4f})")
            elif abs(float(m.group(1)) - ratio) > 0.0005:
                problems.append(
                    "power-comparisons.csv: quoted ratio "
                    f"{m.group(1)} != recomputed {ratio:.4f}")

    # 2. spec-width deficits (chart10a note) vs CSV-computed deficits.
    sw_path = os.path.join(root, "docs", "performance", "data",
                           "chart-data", "chart10a_spec_width.csv")
    if os.path.isfile(sw_path):
        with open(sw_path, newline="", encoding="utf-8") as f:
            sw = {r["width"]: r for r in _csv.DictReader(f)}
        if "2" in sw and "8" in sw:
            note = sw["2"].get("note", "") or ""
            for wl, col in (("conv", "conv_tps"), ("struct", "struct_tps"),
                            ("prose", "prose_tps")):
                deficit = (float(sw["2"][col]) - float(sw["8"][col])) \
                    / float(sw["8"][col]) * 100
                mm = re.search(wl + r"\s*(-?\d+(?:\.\d+)?)%", note)
                if not mm:
                    problems.append(f"chart10a note: missing {wl} deficit")
                elif abs(float(mm.group(1)) - deficit) > 0.51:
                    problems.append(
                        f"chart10a note: {wl} deficit {mm.group(1)}% != "
                        f"computed {deficit:.1f}%")

    # 3. power-chapter gross-energy identities + C31 mechanism guard.
    power = _read("docs/performance/power-and-efficiency.md")
    if power is None:
        problems.append("power-and-efficiency.md missing")
    else:
        for pat, expected, tol, label in (
            (r"567\.6\s*W\s*[×x]\s*45\.7/60\s*=\s*([\d.]+)\s*Wh",
             567.6 * 45.7 / 60, 0.05, "FC1 A gross"),
            (r"471\.4\s*W\s*[×x]\s*15\.6/60\s*=\s*([\d.]+)\s*Wh",
             471.4 * 15.6 / 60, 0.05, "FC1 B gross"),
            (r"432\.5\s*[−-]\s*417\.0\s*=\s*([\d.]+)\s*Wh",
             432.5 - 417.0, 0.001, "A idle subtraction"),
            (r"122\.7\s*[−-]\s*117\.6\s*=\s*([\d.]+)",
             122.7 - 117.6, 0.001, "B idle subtraction"),
        ):
            m = re.search(pat, power)
            if not m:
                problems.append(f"power chapter: identity not found "
                                f"(stale text?): {label}")
            elif abs(float(m.group(1)) - expected) > tol:
                problems.append(
                    f"power chapter: {label} quoted {m.group(1)} != "
                    f"recomputed {expected:.2f}")
        if re.search(r"reflects the per-sample", power):
            problems.append("power chapter: excluded per-sample mechanism "
                            "attribution reintroduced")
        if not re.search(r"excluded as an\s+explanation", power):
            problems.append("power chapter: per-sample-hypothesis "
                            "exclusion statement missing")

    if problems:
        return fail("arithmetic-notes", problems)
    return emit("arithmetic-notes", "PASS",
                "arithmetic identities recompute; dataset invariants hold; "
                "C31 mechanism guard in place")



# -------------------------------------------------- Phase 6J checks

REPETITION_COLS = ["repetition_key", "measurement_id", "campaign",
                   "experiment_id", "rep_label", "metric", "value", "unit",
                   "source_ref", "limitations"]
TELEMETRY_COLS = ["telemetry_id", "evidence_id", "campaign", "experiment_id",
                  "window_label", "gpu", "samples", "sampling_interval_s",
                  "window_first_ts", "window_last_ts", "avg_w", "max_w",
                  "min_w", "temp_max_c", "vram_max_mib", "sm_clock_min_mhz",
                  "sm_clock_avg_mhz", "sm_clock_max_mhz", "source_ref",
                  "verification_class", "verification_level", "limitations",
                  "derivation"]
HISTORICAL_COLS = ["history_key", "evidence_id", "era", "model",
                   "engine_attribution", "metric", "value", "unit", "config",
                   "sample_count", "context", "workload",
                   "independently_reverifiable", "source_ref", "limitations"]

# Era-verified observed sampling intervals (correction C33 + 2026-12-15 raw
# timestamp verification): DEC7 sampler ran at a 1.0 s CONFIGURED interval but
# its observed median gap is 1.825 s; DEC5 ~1.001 s per GPU; DEC8 1.000 s.
ERA_SAMPLING = {"DEC7-ENGINE-PACK": "1.825", "DEC5-QWEN4": "1.001",
                "DEC8-NEXTGEN": "1.000"}


def _sanitized_ref(problems, label, ref):
    ref = (ref or "").strip()
    if not ref:
        problems.append(f"{label}: empty source_ref")
        return
    if ref.startswith("/") or "/home/" in ref or ref.startswith("~"):
        problems.append(f"{label}: source_ref is not campaign-relative: "
                        f"{ref!r}")


def check_recovery_tables(root):
    """Phase 6J related tables (repetitions, telemetry summaries, historical
    references): schema, FK integrity, era sampling guards (C33), DEC1
    attribution guard (C34), scope labeling, sanitization."""
    import csv as _csv
    data_dir = os.path.join(root, "docs/performance/data")
    problems = []
    present = 0

    idx_ids = set()
    meas_ids = set()
    idx_p = os.path.join(data_dir, "evidence-index.csv")
    meas_p = os.path.join(data_dir, "measurements.csv")
    if os.path.isfile(idx_p):
        with open(idx_p, newline="", encoding="utf-8") as fh:
            idx_ids = {r["evidence_id"] for r in _csv.DictReader(fh)}
    if os.path.isfile(meas_p):
        with open(meas_p, newline="", encoding="utf-8") as fh:
            meas_ids = {r["measurement_id"] for r in _csv.DictReader(fh)}

    # --- repetitions.csv ---
    rep_p = os.path.join(data_dir, "repetitions.csv")
    if os.path.isfile(rep_p):
        present += 1
        rows, fields = _read_csv_rows(rep_p, "recovery-tables", problems)
        if rows is not None:
            for col in REPETITION_COLS:
                if col not in fields:
                    problems.append(f"repetitions.csv missing column: {col}")
            seen = set()
            for row in rows:
                key = (row.get("repetition_key") or "").strip()
                mid = (row.get("measurement_id") or "").strip()
                if not key:
                    problems.append("repetitions.csv: empty repetition_key")
                elif key in seen:
                    problems.append(f"repetitions.csv: duplicate "
                                    f"repetition_key {key}")
                seen.add(key)
                if mid not in meas_ids:
                    problems.append(f"repetitions.csv {key or '?'}: dangling "
                                    f"measurement_id {mid!r}")
                camp = (row.get("campaign") or "").strip()
                if camp not in CAMPAIGN_VOCAB:
                    problems.append(f"repetitions.csv {key}: unknown campaign "
                                    f"{camp!r}")
                val = (row.get("value") or "").strip()
                unit = (row.get("unit") or "").strip()
                if unit not in UNIT_VOCAB:
                    problems.append(f"repetitions.csv {key}: unknown unit "
                                    f"{unit!r}")
                elif unit not in NONNUMERIC_UNITS and val and not _is_number(val):
                    problems.append(f"repetitions.csv {key}: value {val!r} "
                                    f"not numeric (unit {unit!r})")
                _sanitized_ref(problems, f"repetitions.csv {key}",
                               row.get("source_ref"))

    # --- telemetry-summaries.csv ---
    tel_p = os.path.join(data_dir, "telemetry-summaries.csv")
    if os.path.isfile(tel_p):
        present += 1
        rows, fields = _read_csv_rows(tel_p, "recovery-tables", problems)
        if rows is not None:
            for col in TELEMETRY_COLS:
                if col not in fields:
                    problems.append(f"telemetry-summaries.csv missing column:"
                                    f" {col}")
            seen = set()
            for row in rows:
                tid = (row.get("telemetry_id") or "").strip()
                if not tid or tid in seen:
                    problems.append(f"telemetry-summaries.csv: bad/duplicate "
                                    f"telemetry_id {tid!r}")
                seen.add(tid)
                eid = (row.get("evidence_id") or "").strip()
                if eid not in idx_ids:
                    problems.append(f"{tid}: dangling evidence_id {eid!r}")
                    continue
                camp = (row.get("campaign") or "").strip()
                if camp not in CAMPAIGN_VOCAB:
                    problems.append(f"{tid}: unknown campaign {camp!r}")
                samples = (row.get("samples") or "").strip()
                if not samples.isdigit() or int(samples) <= 0:
                    problems.append(f"{tid}: samples {samples!r} not a "
                                    "positive integer")
                samp = (row.get("sampling_interval_s") or "").strip()
                if samp not in SAMPLING_INTERVALS_S:
                    problems.append(f"{tid}: sampling_interval_s {samp!r} not "
                                    "an era-verified interval")
                elif camp in ERA_SAMPLING and samp != ERA_SAMPLING[camp]:
                    problems.append(
                        f"{tid}: {camp} telemetry must carry the OBSERVED "
                        f"interval {ERA_SAMPLING[camp]} s (C33/verification "
                        f"2026-12-15), got {samp}")
                def _pnum(v):
                    try:
                        return _num(v)
                    except (TypeError, ValueError):
                        return None
                avg = _pnum(row.get("avg_w"))
                mx = _pnum(row.get("max_w"))
                mn = _pnum(row.get("min_w"))  # optional (not always recorded)
                if avg is None:
                    problems.append(f"{tid}: avg_w must be numeric")
                elif mx is not None and not (avg <= mx):
                    problems.append(f"{tid}: power stats violate avg<=max")
                elif mn is not None and not (mn <= avg):
                    problems.append(f"{tid}: power stats violate min<=avg")
                gpu = (row.get("gpu") or "").strip()
                if gpu not in {"0", "1", "gpu0", "gpu1", "gpu0+1"}:
                    problems.append(f"{tid}: gpu scope {gpu!r} not recognized")
                limits = (row.get("limitations") or "").strip()
                if not any(tok in limits.lower() for tok in SCOPE_TOKENS):
                    problems.append(f"{tid}: telemetry row limitations lack a "
                                    "measurement-scope label")
                if camp == "DEC5-QWEN4":
                    for clk in ("sm_clock_min_mhz", "sm_clock_avg_mhz",
                                "sm_clock_max_mhz"):
                        if (row.get(clk) or "").strip():
                            problems.append(
                                f"{tid}: DEC5 telemetry has no clock fields "
                                f"(documented gap RC1-S07); {clk} must be empty")
                if (row.get("verification_class") or "").strip() not in \
                        VERIFICATION_CLASSES:
                    problems.append(f"{tid}: unknown verification_class")
                _sanitized_ref(problems, f"telemetry-summaries.csv {tid}",
                               row.get("source_ref"))

    # --- historical-references.csv ---
    his_p = os.path.join(data_dir, "historical-references.csv")
    if os.path.isfile(his_p):
        present += 1
        rows, fields = _read_csv_rows(his_p, "recovery-tables", problems)
        if rows is not None:
            for col in HISTORICAL_COLS:
                if col not in fields:
                    problems.append(f"historical-references.csv missing "
                                    f"column: {col}")
            seen = set()
            for row in rows:
                key = (row.get("history_key") or "").strip()
                if not key or key in seen:
                    problems.append(f"historical-references.csv: bad/duplicate "
                                    f"history_key {key!r}")
                seen.add(key)
                eid = (row.get("evidence_id") or "").strip()
                if eid not in idx_ids:
                    problems.append(f"{key}: dangling evidence_id {eid!r}")
                    continue
                era = (row.get("era") or "").strip()
                attr = (row.get("engine_attribution") or "").strip()
                limits = (row.get("limitations") or "").strip()
                rever = (row.get("independently_reverifiable") or "").strip()
                if rever not in {"yes", "no", "partial"}:
                    problems.append(f"{key}: independently_reverifiable "
                                    f"{rever!r} not yes/no/partial")
                if era.startswith("DEC1"):
                    # C34: DEC1 engine attribution is UNRESOLVED
                    if "UNRESOLVED" not in attr.upper():
                        problems.append(
                            f"{key}: DEC1 engine_attribution must state "
                            f"UNRESOLVED (correction C34), got {attr!r}")
                elif era.startswith("NINFER"):
                    if "NInfer" not in limits and "NInfer" not in attr:
                        problems.append(f"{key}: NInfer attribution caveat "
                                        "must travel with the row")
                    if rever != "no":
                        problems.append(
                            f"{key}: NInfer doc tables are not independently "
                            "re-verifiable (raw dirs absent); must be 'no'")
                val = (row.get("value") or "").strip()
                unit = (row.get("unit") or "").strip()
                if unit not in UNIT_VOCAB:
                    problems.append(f"{key}: unknown unit {unit!r}")
                elif val and not _is_number(val):
                    problems.append(f"{key}: value {val!r} not numeric")
                _sanitized_ref(problems, f"historical-references.csv {key}",
                               row.get("source_ref"))

    if not present:
        return emit("recovery-tables", "SKIPPED",
                    "Phase 6J related tables not yet present "
                    "(repetitions/telemetry-summaries/historical-references)")
    if problems:
        return fail("recovery-tables", problems)
    return emit("recovery-tables", "PASS",
                f"{present} related table(s): schema/FK/era-sampling/"
                "attribution/scope/sanitized-refs ok")


DATASET_MARKER_RE = re.compile(
    r"Dataset: \*\*(\d+) measurements\*\* · \*\*(\d+) evidence records\*\* · "
    r"\*\*(\d+) charts\*\* · \*\*(\d+) chart datasets\*\* · "
    r"\*\*(\d+) telemetry windows\*\* · \*\*(\d+) repetition records\*\* · "
    r"\*\*(\d+) historical-reference records\*\* · "
    r"\*\*(\d+) research categories\*\*")
MARKER_REQUIRED_IN = ["README.md", "docs/performance/README.md",
                      "docs/performance/inventory.md"]


def _count_rows(path):
    import csv as _csv
    if not os.path.isfile(path):
        return 0
    with open(path, newline="", encoding="utf-8") as fh:
        return sum(1 for _ in _csv.DictReader(fh))


def check_research_counts(root):
    """Every 'Dataset:' statistics marker in any shipped Markdown must agree
    with the canonical CSVs and with the chart inventory (single authoritative
    source; catches README/doc drift after dataset edits)."""
    data_dir = os.path.join(root, "docs/performance/data")
    charts_dir = os.path.join(root, "docs/performance/charts")
    expected = (
        _count_rows(os.path.join(data_dir, "measurements.csv")),
        _count_rows(os.path.join(data_dir, "evidence-index.csv")),
        len([n for n in os.listdir(charts_dir)
             if n.endswith(".svg")]) if os.path.isdir(charts_dir) else 0,
        len([n for n in os.listdir(os.path.join(data_dir, "chart-data"))
             if n.endswith(".csv")]) if os.path.isdir(
                 os.path.join(data_dir, "chart-data")) else 0,
        _count_rows(os.path.join(data_dir, "telemetry-summaries.csv")),
        _count_rows(os.path.join(data_dir, "repetitions.csv")),
        _count_rows(os.path.join(data_dir, "historical-references.csv")),
        len(CATEGORY_FILES),
    )
    problems = []
    found = 0
    for rel in repo_files(root, None, (".md",)):
        path = os.path.join(root, rel)
        text = read_text(path)
        for m in DATASET_MARKER_RE.finditer(text):
            found += 1
            got = tuple(int(g) for g in m.groups())
            if got != expected:
                problems.append(f"{rel}: Dataset marker {got} != dataset "
                                f"counts {expected}")
    for rel in MARKER_REQUIRED_IN:
        if not os.path.isfile(os.path.join(root, rel)):
            problems.append(f"{rel}: required for the research-counts marker")
            continue
        text = read_text(os.path.join(root, rel))
        if not DATASET_MARKER_RE.search(text):
            problems.append(f"{rel}: missing the canonical 'Dataset:' "
                            "statistics marker")
    if problems:
        return fail("research-counts", problems)
    if found == 0:
        return fail("research-counts", ["no Dataset marker found anywhere"])
    return emit("research-counts", "PASS",
                f"{found} Dataset marker(s) agree with the canonical dataset "
                f"{expected}")


def check_category_navigation(root):
    """All 15 research categories exist, are linked from both READMEs, carry
    the required section structure, and link the downloadable dataset."""
    problems = []
    readme = read_text(os.path.join(root, "README.md"))
    perf_readme_path = os.path.join(root, "docs/performance/README.md")
    perf_readme = read_text(perf_readme_path) if os.path.isfile(
        perf_readme_path) else ""
    required_sections = ["## Question", "## Configuration", "## Methodology",
                         "## Results", "## Interpretation", "## Limitations",
                         "## Evidence"]
    for rel in CATEGORY_FILES:
        path = os.path.join(root, rel)
        name = os.path.basename(rel)
        link = f"docs/performance/categories/{name}"
        if not os.path.isfile(path):
            problems.append(f"missing category document: {rel}")
            continue
        if link not in readme:
            problems.append(f"README.md does not link {rel}")
        if f"categories/{name}" not in perf_readme:
            problems.append(f"docs/performance/README.md does not link {rel}")
        text = read_text(path)
        for sec in required_sections:
            if sec not in text:
                problems.append(f"{rel}: missing section {sec!r}")
        if "../data/measurements.csv" not in text:
            problems.append(f"{rel}: missing downloadable-dataset link "
                            "(../data/measurements.csv)")
    if problems:
        return fail("category-navigation", problems)
    return emit("category-navigation", "PASS",
                f"{len(CATEGORY_FILES)} research categories present, linked "
                "from both READMEs, structured, and dataset-linked")


def check_telemetry_discipline(root):
    """Correction C33 guard: no document may associate the DEC7 energy chain
    or J/token figures with a bare '1 Hz' sampling claim without carrying the
    observed-interval correction (1.825 s / C33) in the same file."""
    problems = []
    related = ("DEC7", "J/token", "energy-per-token", "126.58", "102.36",
               "79.59")
    for rel in ["README.md"] + list(repo_files(root, "docs/performance",
                                              (".md",))):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        text = read_text(path)
        low = text.lower()
        has_correction = ("1.825" in text) or ("C33" in text)
        for m in re.finditer(r"1[ .–-]?hz", low):
            window = low[max(0, m.start() - 500):m.end() + 500]
            if any(tok.lower() in window for tok in related):
                if not has_correction:
                    problems.append(
                        f"{rel}: '1 Hz' near DEC7/energy content without the "
                        f"C33 observed-interval correction (1.825 s)")
                break
    if problems:
        return fail("telemetry-discipline", problems)
    return emit("telemetry-discipline", "PASS",
                "DEC7 sampling-label correction (C33) travels with every "
                "1 Hz mention near energy content")


def check_table_content(root):
    """Category-table content guard (C2 regression protection): every
    category document regenerates byte-identically from the canonical
    dataset, and no table renders an unexpected empty-state note — each
    table is populated from the dataset or carries explicit narrative by
    design (t08_instances, t12_tailloss, t14_transport, t14_stress,
    t15_published)."""
    problems = []
    cat_dir = os.path.join(root, "docs/performance/categories")
    proc = subprocess.run([sys.executable, "generate_categories.py",
                           "--check"], cwd=cat_dir, capture_output=True,
                          text=True)
    if proc.returncode != 0:
        detail = (proc.stdout + proc.stderr).strip().replace("\n", " ")
        problems.append("category documents drifted from generation "
                        f"(generate_categories.py --check): {detail[:300]}")
    empty_markers = ("_No rows matched", "_No telemetry rows present.",
                     "_No historical-reference rows present.")
    for rel in CATEGORY_FILES:
        text = read_text(os.path.join(root, rel))
        for marker in empty_markers:
            if marker in text:
                problems.append(f"{rel}: unexpected empty-state marker "
                                f"{marker!r}")
    if problems:
        return fail("table-content", problems)
    return emit("table-content", "PASS",
                "category documents regenerate byte-identically; no "
                "unexpected empty tables")

CHECKS["recovery-tables"] = check_recovery_tables
CHECKS["research-counts"] = check_research_counts
CHECKS["category-navigation"] = check_category_navigation
CHECKS["telemetry-discipline"] = check_telemetry_discipline
CHECKS["table-content"] = check_table_content
CHECKS["evidence-dataset"] = check_evidence_dataset
CHECKS["claim-references"] = check_claim_references
CHECKS["tp-claims"] = check_tp_claims
CHECKS["chart-data"] = check_chart_data
CHECKS["chart-regeneration"] = check_chart_regeneration
CHECKS["explorer-fidelity"] = check_explorer_fidelity
CHECKS["explorer-semantics"] = check_explorer_semantics
CHECKS["facet-counts"] = check_facet_counts
CHECKS["source-ref-format"] = check_source_ref_format
CHECKS["editorial-standards"] = check_editorial_standards
CHECKS["pages-workflow"] = check_pages_workflow
CHECKS["fixture-runner"] = check_fixture_runner
CHECKS["power-dimensions"] = check_power_dimensions
CHECKS["required-caveats"] = check_required_caveats
CHECKS["gate-reliability"] = check_gate_reliability
CHECKS["arithmetic-notes"] = check_arithmetic_notes
CHECKS["dashboard-fidelity"] = check_dashboard_fidelity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=sorted(CHECKS.keys()))
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print(f"RESULT {args.check} BLOCKED -- root not a directory: {root}")
        return EXIT_BLOCK
    try:
        return CHECKS[args.check](root)
    except Exception as exc:  # validator crash is BLOCKED, never a silent pass
        print(f"RESULT {args.check} BLOCKED -- validator error: {exc!r}")
        return EXIT_BLOCK




def check_whole_system_datasets(root):
    """Whole-system AC wall-power dataset/chart consistency + privacy scrub.

    Verifies the curated whole-system datasets exist with the row counts the
    generated category documents reference, that the four whole-system SVG
    charts and their chart-data sources exist, and that no public file
    carries private identifiers (LAN IPs, unrelated host names, local paths,
    usernames, internal work-tracking labels).
    """
    problems = []
    data_dir = os.path.join(root, "docs", "performance", "data")
    expected_rows = {
        "whole-system-idle.csv": 4,
        "whole-system-matched-gpu-wall.csv": 72,
        "whole-system-sustained.csv": 6,
        "whole-system-peaks.csv": 10,
        "whole-system-q4opt-efficiency.csv": 2,
        "whole-system-energy-reconciliation.csv": 19,
        "whole-system-gap-ledger.csv": 18,
    }
    for name, want in expected_rows.items():
        path = os.path.join(data_dir, name)
        if not os.path.isfile(path):
            problems.append(f"{name}: missing")
            continue
        rows, _fields = _read_csv_rows(path, "whole-system-datasets",
                                       problems)
        if len(rows) != want:
            problems.append(f"{name}: {len(rows)} rows, expected {want}")
    charts_dir = os.path.join(root, "docs", "performance", "charts")
    for svg in ("ws-matched.svg", "ws-sustained.svg", "ws-q4opt.svg",
                "ws-idle.svg"):
        if not os.path.isfile(os.path.join(charts_dir, svg)):
            problems.append(f"charts/{svg}: missing")
    cd_dir = os.path.join(data_dir, "chart-data")
    for cds in ("ws-matched-gpu-wall.csv", "ws-sustained-thresholds.csv",
                "ws-q4opt-efficiency.csv", "ws-idle-coverage.csv"):
        if not os.path.isfile(os.path.join(cd_dir, cds)):
            problems.append(f"chart-data/{cds}: missing")
    banned = re.compile(
        # Fragments concatenate at runtime so no shipped file embeds the
        # literal prohibited tokens (same technique as
        # check_editorial_standards).
        r"10\.0\.0\.\d+|/home/" r"bill|/mnt/" r"ai-storage|chance" r"pc|"
        r"shelly-5" r"[013]|Tendy" r"man|Dang" r"us|Oh My" r" Pi|\bO"
        r"MP\b|Phase 7" r"[ABCD](\.\d)?\b|\bP-0" r"[1-8]\b|\bR-0"
        r"[1-9]\b|\bCA-" r"[1-6]\b|\bCC-" r"[1-6]\b|\bGrade "
        r"[ABCD]\b|\bje" r"lly\b")
    banned_alias = re.compile(
        # Case-insensitive alias forms the case-sensitive ban above misses
        # (the two-word owner alias and the lowercase service alias);
        # assembled from fragments like the ban itself so no shipped file
        # embeds the literal tokens.
        r"dan" r"gus|tendy" r"\s*man", re.IGNORECASE)
    # 2026-12-21 owner directive: the privacy scrub covers every tree file,
    # including extensionless tracked scripts (e.g. scripts/negative-controls);
    # binary payloads skip via the decode guard below, and the gitignored
    # owner-local config stays excluded (pattern source text).
    for rel in repo_files(root, None, None):
        if rel.endswith(".local.json"):
            continue  # pattern source text; never scanned (as in disclosure-audit)
        path = os.path.join(root, rel)
        try:
            text = read_text(path)
        except (OSError, UnicodeError, ValueError):
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if banned.search(line) or banned_alias.search(line):
                problems.append(f"{rel}:{i}: private/internal token present")
    if problems:
        return fail("whole-system-datasets", problems[:12])
    return emit("whole-system-datasets", "PASS",
                f"{len(expected_rows)} curated datasets + 4 whole-system "
                "charts present; privacy scrub clean")


CHECKS["whole-system-datasets"] = check_whole_system_datasets

if __name__ == "__main__":
    sys.exit(main())