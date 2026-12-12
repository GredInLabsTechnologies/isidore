"""The compiler pipeline: plan -> assemble -> generate -> cache -> lint.

Everything here is deterministic except the single bounded LLM call per dirty page. The
graph already answers WHAT exists and WHERE — so page planning, context assembly, cache
invalidation and citation linting are plain code, and only the prose is delegated.

Hard limits live in code, not in prompts: --max-calls per run (skips are always reported),
a per-prompt character budget (truncation is always reported), one single model
(failure > silent escalation), one timeout per call.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

from .changeset import affected_modules, changed_lines, changed_symbols
from .journal import append_run, record_page_change
from .claims import (
    CLAIMS_FILENAME,
    CLAIMS_PROMPT_ADDENDUM,
    anchor_claims,
    is_negative_existential,
    parse_claims_block,
    render_claims,
    stale_pages,
)
from .findings import (
    FINDINGS_FILENAME,
    FINDINGS_PROMPT_ADDENDUM,
    filter_findings,
    finding_id,
    harvest_todos,
    insert_security_banner,
    is_finding_resolved,
    orphan_file_candidates,
    parse_findings_block,
    render_findings,
    risk_hotspots,
    security_banner,
    coverage_gap_candidates,
)
from .graph import CONCEPTS_BUCKET, is_test_path, load_graph, module_of, restrict_to_tracked
from .llm import GenerationError, default_generator
from .pcp import CERT_SUFFIX, VerifyContext, write_certificate
from .verify import CERT_DRIFTED, build_certificate, certificate_status
from .detectors import scan as scan_marks
from .reconcile import reconcile
from .citations import anchors_for, migrate_by_symbol, repoint, reprose_certificate
from .revise import (
    MODE_FULL,
    MODE_REVISE,
    carry_claims,
    facts_delta,
    facts_fingerprint,
    facts_record,
    revise_prompt,
    splice,
    strip_security_banner,
)
from .render import (
    WIKI_DIRNAME,
    agents_md_block,
    knowledge_summary,
    render_quickstart,
    render_toon_index,
    upsert_agents_block,
)

STATE_FILENAME = ".isidore-state.json"

DEFAULT_MODULE_DEPTH = 2
DEFAULT_TOP_K_PAGES = 24
DEFAULT_MIN_SYMBOLS = 10
DEFAULT_MAX_CALLS = 12
DEFAULT_MAX_PROMPT_CHARS = 28_000
DEFAULT_EXCERPT_RADIUS = 25
DEFAULT_MAX_EXCERPTS = 6
DEFAULT_FLOW_DEPTH = 2

MODULE_PROMPT = """You are writing ONE page of an internal wiki that coding agents read before touching a repository.

Write a Markdown page about the module `{name}` using ONLY the facts below. Every fact was extracted
mechanically (structure graph, exact source excerpts, git log) — treat it as ground truth and do not
invent files, symbols, APIs or behavior that are not evidenced below.

Structure (use these exact section headings):
## Purpose
## Architecture
## Key entry points
## Dependencies
## How to change safely

Rules:
- Cite sources inline as `path:line` using ONLY paths that appear in the facts.
- Explain WHY the module exists and how its pieces relate, not just a file inventory.
- Describe only what IS evidenced. NEVER state that something does not exist, is not used, or is
  not handled — your facts are excerpts, not the whole repo, so absence cannot be proven here.
- Max ~600 words. No preamble, no closing remarks — start directly with the first heading.

FACTS
=====
{facts}
"""

FLOW_PROMPT = """You are writing ONE page of an internal wiki that coding agents read before touching a repository.

Write a Markdown page describing the cross-cutting flow `{name}` — how a request/data travels across
modules — using ONLY the facts below. Every fact was extracted mechanically (structure graph, exact
source excerpts) — treat it as ground truth and do not invent steps that are not evidenced below.

Structure (use these exact section headings):
## What this flow does
## Step by step
## Modules involved
## Where to hook in / change safely

Rules:
- Cite sources inline as `path:line` using ONLY paths that appear in the facts.
- Present the flow as an ordered narrative (A calls B because...), grounded in the graph links given.
- Describe only evidenced steps. NEVER state that a step/handler does not exist or is not handled —
  your facts are excerpts, not the whole repo, so absence cannot be proven here.
- Max ~600 words. No preamble — start directly with the first heading.

FACTS
=====
{facts}
"""

# Appended to a page's prompt for its ONE bounded repair retry when the first draft cited paths that
# do not exist in the repo (the hallucination lint failed). The phantom paths are named back so the
# model can remove or replace them instead of the page shipping with a dead citation inside.
LINT_REPAIR_ADDENDUM = """

CORRECTION REQUIRED. Your previous version cited paths that DO NOT EXIST in this repository:
{paths}
Rewrite the page: remove or replace EACH of those citations with a path that appears VERBATIM in the
FACTS above. Cite only real paths. Keep the rest of the page unchanged.
"""


# ------------------------------------------------------- where the source is allowed to go (I7/I9)
#
# A page's prompt carries up to six real source excerpts. Compiling is therefore a DISCLOSURE, and
# until now nothing in this file asked where the disclosure was going: whatever `ISIDORE_MODEL` named
# received the code. Measured 2026-07-26 — a key pointing at a free tier whose "use my API calls for
# training" toggle is ON by default took 87 prompts of private source out of five repositories, about
# 26,000 lines, before anyone read the setting. No rule was broken; nobody was looking.
#
# `knowledge.py` already gates the OTHER input — ingested items carrying a classification. This gates
# the one that leaked: the repository's own code. The question it asks is not "is a provider
# configured" but "does this destination keep the source on machines we accept".
TRUST_ENV = "ISIDORE_PROMPT_TRUSTS_PROVIDER"
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0", ""})
# Endpoints that receive the source under an agreement the operator already has, rather than under a
# free tier's default. Deliberately short: this list is a statement about terms, not about quality.
TRUSTED_HOSTS = frozenset({"api.anthropic.com"})

DEST_LOCAL = "local"
DEST_CLI = "cli"
DEST_TRUSTED = "trusted"
DEST_DECLARED = "declared"
DEST_UNDECLARED = "undeclared"


def source_destination() -> tuple[str, str]:
    """Classify wherever a compile would send this repository's source, as (kind, detail).

    Read from the environment rather than passed in, because that is where the destination actually
    lives — the same place a stray `export` puts it.
    """
    from urllib.parse import urlsplit
    from .llm import ANTHROPIC_PROVIDER, CLI_PROVIDER, DEFAULT_BASE_URL

    if os.environ.get("ISIDORE_PROVIDER", "").strip().lower() == ANTHROPIC_PROVIDER:
        # The native provider ignores ISIDORE_BASE_URL: the source goes to the Claude API.
        return DEST_TRUSTED, "api.anthropic.com"
    if os.environ.get("ISIDORE_PROVIDER", "").strip().lower() == CLI_PROVIDER:
        # The caller's own Claude session. No third party, no free tier, and the subscription it
        # spends is the one the operator is already accountable for.
        return DEST_CLI, CLI_PROVIDER

    base_url = os.environ.get("ISIDORE_BASE_URL", DEFAULT_BASE_URL)
    host = (urlsplit(base_url).hostname or "").lower()
    if host in LOCAL_HOSTS:
        return DEST_LOCAL, base_url                 # a model on this machine: nothing leaves it
    if host in TRUSTED_HOSTS:
        return DEST_TRUSTED, host
    if os.environ.get(TRUST_ENV, "").strip().lower() == "yes":
        return DEST_DECLARED, host
    return DEST_UNDECLARED, host


def assert_may_send_source(what: str) -> str | None:
    """Fail closed unless the destination may see this repository's content. `what` names what would
    be sent, as a full phrase in the caller's own terms ("source excerpts from 7 page(s)").

    Returns a warning to record when the operator has declared a third party, so a permitted
    disclosure is visible AFTERWARDS — the incident was invisible for weeks precisely because no run
    ever said where its prompts had gone.

    Every path that puts repository content into a prompt calls this: pages, changed modules, the
    pyramid's subsystem and overview pages, and `ask`. `knowledge.py` keeps its own gate instead,
    because its input is ingested items carrying a classification, and public material going to a
    free endpoint is the legitimate use this must not block.
    """
    kind, where = source_destination()
    if kind == DEST_UNDECLARED:
        raise GenerationError(
            f"refusing to send source code to '{where or 'an unnamed endpoint'}': this would put "
            f"{what} into prompts bound for a host that has not been declared fit to receive it.\n"
            f"  - write the pages yourself, sending nothing:  isidore handoff emit\n"
            f"  - or point ISIDORE_BASE_URL at a model on this machine\n"
            f"  - or set ISIDORE_PROVIDER=claude-cli to use your own Claude session\n"
            f"  - or, if that host is genuinely fit, declare it: {TRUST_ENV}=yes\n"
            f"Free inference tiers commonly train on what they receive by default; on 2026-07-26 one "
            f"took 87 prompts of private source before anyone checked.")
    if kind == DEST_DECLARED:
        return f"DISCLOSURE: {what} sent to '{where}', declared trusted via {TRUST_ENV}"
    return None


@dataclass
class PageSpec:
    kind: str                      # "module" | "flow"
    name: str                      # module path or flow name
    files: int = 0
    symbols: int = 0
    doc_files: list[str] = field(default_factory=list)
    hot_symbols: list[tuple[str, str, str, int]] = field(default_factory=list)  # (label,file,loc,deg)
    deps_out: list[tuple[str, int]] = field(default_factory=list)
    deps_in: list[tuple[str, int]] = field(default_factory=list)
    flow_edges: list[tuple[str, str, str]] = field(default_factory=list)        # (src,relation,tgt)
    modules: list[str] = field(default_factory=list)                            # flows: touched modules
    tested_by: list[str] = field(default_factory=list)   # test modules importing this one (0 LLM)

    @property
    def filename(self) -> str:
        slug = self.name.replace("/", "-").replace("\\", "-").replace(".", "_").replace(" ", "-")
        return (f"flow-{slug}.md" if self.kind == "flow" else f"{slug}.md")


# ------------------------------------------------------------------ planning

def module_dep_edges(nodes: list[dict], links: list[dict],
                     module_depth: int = DEFAULT_MODULE_DEPTH) -> Counter:
    """Cross-module dependency edges (src_module, dst_module) -> link count. Shared by page planning
    and the impact fingerprint so both see the SAME coupling graph."""
    by_id = {n["id"]: n for n in nodes if "id" in n}
    dep: Counter = Counter()
    for link in links:
        s, t = by_id.get(link.get("source")), by_id.get(link.get("target"))
        if not s or not t:
            continue
        ms = module_of(s.get("source_file"), module_depth)
        mt = module_of(t.get("source_file"), module_depth)
        if ms != mt:
            dep[(ms, mt)] += 1
    return dep

# A page carries a handful of claims and, at worst, a few dozen findings. Orders of magnitude past
# that is not a thorough page — it is a page with nothing solid to check itself against, and the
# reconciler flagging every sentence. Both numbers are far above anything a healthy compile produces
# (isidore's own busiest page: 20 claims, 0 violations).
MAX_CERT_VIOLATIONS = 500
MAX_CERT_MARKS = 500


def degenerate_certificate(cert) -> str | None:
    """A short reason when a certificate is a symptom rather than a certificate, else None."""
    claims = len(cert.claims)
    for label, count, cap in (("violations", len(cert.violations), MAX_CERT_VIOLATIONS),
                              ("security marks", len(cert.marks), MAX_CERT_MARKS)):
        if count > cap and count > claims * 20:
            return (f"degenerate certificate: {count} {label} against {claims} claim(s) "
                    f"(cap {cap})")
    return None


def drop_wiki_output(nodes: list[dict]) -> list[dict]:
    """Nodes that do not live inside the wiki output directory.

    The second barrier. `scan` excludes the directory at walk time, which is the clean place; this
    catches a graph produced by anything else, and costs one string comparison per node.
    """
    from .graph import _is_wiki_output, wiki_output_prefix
    prefix = wiki_output_prefix()
    if not prefix:
        return nodes
    return [n for n in nodes
            if not _is_wiki_output(str(n.get("source_file") or "").replace("\\", "/"), prefix)]


def plan_pages(
    nodes: list[dict],
    links: list[dict],
    *,
    module_depth: int = DEFAULT_MODULE_DEPTH,
    top_k: int | None = DEFAULT_TOP_K_PAGES,
    min_symbols: int = DEFAULT_MIN_SYMBOLS,
    include_tests: bool = False,
) -> list[PageSpec]:
    """Module pages from the graph: top-K modules holding at least min_symbols code symbols.

    Test modules get no page unless `include_tests`: a test file counts every test function as a
    symbol, so on isidore's own repo 23 of the 40 pages were tests, 13 product modules were pushed
    out, and half of all page generations went to prose that restated what the module pages say.
    Tests stay in the graph — impact, coverage gaps and residue use them — and each product page
    lists the test modules that exercise it (`tested_by`), which is the fact an agent needs.

    top_k=None returns ALL eligible modules — pruning must compare against the full universe
    so a later run with a smaller --top-k never deletes valid pages.

    Nodes inside the wiki output directory are dropped first. `scan` already excludes them, but a
    graph can arrive from anywhere (`--graph`, Graphify), and a producer that walks the filesystem
    has no reason to know which directory is ours. Documenting our own output is a loop with no
    ground truth: the page describes the previous compile and the reconciler flags everything.
    """
    nodes = drop_wiki_output(nodes)
    out_degree: Counter[str] = Counter()
    for link in links:
        src = link.get("source")
        if src is not None:
            out_degree[src] += 1

    files: dict[str, set[str]] = defaultdict(set)
    symbols: dict[str, list[tuple[str, str, str, int]]] = defaultdict(list)
    docs: dict[str, set[str]] = defaultdict(set)
    for n in nodes:
        src_file = n.get("source_file")
        mod = module_of(src_file, module_depth)
        if src_file:
            files[mod].add(src_file)
            if n.get("file_type") == "document":
                docs[mod].add(src_file)
        if n.get("file_type") == "code":
            loc = n.get("source_location") or ""
            symbols[mod].append((n.get("label", n.get("id", "?")), src_file or "", loc,
                                 out_degree.get(n.get("id", ""), 0)))

    dep_out = module_dep_edges(nodes, links, module_depth)

    test_modules = {mod for mod, fs in files.items() if fs and all(is_test_path(f) for f in fs)}
    specs: list[PageSpec] = []
    for mod, syms in symbols.items():
        if mod == CONCEPTS_BUCKET or len(syms) < min_symbols:
            continue
        if mod in test_modules and not include_tests:
            continue
        hot = sorted(syms, key=lambda t: t[3], reverse=True)[:DEFAULT_MAX_EXCERPTS]
        outs = sorted(((t, c) for (f, t), c in dep_out.items() if f == mod), key=lambda x: -x[1])[:8]
        ins = sorted(((f, c) for (f, t), c in dep_out.items() if t == mod), key=lambda x: -x[1])[:8]
        doc_files = sorted(docs.get(mod, ()), key=lambda p: ("readme" not in p.lower(), p))[:2]
        tested_by = sorted(f for (f, t), _c in dep_out.items() if t == mod and f in test_modules)
        specs.append(PageSpec("module", mod, len(files[mod]), len(syms), doc_files, hot, outs, ins,
                              tested_by=tested_by))

    specs.sort(key=lambda s: s.symbols, reverse=True)
    return specs if top_k is None else specs[:top_k]


def _match_seed(node: dict, seed: str) -> bool:
    needle = seed.lower()
    return (needle in str(node.get("id", "")).lower()
            or needle in str(node.get("label", "")).lower()
            or needle in str(node.get("source_file", "")).lower())


def plan_flows(
    nodes: list[dict],
    links: list[dict],
    flows_config: list[dict],
    *,
    module_depth: int = DEFAULT_MODULE_DEPTH,
    depth: int = DEFAULT_FLOW_DEPTH,
) -> list[PageSpec]:
    """Cross-cutting flow pages: BFS over the graph from user-declared seeds.

    Config shape (isidore.json): {"flows": [{"name": "grant-issue", "seeds": ["grants.py", "cmd_grant"]}]}
    """
    by_id = {n["id"]: n for n in nodes if "id" in n}
    adjacency: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for link in links:
        s, t = link.get("source"), link.get("target")
        rel = link.get("relation", "related")
        if isinstance(s, str) and isinstance(t, str) and s in by_id and t in by_id:
            adjacency[s].append((t, rel))
            adjacency[t].append((s, f"~{rel}"))    # reverse edge, marked

    specs: list[PageSpec] = []
    for flow in flows_config:
        name, seeds = flow.get("name"), flow.get("seeds", [])
        if not name or not seeds:
            continue
        seed_ids = [n["id"] for n in nodes if "id" in n and any(_match_seed(n, s) for s in seeds)]
        visited: set[str] = set(seed_ids)
        edges: list[tuple[str, str, str]] = []
        queue = deque((sid, 0) for sid in seed_ids)
        while queue:
            current, dist = queue.popleft()
            if dist >= depth:
                continue
            for neighbor, rel in adjacency.get(current, ()):
                if not rel.startswith("~"):
                    edges.append((current, rel, neighbor))
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, dist + 1))

        touched = sorted({module_of(by_id[v].get("source_file"), module_depth)
                          for v in visited if by_id[v].get("source_file")})
        deg = Counter(v for e in edges for v in (e[0], e[2]))
        hot = []
        for node_id, _count in deg.most_common(DEFAULT_MAX_EXCERPTS):
            n = by_id[node_id]
            if n.get("source_file"):
                hot.append((n.get("label", node_id), n["source_file"],
                            n.get("source_location") or "", deg[node_id]))
        spec = PageSpec("flow", str(name), hot_symbols=hot, modules=touched,
                        flow_edges=[(by_id[a].get("label", a), rel, by_id[b].get("label", b))
                                    for a, rel, b in edges[:60]])
        specs.append(spec)
    return specs


def suggest_flows(nodes: list[dict], links: list[dict], *,
                  module_depth: int = DEFAULT_MODULE_DEPTH, top_n: int = 8) -> list[dict]:
    """Candidate flows: the heaviest cross-module bridges, with their busiest bridge symbol."""
    by_id = {n["id"]: n for n in nodes if "id" in n}
    bridges: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for link in links:
        s, t = by_id.get(link.get("source")), by_id.get(link.get("target"))
        if not s or not t:
            continue
        ms = module_of(s.get("source_file"), module_depth)
        mt = module_of(t.get("source_file"), module_depth)
        if ms != mt and CONCEPTS_BUCKET not in (ms, mt):
            bridges[(ms, mt)][s.get("label", s["id"])] += 1
    ranked = sorted(bridges.items(), key=lambda kv: -sum(kv[1].values()))[:top_n]
    return [
        {"name": f"{a.split('/')[-1]}-to-{b.split('/')[-1]}", "links": sum(c.values()),
         "modules": [a, b], "seeds": [symbol for symbol, _n in c.most_common(2)]}
        for (a, b), c in ranked
    ]


# ------------------------------------------------------------------- context

def read_excerpt(repo: Path, source_file: str, location: str,
                 radius: int = DEFAULT_EXCERPT_RADIUS) -> str:
    """±radius lines around a graph `L<n>` location. Tolerates stale files/locations."""
    match = re.match(r"L(\d+)", location or "")
    path = repo / source_file
    if not match or not path.is_file():
        return ""
    center = int(match.group(1))
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    lo, hi = max(0, center - 1 - radius), min(len(lines), center - 1 + radius + 1)
    body = "\n".join(f"{i + 1}: {lines[i]}" for i in range(lo, hi))
    return f"--- excerpt {source_file}:{center} ---\n{body}\n"


def git_log_for(repo: Path, pathspec: str, n: int = 8) -> str:
    try:
        out = subprocess.run(["git", "log", "--oneline", f"-{n}", "--", pathspec],
                             cwd=repo, capture_output=True, encoding="utf-8", errors="replace",
                             timeout=30, check=False)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def assemble_context(repo: Path, spec: PageSpec, *,
                     max_chars: int = DEFAULT_MAX_PROMPT_CHARS) -> tuple[str, list[str]]:
    """Gather one page's facts. Returns (context, truncation-warnings)."""
    if spec.kind == "flow":
        parts = [
            f"flow: {spec.name}",
            "modules involved: " + (", ".join(spec.modules) or "(unknown)"),
            "graph edges (source --relation--> target):\n"
            + ("\n".join(f"  {a} --{rel}--> {b}" for a, rel, b in spec.flow_edges) or "  (none)"),
            "most connected nodes in this flow: "
            + (", ".join(f"{lbl} [{f}:{loc or '?'}] deg={d}"
                         for lbl, f, loc, d in spec.hot_symbols) or "(none)"),
        ]
    else:
        parts = [
            f"module: {spec.name}",
            f"files: {spec.files} · code symbols: {spec.symbols}",
            "depends on (cross-module, link count): "
            + (", ".join(f"{m} ({c})" for m, c in spec.deps_out) or "(none)"),
            "depended on by: " + (", ".join(f"{m} ({c})" for m, c in spec.deps_in) or "(none)"),
            "tested by (test modules that import it): " + (", ".join(spec.tested_by) or "(none)"),
            "most connected symbols: "
            + (", ".join(f"{lbl} [{f}:{loc or '?'}] deg={d}"
                         for lbl, f, loc, d in spec.hot_symbols) or "(none)"),
        ]
        log = git_log_for(repo, spec.name)
        if log:
            parts.append(f"recent git history:\n{log}")
        for doc in spec.doc_files:
            path = repo / doc
            if path.is_file():
                head = "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[:150])
                parts.append(f"--- doc {doc} (first lines) ---\n{head}")

    for _lbl, f, loc, _deg in spec.hot_symbols:
        excerpt = read_excerpt(repo, f, loc)
        if excerpt:
            parts.append(excerpt)

    warnings: list[str] = []
    context = "\n\n".join(parts)
    if len(context) > max_chars:
        context = context[:max_chars]
        warnings.append(f"{spec.name}: context truncated to {max_chars} chars (budget)")
    return context, warnings


def prompt_for(spec: PageSpec, context: str) -> str:
    template = FLOW_PROMPT if spec.kind == "flow" else MODULE_PROMPT
    return (template.format(name=spec.name, facts=context)
            + CLAIMS_PROMPT_ADDENDUM + FINDINGS_PROMPT_ADDENDUM)


def context_hash(prompt: str) -> str:
    """Content-addressed page identity: same prompt -> nothing to regenerate."""
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------- lint

_PATH_TOKEN = re.compile(
    r"\b[\w][\w./\\-]*\.(?:py|ts|tsx|js|jsx|kt|kts|rs|go|java|rb|md|json|ya?ml|toml|sh|ps1|cfg|ini)\b"
)


def lint_cited_paths(markdown: str, repo: Path) -> list[str]:
    """File-looking paths cited in the prose that do NOT exist in the repo."""
    missing: list[str] = []
    # Strip triple-backtick code blocks to avoid scanning dummy code paths
    clean_md = re.sub(r"```.*?```", "", markdown, flags=re.DOTALL)
    
    # System placeholders from prompts to ignore
    SYSTEM_PLACEHOLDER_PATHS = {"src/pkg/x.py", "pkg/x.py", "src/x.py"}

    for token in sorted({m.group(0) for m in _PATH_TOKEN.finditer(clean_md)}):
        rel = token.replace("\\", "/").lstrip("/")
        if "/" not in rel:
            continue  # bare names like config.json are too false-positive-prone
        if rel in SYSTEM_PLACEHOLDER_PATHS:
            continue
        if not (repo / rel).exists():
            missing.append(rel)
    return missing


def annotate_unverified_paths(markdown: str, missing: set[str]) -> str:
    """Annotate every cited path that does not exist in the repo, inline and visibly — never strip
    the prose. Deterministic and reversible: the next successful regeneration replaces the page."""
    def _mark(match: re.Match) -> str:
        token = match.group(0)
        if token.replace("\\", "/").lstrip("/") in missing:
            return f"{token} [⚠ isidore: path not found]"
        return token
    return _PATH_TOKEN.sub(_mark, markdown)


def _split_negative_existential(items: list[dict], key: str) -> tuple[list[dict], int]:
    """Drop items whose `key` text asserts existential absence (unanchorable). Returns (kept, n)."""
    kept = [it for it in items if not is_negative_existential(it.get(key, ""))]
    return kept, len(items) - len(kept)


# --------------------------------------------------------------------- state

def load_state(wiki_dir: Path) -> dict:
    path = wiki_dir / STATE_FILENAME
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"pages": {}}


def save_state(wiki_dir: Path, state: dict) -> None:
    wiki_dir.mkdir(parents=True, exist_ok=True)  # WIKI_DIRNAME may be nested (e.g. doc/isidore)
    (wiki_dir / STATE_FILENAME).write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


# ------------------------------------------------------------------- config

def load_config(repo: Path) -> dict:
    path = repo / "isidore.json"
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {}


# -------------------------------------------------------------------- scope

def _match_only(spec: PageSpec, selectors: list[str]) -> bool:
    """A page matches a selector if the selector equals its filename, or is a prefix of / substring
    of its module path or name. Loose on purpose — the compile reports `scoped: N of M` so the user
    sees the breadth."""
    for sel in selectors:
        sel = sel.strip()
        if not sel:
            continue
        if spec.filename == sel or spec.name == sel:
            return True
        if spec.name.startswith(sel.rstrip("/")) or sel in spec.filename or sel in spec.name:
            return True
    return False


def _resolve_scope(nodes, links, specs, flows, claim_stale, repo, state, *, module_depth,
                   only, changed, since, affected_depth, result) -> "set[str] | None":
    """Compute the eligible page filenames for this run, or None for a full compile."""
    if only:
        pages = {s.filename for s in specs if _match_only(s, only)}
        result.warnings.append(f"scoped by --only to {len(pages)} of {len(specs)} planned page(s)")
        return pages
    if not changed:
        return None
    ref = since or state.get("commit")
    if not ref:
        result.warnings.append("--changed had no baseline commit (never compiled here) — full compile")
        return None
    clines = changed_lines(repo, ref)
    csyms = changed_symbols(nodes, clines)
    amods = affected_modules(nodes, links, csyms, module_depth=module_depth, depth=affected_depth)
    pages = {s.filename for s in specs if s.kind == "module" and s.name in amods}
    pages |= {s.filename for s in flows if set(s.modules) & amods}   # flows touching an affected zone
    pages |= set(claim_stale)                                        # always refresh drifted claims
    result.warnings.append(
        f"scoped by --changed since {ref[:12]}: {len(clines)} file(s), {len(csyms)} symbol(s), "
        f"{len(amods)} affected module(s) -> {len(pages)} page(s)")
    return pages


# ------------------------------------------------------------------ compile

@dataclass
class CompileResult:
    planned: int = 0
    dirty: list[str] = field(default_factory=list)
    generated: list[str] = field(default_factory=list)
    skipped_by_cap: list[str] = field(default_factory=list)
    pruned: list[str] = field(default_factory=list)
    quarantined: list[str] = field(default_factory=list)
    retries: int = 0
    lint_findings: dict[str, list[str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    findings_kept: int = 0
    findings_dropped: int = 0
    findings_dropped_negative: int = 0
    claims_total: int = 0
    claims_dropped: int = 0
    claims_dropped_negative: int = 0
    claims_repaired: int = 0
    claims_stale_pages: list[str] = field(default_factory=list)
    security_flagged: list[str] = field(default_factory=list)  # pages with a forced SECURITY banner
    # PCP (ADR-0033): pages that got a re-verifiable certificate, aggregate verified mass, and the
    # deterministic-mark / reconciler counts for this run.
    certificates: list[str] = field(default_factory=list)
    verified_mass: dict = field(default_factory=lambda: {"green": 0, "yellow": 0, "gray": 0})
    marks_raised: int = 0
    reconcile_violations: int = 0
    claims_refuted: int = 0   # typed claims the verifier proved FALSE -> archived, never published
    # Certificate drift (T-e46b). A page can pass every staleness check and still have a certificate
    # that no longer describes it. Split by who can fix it: `certs_refuted` states something the code
    # now denies and needs new prose (so it is DIRTY); `certs_repairable` only needs the oracles
    # re-run, which `isidore recertify` does for nothing — compile must not burn a call on it.
    certs_refuted: list[str] = field(default_factory=list)
    certs_repairable: list[str] = field(default_factory=list)
    # page filename -> the exact prompt this run would send. Lets a caller BE the model (see
    # handoff.py): the prompts are already in memory, so carrying them costs nothing.
    prompts: dict[str, str] = field(default_factory=dict)
    # Incremental updates (revise.py): dirty pages answered as a revision of their current text, how
    # many sections were actually rewritten, and claims carried over at 0 LLM.
    revised: list[str] = field(default_factory=list)
    sections_rewritten: int = 0
    claims_carried: int = 0
    # Prose `path:line` citations re-pointed at 0 LLM, and those whose cited content changed.
    citations_moved: int = 0
    citations_stale: list[str] = field(default_factory=list)


def _newer_than_graph(repo: Path, graph_path: Path, nodes: list[dict]) -> list[str]:
    """Source files the graph describes that were modified after the graph was written."""
    try:
        built = graph_path.stat().st_mtime
    except OSError:
        return []
    newer = []
    for rel in sorted({n["source_file"] for n in nodes if n.get("source_file")}):
        try:
            if (repo / rel).stat().st_mtime > built + 1:
                newer.append(rel)
        except OSError:
            continue
    return newer


def compile_wiki(
    repo: Path,
    *,
    graph_path: Path | None = None,
    execute: bool = False,
    generator=None,
    module_depth: int = DEFAULT_MODULE_DEPTH,
    top_k: int = DEFAULT_TOP_K_PAGES,
    min_symbols: int = DEFAULT_MIN_SYMBOLS,
    max_calls: int = DEFAULT_MAX_CALLS,
    max_prompt_chars: int = DEFAULT_MAX_PROMPT_CHARS,
    flows_config: list[dict] | None = None,
    only: list[str] | None = None,
    changed: bool = False,
    since: str | None = None,
    affected_depth: int = 1,
    rewrite: bool = False,
    document_tests: bool = False,
) -> CompileResult:
    """Run the pipeline. With execute=False no LLM is called and no page is written.

    Scoping (never deletes — prune is disabled whenever a scope is active):
      only     restrict to pages whose module/filename matches one of these selectors.
      changed  restrict to pages in the blast radius of the git changes since `since` (default: the
               commit recorded at the last compile) — the changed modules plus their dependents
               (fan-in, `affected_depth` hops) plus any claim-stale pages.

    Incremental by default (revise.py): a page is dirty when its SEMANTIC facts change, and a dirty
    page that already exists is revised — only its affected sections are rewritten. `rewrite=True`
    regenerates dirty pages from scratch instead.
    """
    result = CompileResult()
    if graph_path is None or not graph_path.is_file():
        raise FileNotFoundError(
            f"no structure graph found for {repo} — run `isidore scan` (any language, zero-dep) "
            "or point --graph at a graph.json (see README for the format)")

    nodes, links, commit = load_graph(graph_path)
    # Exclude gitignored/untracked paths (build artifacts) from ANY producer's graph. A raw
    # filesystem walk (ours or Graphify's) indexes e.g. a Gradle/Chaquopy copy of a source tree
    # as a phantom duplicate module with stale symbols; git is the source of truth for real code.
    nodes, links, dropped_paths = restrict_to_tracked(nodes, links, repo)
    # A graph older than the code it describes positions every excerpt window on old line numbers:
    # the facts, the fingerprints recorded from them and the line numbers shown to the model are all
    # misaligned. Found when a page recorded against such a graph came back "changed" next run with
    # nothing changed. Said out loud rather than refused: the graph may come from another producer.
    stale_graph = _newer_than_graph(repo, graph_path, nodes)
    if stale_graph:
        result.warnings.append(
            f"the structure graph is older than {len(stale_graph)} file(s) it describes "
            f"({', '.join(stale_graph[:3])}{' ...' if len(stale_graph) > 3 else ''}) — run "
            "`isidore scan` first, or facts and line numbers are computed from stale positions")
    if dropped_paths:
        sample = ", ".join(sorted(dropped_paths)[:3])
        result.warnings.append(
            f"excluded {len(dropped_paths)} gitignored/untracked path(s) from the graph "
            f"(build artifacts / vendored trees, not tracked source): {sample}"
            + (" ..." if len(dropped_paths) > 3 else ""))
    all_modules = plan_pages(nodes, links, module_depth=module_depth, top_k=None,
                             min_symbols=min_symbols, include_tests=document_tests)
    flows = plan_flows(nodes, links, flows_config or [], module_depth=module_depth)
    specs = all_modules[:top_k] + flows
    result.planned = len(specs)

    wiki_dir = repo / WIKI_DIRNAME
    state = load_state(wiki_dir)
    pages_state: dict = state.setdefault("pages", {})

    # staleness de claims: re-hash de la evidencia — 0 llamadas LLM, corre SIEMPRE (dry-run incl.)
    claim_stale = stale_pages(repo, pages_state)
    result.claims_stale_pages = sorted(claim_stale)

    # Scope: which page filenames are eligible this run (None = all). Prune is disabled while any
    # scope is active — scoping documents a zone, it must never delete another zone's page.
    scope_pages = _resolve_scope(nodes, links, specs, flows, claim_stale, repo, state,
                                 module_depth=module_depth, only=only, changed=changed,
                                 since=since, affected_depth=affected_depth, result=result)
    scoped = scope_pages is not None

    # PCP wiring (ADR-0033): the verify context is built once, before dirtiness is decided — the
    # certificate check below needs it, and the generation loop reuses it.
    verify_ctx = VerifyContext(repo=repo, nodes=nodes, links=links, commit=commit)

    # Prose citations follow the code at 0 LLM (citations.py), and they do it BEFORE anything is
    # judged or revised: a revision prompt must show the model its page with correct line numbers, or
    # a NO-CHANGES reply would keep — and re-anchor — citations that drifted. A dry run corrects in
    # memory only; `--execute` writes the page and its certificate. Without this, every section an
    # incremental compile rightly kept drifted with each edit above the lines it cites.
    page_texts: dict[str, str] = {}
    # (page, corrected text, anchors, citations moved) — applied only once the run is known to go
    # ahead, after the provider gate below. Written here, a run that then stopped for a missing
    # model left pages re-pointed on disk with their anchors never saved (found in a live round trip).
    citation_writes: list[tuple[str, str, dict, int]] = []
    execute_touched_citations = False
    # Every compiled page, not only the ones planned this run: `top_k` decides which pages get prose,
    # but a page past it still exists and is still read. Keeping its citations right costs nothing —
    # before, twenty of isidore's own sixty pages (handoff.py's among them) were never touched again.
    for name in sorted(pages_state):
        page_file, entry = wiki_dir / name, pages_state[name]
        if (scoped and name not in scope_pages) or not isinstance(entry, dict) \
                or not page_file.is_file():
            continue
        text = page_file.read_text(encoding="utf-8")
        if "citations" not in entry:            # written before anchors: validated migration first
            new_text, moved = migrate_by_symbol(repo, text)
            anchors, stale = anchors_for(repo, new_text), []
        else:
            new_text, anchors, moved, stale = repoint(repo, text, entry["citations"])
        page_texts[name] = new_text
        result.citations_moved += moved
        result.citations_stale.extend(f"{name}: {c}" for c in stale)
        citation_writes.append((name, new_text, anchors, moved))

    contexts: dict[str, tuple[PageSpec, str, str]] = {}
    # page -> (mode, facts record, facts fingerprint, old page text for a revision)
    incremental: dict[str, tuple[str, dict, str, str]] = {}
    for spec in specs:
        if scoped and spec.filename not in scope_pages:
            continue      # out of scope: not assembled, not hash-checked, not generated, not touched
        context, warns = assemble_context(repo, spec, max_chars=max_prompt_chars)
        result.warnings.extend(warns)
        prompt = prompt_for(spec, context)
        digest = context_hash(prompt)
        prev = pages_state.get(spec.filename, {})
        record = facts_record(repo, spec, read_excerpt)
        fingerprint = facts_fingerprint(record)
        page_file = wiki_dir / spec.filename
        # WHETHER the page changed: its semantic facts, when the state knows them. A page compiled
        # before fingerprints existed falls back to the prompt hash — once; the next write records
        # its fingerprint, and a page that is not dirty adopts it at 0 LLM (below).
        facts_moved = (facts_fingerprint(prev["facts"]) != fingerprint if prev.get("facts")
                       else prev.get("context_hash") != digest)
        # WHAT gets rewritten: an existing, previously compiled page is revised, not regenerated.
        mode, old_page = MODE_FULL, ""
        if not rewrite and page_file.is_file() and prev.get("context_hash"):
            old_page = strip_security_banner(page_texts.get(spec.filename)
                                             or page_file.read_text(encoding="utf-8"))
            if prev.get("facts"):
                facts = facts_delta(prev["facts"], record, repo, spec, read_excerpt)
                prompt = revise_prompt(spec, old_page, facts or "(no semantic change in the facts; "
                                       "the page was flagged by its claims or certificate)",
                                       delta=True, addenda=CLAIMS_PROMPT_ADDENDUM
                                       + FINDINGS_PROMPT_ADDENDUM)
            else:
                prompt = revise_prompt(spec, old_page, context, delta=False,
                                       addenda=CLAIMS_PROMPT_ADDENDUM + FINDINGS_PROMPT_ADDENDUM)
            mode = MODE_REVISE
        contexts[spec.filename] = (spec, prompt, digest)
        incremental[spec.filename] = (mode, record, fingerprint, old_page)
        # A drifted certificate is not one condition but two, and only one of them is worth an LLM
        # call. `verify` used to fail both with no way out (T-e46b).
        cert_state = certificate_status(repo, wiki_dir / spec.filename, verify_ctx)
        if cert_state.refuted:
            result.certs_refuted.append(spec.filename)
        elif cert_state.status == CERT_DRIFTED:
            result.certs_repairable.append(spec.filename)
        if (facts_moved
                or spec.filename in claim_stale
                or bool(cert_state.refuted)
                or not (wiki_dir / spec.filename).is_file()):
            result.dirty.append(spec.filename)
    if result.certs_repairable:
        result.warnings.append(
            f"{len(result.certs_repairable)} page(s) have a stale certificate that re-running the "
            f"oracles repairs at 0 LLM — run `isidore recertify --write` "
            f"({', '.join(result.certs_repairable[:3])}"
            + (" ..." if len(result.certs_repairable) > 3 else "") + ")")

    # Deterministic dirty ordering so the --max-calls cap bites the LEAST important pages: pages a
    # previous run left pending (skipped by its cap) drain FIRST — never re-skip the same page
    # forever — then claim-stale pages, then heavily-depended-on (high fan-in) modules, then name.
    def _dirty_key(name: str) -> tuple:
        spec = contexts[name][0]
        prev = pages_state.get(name, {})
        fan_in = sum(c for _m, c in spec.deps_in) if spec.kind == "module" else 0
        return (0 if prev.get("pending") else 1, 0 if name in claim_stale else 1, -fan_in, name)
    result.dirty.sort(key=_dirty_key)

    # --max-calls 0 == unlimited (explicit opt-out of the bounded-cost default).
    unlimited = (max_calls == 0)
    calls_budget = float("inf") if unlimited else max_calls

    result.prompts = {name: contexts[name][1] for name in result.dirty}

    if not execute:
        cap = len(result.dirty) if unlimited else max_calls
        result.skipped_by_cap = result.dirty[cap:]
        for name in result.skipped_by_cap:
            result.warnings.append(f"{name}: dirty but over --max-calls={max_calls} cap (pending)")
        return result

    wiki_dir.mkdir(parents=True, exist_ok=True)  # parents: WIKI_DIRNAME may be nested (e.g. doc/isidore)
    if generator is None and result.dirty:
        # BEFORE the directory has a single new page in it, and before one byte of source is
        # assembled into a request. An injected generator is exempt because the caller wrote the
        # function that receives the prompt — `handoff` answers from disk and never opens a socket —
        # so the destination is theirs to know, not something this gate can see.
        disclosure = assert_may_send_source(f"source excerpts from {len(result.dirty)} page(s)")
        if disclosure:
            result.warnings.append(disclosure)
    # Built only when there is something to generate: a clean wiki refreshes its index, residue and
    # AGENTS.md at 0 LLM, and used to be refused for lacking a model it would never have called.
    generate = generator if generator is not None else (default_generator() if result.dirty
                                                        else None)
    # The gate is passed: now the citation corrections computed above may reach the disk.
    for name, new_text, anchors, moved in citation_writes:
        pages_state[name]["citations"] = anchors
        if moved:
            (wiki_dir / name).write_text(new_text, encoding="utf-8", newline="\n")
            reprose_certificate(wiki_dir / (name + CERT_SUFFIX), new_text)
            execute_touched_citations = True
    known_files = {n["source_file"] for n in nodes if n.get("source_file")}

    # Deterministic security marks, computed ONCE (0 LLM, before any generation). Per dirty page we
    # then build a re-verifiable certificate, reconcile the model's own outputs, and let danger marks
    # force the banner (monotonic escalation, invariant I10).
    all_marks = scan_marks(repo, verify_ctx)

    # A clean page compiled before fingerprints existed adopts its semantic fingerprint now, at 0 LLM:
    # it is clean by the old, stricter test, so its facts are the ones it was written against.
    dirty_set = set(result.dirty)
    for name, (_mode, record, fingerprint, _old) in incremental.items():
        entry = pages_state.get(name)
        if name not in dirty_set and entry and not entry.get("facts"):
            entry["facts"], entry["facts_fp"] = record, fingerprint

    calls_made = 0
    for name in result.dirty:
        if calls_made >= calls_budget:
            # over the call budget this run — mark pending so the NEXT run drains it first.
            result.skipped_by_cap.append(name)
            pages_state.setdefault(name, {})["pending"] = True
            result.warnings.append(f"{name}: dirty but over --max-calls={max_calls} cap (pending)")
            continue
        spec, prompt, digest = contexts[name]
        mode, record, fingerprint, old_page = incremental[name]

        def _read(raw: str, mode=mode, old_page=old_page) -> tuple[str | None, list, list, list]:
            """(page, claim rows, findings, sections rewritten). A revision is spliced onto the
            current page; an unusable one yields page None."""
            md, rows = parse_claims_block(raw)
            md, found = parse_findings_block(md)
            if mode != MODE_REVISE:
                return md, rows, found, []
            spliced = splice(old_page, md)
            return (None, rows, found, []) if spliced is None else (spliced[0], rows, found,
                                                                    spliced[1])

        markdown, raw_claims, page_findings, sections = _read(generate(prompt))
        calls_made += 1

        # Lint gate: a page citing paths that do not exist gets ONE bounded repair retry (the
        # phantom paths are named back to the model). The retry consumes the call budget — honest
        # cost. If it still fails, the page ships with each phantom citation annotated INLINE and
        # is marked quarantined; it is never silently emitted with a dead citation inside (Bug A).
        missing = lint_cited_paths(markdown, repo) if markdown is not None else []
        if missing and calls_made < calls_budget:
            result.retries += 1
            repair = prompt + LINT_REPAIR_ADDENDUM.format(
                paths="\n".join(f"  - {p}" for p in missing))
            markdown, raw_claims, page_findings, sections = _read(generate(repair))
            calls_made += 1
            missing = lint_cited_paths(markdown, repo) if markdown is not None else []

        if markdown is None:
            # A revision that is neither NO-CHANGES nor a set of `##` sections: keep the current page
            # and leave it dirty (pending) rather than guess which part the model meant.
            pages_state.setdefault(name, {})["pending"] = True
            result.skipped_by_cap.append(name)
            result.warnings.append(f"{name}: the revision reply had no `## ` sections and was not "
                                   f"NO-CHANGES — page kept as it was, still pending")
            continue
        if mode == MODE_REVISE:
            # Claims whose anchored line is still in place survive the revision at 0 LLM; the model
            # only adds claims about what changed. Same for the findings of files that still exist.
            carried = carry_claims(repo, pages_state.get(name, {}).get("claims", []))
            seen = {(r["statement"], r["evidence"]) for r in carried}
            raw_claims = carried + [r for r in raw_claims
                                    if (r["statement"], r["evidence"]) not in seen]
            result.claims_carried += len(carried)
            known = {(f.get("kind"), f.get("where"), f.get("note")) for f in page_findings}
            page_findings = page_findings + [
                {k: f[k] for k in ("kind", "where", "note") if k in f}
                for f in pages_state.get(name, {}).get("findings", [])
                if (f.get("kind"), f.get("where"), f.get("note")) not in known]
            result.revised.append(name)
            result.sections_rewritten += len(sections)

        quarantined = bool(missing)
        if missing:
            result.lint_findings[name] = missing
            markdown = annotate_unverified_paths(markdown, set(missing))
            result.quarantined.append(name)

        # Absence-hallucination backstop: claims/findings asserting existential absence cannot be
        # evidence-anchored (their "evidence" is the absence of code), so drop them by construction.
        raw_claims, neg_claims = _split_negative_existential(raw_claims, "statement")
        page_findings, neg_findings = _split_negative_existential(page_findings, "note")
        result.claims_dropped_negative += neg_claims
        result.findings_dropped_negative += neg_findings

        claims, claims_dropped, claims_repaired = anchor_claims(repo, raw_claims, known_files)
        result.claims_total += len(claims)
        result.claims_dropped += claims_dropped
        result.claims_repaired += claims_repaired
        kept, dropped = filter_findings(page_findings, repo)
        result.findings_kept += len(kept)
        result.findings_dropped += len(dropped)

        # deterministic security marks for THIS page's files (lane C): they enter as data, and via
        # monotonic escalation (I10) a danger mark forces the banner even if the LLM never mentions it.
        if spec.kind == "module":
            page_files = {n["source_file"] for n in nodes if n.get("source_file")
                          and module_of(n["source_file"], module_depth) == spec.name}
        else:
            mods = set(getattr(spec, "modules", []) or [])
            page_files = {n["source_file"] for n in nodes if n.get("source_file")
                          and module_of(n["source_file"], module_depth) in mods}
        page_marks = [m for m in all_marks if m.file in page_files]

        # Force the SECURITY banner: an LLM security suspect OR a deterministic danger mark prepends a
        # loud, code-not-prose warning. The narrative can be socially engineered into calling a
        # backdoor an "internal shortcut"; the banner is code, so the model cannot lower it.
        banner = security_banner(kept)
        danger = [m for m in page_marks if m.severity == "danger"]
        if not banner and danger:
            ev = "\n".join(f"> - `{m.file}:{m.line}` — {m.reason}" for m in danger)
            banner = ("> [!WARNING]\n> **SECURITY — deterministic detectors flagged this code (0 LLM). "
                      "Verify; never document as an intended feature.**\n>\n" + ev)
        if banner:
            markdown = insert_security_banner(markdown, banner)
            result.security_flagged.append(name)

        # reconcile the model's own outputs (lane B): prose vs findings vs claims vs marks -> internal
        # contradictions (the vigil case). 0 LLM.
        violations = reconcile(markdown, kept, claims, page_marks)

        # per-page H2-level changelog: capture the old prose before overwriting, carry the page's
        # history forward, and record what changed in its understanding (0 LLM).
        page_path = wiki_dir / name
        old_content = page_path.read_text(encoding="utf-8") if page_path.is_file() else ""
        prev_history = pages_state.get(name, {}).get("history", [])
        page_path.write_text(markdown, encoding="utf-8", newline="\n")
        import time
        iso_now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # build + persist the re-verifiable certificate (lane A): verify each typed claim against the
        # graph/AST, classify prose mass, hash the prose (tamper anchor). Written next to the page.
        cert = build_certificate(name, markdown, claims, verify_ctx, marks=page_marks,
                                 violations=violations)
        degenerate = degenerate_certificate(cert)
        if degenerate:
            # A certificate with thousands of violations and a handful of claims is not a
            # certificate, it is a symptom — and writing it silently is how one reached 13 MB and
            # 405,704 lines in GIMO before anyone read the number. Refuse it, keep the page
            # quarantined, and say what is wrong.
            result.warnings.append(f"{name}: {degenerate} — certificate NOT written; the page is "
                                   f"quarantined. This usually means the page has no stable ground "
                                   f"truth to check its prose against.")
            result.quarantined.append(name)
        else:
            write_certificate(cert, wiki_dir / (name + CERT_SUFFIX))
        result.certificates.append(name)
        result.marks_raised += len(page_marks)
        result.reconcile_violations += len(violations)
        result.verified_mass["green"] += cert.mass.green
        result.verified_mass["yellow"] += cert.mass.yellow
        result.verified_mass["gray"] += cert.mass.gray

        # QUARANTINE refuted claims: a predicate the verifier proved FALSE is a MODEL ERROR — it is
        # kept in the certificate (audit trail, `refuted`) but NEVER published as knowledge. The
        # model can hallucinate; its hallucination does not reach the wiki. TRUE/UNDECIDABLE/anchored
        # claims are published; the sentence behind a refuted claim already reads gray (unproven).
        from .pcp import FALSE as _FALSE
        published = [cv for cv in cert.claims if cv.verdict != _FALSE]
        result.claims_refuted += sum(1 for cv in cert.claims if cv.verdict == _FALSE)
        claims_with_verdicts = [{"id": cv.id, "statement": cv.statement, "evidence": cv.evidence,
                                 "ehash": cv.ehash, "predicate": cv.predicate, "verdict": cv.verdict}
                                for cv in published]
        pages_state[name] = {"context_hash": digest, "kind": spec.kind, "name": spec.name,
                             "findings": kept, "claims": claims_with_verdicts,
                             "quarantined": quarantined, "history": prev_history,
                             "compiled_at": iso_now, "facts": record, "facts_fp": fingerprint,
                             "mode": mode, "citations": anchors_for(repo, markdown)}
        record_page_change(pages_state[name], commit, old_content, markdown)
        result.generated.append(name)

    if execute_touched_citations or result.generated:
        # A module page's certificate moved (re-pointed citations, or a page written this run), so the
        # area and product pages that hash it are stale by construction. Repair exactly those, at
        # 0 LLM — `recertify` never rewrites a page whose claims the code now refutes. Before this,
        # every compile left `verify` red on the pyramid until someone ran `recertify --write`.
        from .recertify import _level, recertify
        above = [p.name for p in wiki_dir.glob("*.md") if _level(p.name) > 1]
        if above:
            recertify(repo, only=above, write=True)

    # prune only when the MODULE/FLOW left the graph/config — never because of a smaller top-k, and
    # NEVER under a scope (--only/--changed only saw a slice of the repo; deleting the rest would be
    # catastrophic data loss).
    eligible = {s.filename for s in all_modules} | {s.filename for s in flows}
    if not scoped:
        for name in [n for n in pages_state if n not in eligible]:
            # The certificate goes with its page: left behind, it described prose that no longer
            # existed (and kept a pruned page's claims looking alive to anything reading certs).
            for stale_file in (wiki_dir / name, wiki_dir / (name + CERT_SUFFIX)):
                if stale_file.is_file():
                    stale_file.unlink()
            del pages_state[name]
            result.pruned.append(name)

    module_specs = all_modules[:top_k]
    (wiki_dir / "quickstart.md").write_text(
        render_quickstart(module_specs, flows, commit), encoding="utf-8", newline="\n")
    (wiki_dir / "index.toon").write_text(
        render_toon_index(module_specs, flows, commit), encoding="utf-8", newline="\n")

    # residuo: findings LLM acumulados en el estado (sobreviven compilaciones incrementales)
    # + residuos deterministas recalculados (gratis) — todo a findings.toon, nunca a las páginas
    llm_findings = [f for page in pages_state.values() for f in page.get("findings", [])]
    # `resolved` is re-read from the ledger NOW: the flag stored with a page is the one it had when
    # that page was compiled, so a finding resolved afterwards stayed a SECURITY row until its page
    # happened to be regenerated.
    for f in llm_findings:
        f["resolved"] = is_finding_resolved(repo, f.get("id") or finding_id(f))
    planned_modules = {s.name for s in module_specs}
    # Markers left in tests (TODO, FIXME) still count, although tests get no page of their own.
    source_files = {n["source_file"] for n in nodes
                    if n.get("source_file") and n.get("file_type") == "code"
                    and (module_of(n["source_file"], module_depth) in planned_modules
                         or is_test_path(n["source_file"]))}
    (wiki_dir / FINDINGS_FILENAME).write_text(
        render_findings(
            llm_findings,
            harvest_todos(repo, source_files),
            orphan_file_candidates(nodes, links),
            coverage_gap_candidates(module_specs),
            risk_hotspots(repo, module_specs),
            commit,
        ), encoding="utf-8", newline="\n")

    # AGENTS.md is the one PRE-EXISTING file we touch — preserve its line-ending style so we don't
    # rewrite every line (CRLF->LF) and turn a 6-line insert into a whole-file diff. Read raw bytes
    # to detect CRLF before universal-newline translation hides it.
    # Both files, because a repo may carry either: AGENTS.md is the cross-vendor convention and
    # CLAUDE.md is Claude Code's. An absent CLAUDE.md is NOT created — writing a config file into
    # someone's repository because they compiled a wiki would be presumptuous.
    block = agents_md_block(knowledge=knowledge_summary())
    for name in ("AGENTS.md", "CLAUDE.md"):
        target = repo / name
        if name != "AGENTS.md" and not target.is_file():
            continue
        raw = target.read_bytes() if target.is_file() else b""
        uses_crlf = b"\r\n" in raw
        existing = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
        merged = upsert_agents_block(existing, block).encode("utf-8")
        if uses_crlf:
            merged = merged.replace(b"\n", b"\r\n")
        if merged != raw:              # idempotent: identical content leaves the file untouched
            target.write_bytes(merged)

    (wiki_dir / CLAIMS_FILENAME).write_text(
        render_claims(repo, pages_state, commit), encoding="utf-8", newline="\n")

    # Advance the --changed baseline only when this run actually covered every change since it: a
    # full compile does, and so does --changed (it refreshed the blast radius). --only saw a slice,
    # so it must NOT move the baseline or the next --changed would skip the unscoped changes. The
    # dependency fingerprint (for `isidore impact`'s emergent-edge detection) advances on the same
    # rule — it records the coupling graph the user has acknowledged.
    if not only:
        state["commit"] = commit
        state["deps"] = sorted([ms, mt, c] for (ms, mt), c in
                               module_dep_edges(nodes, links, module_depth).items())

    # journal this run for `isidore stats` (cost telemetry + unstable-page detection, 0 LLM).
    append_run(state, {
        "commit": (commit or "?")[:12],
        "planned": result.planned,
        "dirty": len(result.dirty),
        "generated": len(result.generated),
        "skipped": len(result.skipped_by_cap),
        "quarantined": len(result.quarantined),
        "retries": result.retries,
        "calls_saved": max(0, len(contexts) - len(result.dirty)),
        "generated_pages": list(result.generated),
    })
    save_state(wiki_dir, state)
    return result


__all__ = [
    "CompileResult", "GenerationError", "PageSpec", "assemble_context", "compile_wiki",
    "context_hash", "lint_cited_paths", "load_config", "plan_flows", "plan_pages",
    "prompt_for", "read_excerpt", "suggest_flows",
]
