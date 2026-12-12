# Graph Report - isidore  (2026-12-12)

## Corpus Check
- 170 files · ~148,091 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 2032 nodes · 4802 edges · 108 communities (102 shown, 6 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 146 edges (avg confidence: 0.64)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d1e824ea`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_handoff.py
- Path
- compile_wiki
- test_units.py
- IngestOptions
- verify.py
- prompt_id
- quickstart.md
- test_whatsnew.py
- impact.py
- claims.py
- load_graph
- test_llm_anthropic.py
- qa.py
- citations.py
- build_cards
- anchor_claims
- Isidore v2 — Incremental compilation, impact detection & residue mining
- test_surface.py
- iter_items
- hackernews.py
- humanpack.py
- store.py
- isidore/__init__.py
- test_source_disclosure_gate.py
- graph.py
- handoff.py
- test_mcp_barrier.py
- PCP_SEAMS — the frozen interface for Proof-Carrying Prose (ADR-0033, phase P0)
- read_certificate
- check
- render.py
- isidore
- auth.py
- isidore-wiki
- cli.py
- Gmail — instance recipe for the MCP connector
- assemble_topic_context
- pipeline.py
- test_wiki_dir_env.py
- _JsonRpcClient
- test_connect_cli.py
- parse_claims_block
- clean_sig
- langspec.py
- test_pcp_seams.py
- src-isidore-export_py.md
- src-isidore-impact_py.md
- src-isidore-journal_py.md
- src-isidore-llm_py.md
- svc.md
- Claims (TOON)
- Findings (TOON)
- Index (TOON)
- test_incremental.py
- pyramid.py
- restrict_to_tracked
- _make_repo
- git_listed_files
- test_langspec.py
- src-isidore-plain_py.md
- src-isidore-toon_py.md
- FakeStream
- overview.md
- surface.py
- pcp.py
- render_whatsnew_toon
- knowledge.py
- strip_inline_claim_rows
- build_delta
- whatsnew.py
- src-isidore-changeset_py.md
- src-isidore-claims_py.md
- src-isidore-cli_py.md
- src-isidore-connectors.md
- src-isidore-detectors_py.md
- src-isidore-findings_py.md
- src-isidore-graph_py.md
- src-isidore-home_py.md
- src-isidore-humanpack_py.md
- src-isidore-knowledge_py.md
- src-isidore-langspec_py.md
- src-isidore-pcp_py.md
- src-isidore-pipeline_py.md
- src-isidore-pyramid_py.md
- src-isidore-qa_py.md
- src-isidore-surface_py.md
- src-isidore-verify_py.md
- src-isidore-whatsnew_py.md
- reconcile.py
- is_test_path
- _env_read_pattern
- scan_repo
- subsystem-src.md
- src-isidore-citations_py.md
- configured_wiki_dirname
- src-isidore-recertify_py.md
- src-isidore-render_py.md
- read_state
- Slack — instance recipe for the MCP connector
- llm.py
- test_wiki_not_input.py
- generate_prose
- src-isidore-connect_py.md
- _wikichain_verifier
- read_contracts
- src-isidore-revise_py.md
- src-isidore-handoff_py.md

## God Nodes (most connected - your core abstractions)
1. `compile_wiki()` - 116 edges
2. `VerifyContext` - 64 edges
3. `IngestOptions` - 54 edges
4. `run_whatsnew()` - 39 edges
5. `Predicate` - 35 edges
6. `compile_overview()` - 32 edges
7. `load_graph()` - 31 edges
8. `load_state()` - 31 edges
9. `_make_repo()` - 31 edges
10. `write_scan()` - 28 edges

## Surprising Connections (you probably didn't know these)
- `test_cli_reports_a_bad_ref_without_writing_an_artifact()` --calls--> `main()`  [INFERRED]
  tests/test_whatsnew.py → src/isidore/cli.py
- `test_cli_smoke()` --calls--> `main()`  [INFERRED]
  tests/test_whatsnew.py → src/isidore/cli.py
- `test_every_ingested_item_can_be_cited()` --calls--> `evidence_hash()`  [INFERRED]
  tests/test_connectors_f4.py → src/isidore/claims.py
- `test_the_mail_item_is_citable_end_to_end()` --calls--> `evidence_hash()`  [INFERRED]
  tests/test_connectors_f5.py → src/isidore/claims.py
- `test_only_ok_claims_are_exported_by_default()` --calls--> `check_claims()`  [INFERRED]
  tests/test_export.py → src/isidore/claims.py

## Import Cycles
- None detected.

## Communities (108 total, 6 thin omitted)

### Community 0 - "test_handoff.py"
Cohesion: 0.16
Nodes (30): apply(), emit(), Compile using the written answers. Identical pipeline to any other provider., Write one prompt file per dirty page. Returns (count, page names)., _answer_all(), _Args, `isidore handoff` — the caller is the model, so the source never leaves the…, A provider's budget bounds spend. There is no spend here, so a cap would only… (+22 more)

### Community 1 - "Path"
Cohesion: 0.27
Nodes (11): git_head(), _node_id(), Path, One Python file -> (nodes, containment links, imported module names). Exact,…, One non-Python file -> (nodes, containment links, imports) via the declarative…, A textual file we do not symbol-parse -> a single file node, so it still shows…, Route a file to the right scanner: exact ast for Python, the declarative engine…, _scan_bare_file() (+3 more)

### Community 2 - "compile_wiki"
Cohesion: 0.12
Nodes (46): compile_wiki(), context_hash(), lint_cited_paths(), plan_pages(), prompt_for(), Module pages from the graph: top-K modules holding at least min_symbols code…, Content-addressed page identity: same prompt -> nothing to regenerate., File-looking paths cited in the prose that do NOT exist in the repo. (+38 more)

### Community 3 - "test_units.py"
Cohesion: 0.07
Nodes (44): _cmd_findings(), _churn(), _comment_lines(), coverage_gap_candidates(), filter_findings(), finding_id(), findings_new(), harvest_todos() (+36 more)

### Community 4 - "IngestOptions"
Cohesion: 0.07
Nodes (33): IngestOptions, Caps and scoping for a run. All limits live here (in code), never in a prompt., (content with any delimiter-shaped line defanged, how many were found). Marked…, seal_content(), isolated_home(), fixture, usefixtures, F4 (ADR-0032): RSS, Hacker News and web-search — plus the injection defence… (+25 more)

### Community 5 - "verify.py"
Cohesion: 0.06
Nodes (89): AST, Module, Lane B (part 2) — claim->contract graduation + `isidore contracts`. (T-8dfc) A…, Check every promoted contract against the current graph. Pure, 0-LLM., verify_contracts(), Predicate, The result of checking one predicate against an oracle. `value` is…, Everything a verifier needs, assembled once per page/verify run. Read-only to… (+81 more)

### Community 6 - "prompt_id"
Cohesion: 0.67
Nodes (3): prompt_id(), Content identity of a prompt. The pairing key, so a response can only answer…, test_prompt_id_is_content_identity()

### Community 7 - "quickstart.md"
Cohesion: 0.33
Nodes (4): Knowledge home (local, not in this repo), Wiki (isidore), Modules, Wiki (isidore)

### Community 8 - "test_whatsnew.py"
Cohesion: 0.11
Nodes (36): Build the delta, optionally write the prose, and persist page + certificate., run_whatsnew(), WhatsnewResult, _commit(), _git(), _one_file_repo(), fixture, isidore whatsnew: the typed surface delta, its artifact, and the verification… (+28 more)

### Community 9 - "impact.py"
Cohesion: 0.08
Nodes (40): Counter, affected_modules(), changed_lines(), changed_symbols(), _git_diff(), _module_fan_in(), modules_of(), Path (+32 more)

### Community 10 - "claims.py"
Cohesion: 0.15
Nodes (26): check_claims(), claims_for_file(), claims_grep(), evidence_hash(), evidence_state(), _hash(), Path, Claims: the atomic, evidence-anchored form of wiki knowledge. A claim is a… (+18 more)

### Community 11 - "load_graph"
Cohesion: 0.16
Nodes (18): _cmd_scan(), load_graph(), Run the scanner and persist the graph to .isidore/graph.json., write_scan(), test_a_graph_older_than_the_code_is_said_out_loud(), fixture, Path, Tests are evidence, not pages. On isidore's own repo 23 of the 40 planned pages… (+10 more)

### Community 12 - "test_llm_anthropic.py"
Cohesion: 0.18
Nodes (18): anthropic_client(), generate_via_anthropic(), The official SDK client. The key comes from ISIDORE_ANTHROPIC_KEY_FILE (a 0600…, One page through the Claude API, with a hard spending cap. Fail-closed like the…, FakeClient, message(), parametrize, The native Anthropic provider (ISIDORE_PROVIDER=anthropic): no network, a fake… (+10 more)

### Community 13 - "qa.py"
Cohesion: 0.21
Nodes (21): load_knowledge_state(), answer_knowledge_offline(), answer_offline(), ask(), ask_knowledge(), gather_claims(), gather_evidence(), gather_knowledge_claims() (+13 more)

### Community 14 - "citations.py"
Cohesion: 0.09
Nodes (43): anchors_for(), _definition_lines(), _Files, _fingerprint(), _inside_block(), _matches(), migrate_by_symbol(), Match (+35 more)

### Community 15 - "build_cards"
Cohesion: 0.23
Nodes (14): _cmd_export_agora(), build_cards(), Path, export-agora — bridge isidore's verified claims into Living-Library card DRAFTS…, Return [(filename, content)] draft cards — one per wiki page with enough OK…, render_card(), _slug(), write_cards() (+6 more)

### Community 16 - "anchor_claims"
Cohesion: 0.13
Nodes (25): anchor_claims(), claim_id(), is_negative_existential(), True for statements asserting existential/definitional ABSENCE (unanchorable).…, Deterministic, ledger-friendly id: stable across runs for the same (statement,…, Repair a shortened citation to a real file, or None if it can't be resolved…, Quarantine filter + anchoring. Returns (anchored claims, dropped, repaired). A…, resolve_citation() (+17 more)

### Community 17 - "Isidore v2 — Incremental compilation, impact detection & residue mining"
Cohesion: 0.10
Nodes (19): 0 · Why (user directive), 10 · C8 — Semantic dirtiness + section-level revision (2026-09-29, supersedes the page-level half of §4), 11 · C9 — Prose citations follow the code (2026-09-29), 12 · C10 — Tests are evidence, not pages (2026-09-29), 1 · Verified bug diagnoses (2026-07-10, against real code — not reports), 2 · Design principles (unchanged bets, now enforced deeper), 3 · C0 — Scoped compile: `isidore compile --only <sel>[,<sel>…]`, 4 · C1+C2 — Change-driven compile: `isidore compile --changed [--since <ref>]` (+11 more)

### Community 18 - "test_surface.py"
Cohesion: 0.22
Nodes (19): extract_surface(), python_surface(), Exact surface of one Python source text, or None if it does not parse. None is…, Surface of one file's text, routed by extension. None = not comparable source.…, _by_name(), API surface extraction: qualified names, signatures as change keys, and the…, test_extract_surface_returns_none_for_non_code(), test_generic_surface_disambiguates_same_named_methods_of_different_classes() (+11 more)

### Community 19 - "iter_items"
Cohesion: 0.10
Nodes (29): _allowed(), McpConnector, Map tool name -> its MCP annotations via tools/list (paginated). Empty if the…, Normalise the allowlist into `{entry, arguments}` records, sorted for…, iter_items(), Yield stored items, newest run first. A corrupt/half-written JSONL line is…, Run ids from state (already newest-first); fall back to sorting the raw dir if…, _run_ids_newest_first() (+21 more)

### Community 20 - "hackernews.py"
Cohesion: 0.06
Nodes (72): Exception, all_connectors(), Connector, get(), IngestResult, _load_plugins(), Protocol, Connector protocol + registry (ADR-0032 F1). A connector ingests raw items from… (+64 more)

### Community 21 - "humanpack.py"
Cohesion: 0.05
Nodes (55): _looks_like_secret(), Path, Lane C — deterministic security detectors: entropy, sinks, topology. 0 LLM.…, Entropy + sink marks for one file. Never raises (unreadable file -> no marks)., Files reachable from an auth/secret/crypto root via imports (BFS, file-level).…, Run all three detector families over the repo -> deterministic marks. Pure,…, Shannon entropy per character (bits). Stdlib only., Return a reason if the literal is credential-shaped, else None. (+47 more)

### Community 22 - "store.py"
Cohesion: 0.13
Nodes (17): chash(), check_item_id(), prune_runs(), The raw store: immutable ingested items + per-connector cursor state (ADR-0032…, Drop all but the newest `keep` runs, deleting their raw dirs and trimming state., Raise ValueError if `item_id` cannot be addressed by a `src://` URI., A stable, addressable id from a stream name and whatever native id the source…, Append items as JSONL to `raw/<run_id>/items.jsonl`; stamp each with its… (+9 more)

### Community 23 - "isidore/__init__.py"
Cohesion: 0.08
Nodes (31): insert_security_banner(), is_security_finding(), True if a suspect reads as a security risk (hardcoded secret, auth bypass,…, A prominent, deterministic banner listing this page's security suspects — meant…, Place the banner right under the page's H1 (or at the very top if there is…, render_findings(), security_banner(), security_suspects() (+23 more)

### Community 24 - "test_source_disclosure_gate.py"
Cohesion: 0.09
Nodes (32): assert_may_send_source(), Classify wherever a compile would send this repository's source, as (kind,…, Fail closed unless the destination may see this repository's content. `what`…, source_destination(), clean_env(), _gp(), _make_repo(), fixture (+24 more)

### Community 25 - "graph.py"
Cohesion: 0.17
Nodes (15): GraphError, _is_binary(), _is_wiki_output(), _iter_source_files(), Structure graph: loading, module grouping, and a built-in multi-language…, Cheap binary guard: a NUL byte in the first few KB. Extension fast-paths run…, The repo-relative posix path of the wiki OUTPUT directory, normalised for…, The graph file exists but is not valid (malformed JSON or wrong shape). (+7 more)

### Community 26 - "handoff.py"
Cohesion: 0.21
Nodes (14): _cmd_handoff(), handoff_dir(), _plan(), Path, `isidore handoff` — let the CALLER be the model, instead of shipping the code…, Add `isidore handoff emit|apply` (registrar loop in cli.main)., The dry-run plan: which pages are dirty and what prompt each would send. 0 LLM., A generator that answers from disk. Raises GenerationError when an answer is… (+6 more)

### Community 27 - "test_mcp_barrier.py"
Cohesion: 0.15
Nodes (14): _name_looks_mutating(), (allowed, reason). Authority order: explicit readOnlyHint/destructiveHint >…, Fallback heuristic ONLY (not exhaustive): does the tool name contain a mutating…, _tool_read_only(), _FakeClient, parametrize, MCP connector read-only barrier (ADR-0032 F3). Regression for the review of…, Stands in for _JsonRpcClient: a server exposing one read tool, one write tool… (+6 more)

### Community 28 - "PCP_SEAMS — the frozen interface for Proof-Carrying Prose (ADR-0033, phase P0)"
Cohesion: 0.15
Nodes (12): Certificate (`<page>.md` → `<page>.md.cert.json`, alongside the page), CLI, Contracts (`contracts.json` in the wiki dir), File ownership matrix (nobody edits another lane's files), How each lane starts (all depend ONLY on P0 = T-1dc9), Marks (lane C output; also the golden `marks.json`), PCP_SEAMS — the frozen interface for Proof-Carrying Prose (ADR-0033, phase P0), Pipeline hooks (lane A wires; signatures frozen) (+4 more)

### Community 29 - "read_certificate"
Cohesion: 0.11
Nodes (41): Load a certificate from disk. Raises ValueError on malformed JSON (fail-closed…, read_certificate(), Re-run the oracles over every certified page. 0 LLM. Writes only with…, recertify(), _compile(), _fake_generator(), _fake_generator_with_a_lie(), Path (+33 more)

### Community 30 - "check"
Cohesion: 0.15
Nodes (17): check(), explain(), is_plain(), PlainRule, Pattern, Plain-language gate: can a reader who has never seen code use this sentence?…, Human-readable reason for a rejection, for the run summary and the journal., One named check. `kind` mirrors Vale's rule taxonomy so the intent of each is… (+9 more)

### Community 31 - "render.py"
Cohesion: 0.13
Nodes (20): agents_md_block(), knowledge_summary(), Deterministic outputs: quickstart.md, index.toon, llms.txt, and the AGENTS.md…, The self-reference an agent reads before touching the repo. 0 LLM, idempotent.…, `{path, pages, streams}` for the local knowledge home, or {} if there is none.…, Insert or replace the delimited block without touching the rest of the file…, render_quickstart(), render_toon_index() (+12 more)

### Community 32 - "isidore"
Cohesion: 0.11
Nodes (17): Bring your own graph, Config (`isidore.json`, optional), Design rules, isidore, Knowledge — the same contract, applied to what is NOT in your repo, Languages, License, One range, three readers (+9 more)

### Community 33 - "auth.py"
Cohesion: 0.32
Nodes (6): authenticate(), Auth service fixture for PCP lane tests. Line numbers are load-bearing: the…, Verify the caller's JWT and enforce the attempt ceiling., Token service fixture for PCP lane tests. verify_jwt is defined on L5 (cited by…, Return the decoded claims if the token's signature checks out, else None., verify_jwt()

### Community 35 - "cli.py"
Cohesion: 0.22
Nodes (17): _cmd_ask(), _cmd_compile(), _cmd_impact(), _cmd_stats(), _cmd_suggest_flows(), _cmd_sync(), main(), isidore — compile an agent-oriented wiki from your codebase's structure graph.… (+9 more)

### Community 36 - "Gmail — instance recipe for the MCP connector"
Cohesion: 0.12
Nodes (14): Gmail — instance recipe for the MCP connector, Sources, The config, The part you should actually worry about, Verifying it works, What it costs you to set up, What you get, Where the caps live (+6 more)

### Community 37 - "assemble_topic_context"
Cohesion: 0.15
Nodes (24): assemble_topic_context(), data_fence(), item_classification(), provider_is_trusted(), A per-assembly nonce for the excerpt delimiter. Ingested content is attacker-…, An item's confidentiality: `meta.classification`, else `classification:` in its…, Whether the operator has declared the configured LLM provider fit to receive…, Assemble items matching streams and filters into citable facts. External… (+16 more)

### Community 38 - "pipeline.py"
Cohesion: 0.06
Nodes (49): append_run(), Compile journal + per-page changelog — residue mining, all zero-LLM. Every…, Map each `## heading` to its body text (content before the first heading is…, (H2 headings whose content changed / were added / removed, new_line_count -…, Append an H2-level changelog entry to a page's state (capped). No-op if the…, record_page_change(), section_diff(), _sections() (+41 more)

### Community 39 - "test_wiki_dir_env.py"
Cohesion: 0.31
Nodes (7): ISIDORE_WIKI_DIR redirects the compiled-wiki output directory. WIKI_DIRNAME is…, A nested WIKI_DIRNAME (e.g. doc/isidore) must create its parents, not crash., _reload_render(), test_save_state_creates_nested_wiki_dir(), test_wiki_dirname_blank_env_falls_back(), test_wiki_dirname_defaults_to_wiki(), test_wiki_dirname_honors_env()

### Community 40 - "_JsonRpcClient"
Cohesion: 0.08
Nodes (20): BaseHTTPRequestHandler, _JsonRpcClient, Any, JSON-RPC 2.0 over the two MCP transports (spec 2025-06-18, basic/transports).…, The response to `want_id` if `message` is (or, as a batch, holds) it. Anything…, A server may ask the client something mid-request (`ping`, `roots/list`,…, Read SSE events until the one carrying the reply to `want_id`. Each event's…, The readable text of an MCP tool result, falling back to compact JSON. MCP… (+12 more)

### Community 41 - "test_connect_cli.py"
Cohesion: 0.05
Nodes (53): apply_settings(), parse_setting(), `key=value` -> (key, value). A value that parses as JSON is stored as JSON, so…, Fold `key=value` settings into a config. Repeating a key ACCUMULATES into a…, _cap_content(), GitRepoConnector, (item, None) for a changed repo, (None, None) if HEAD is unchanged, (None,…, Run a git command; return stdout or None on any failure (never raises). (+45 more)

### Community 42 - "parse_claims_block"
Cohesion: 0.13
Nodes (25): parse_claims_block(), parse_predicate_field(), Parse a claim's optional third field into a pcp.Predicate (or None). PCP typed-…, Split a generated page into (clean page, raw claim rows). Tolerant of malformed…, prose_hash(), Dispatch one predicate to its registered verifier. No verifier -> UNDECIDABLE…, The tamper-evidence anchor: sha256 of the page prose (full hex, this is a…, verify_predicate() (+17 more)

### Community 43 - "clean_sig"
Cohesion: 0.18
Nodes (11): clean_sig(), AsyncFunctionDef, _py_constant(), FunctionDef, _py_signature(), Collapse a declaration header into a stable one-line comparison key, readable…, The parameter list and return annotation, rendered from the AST rather than the…, A module-level binding -> (name, `= value`). Config constants are API: a… (+3 more)

### Community 44 - "langspec.py"
Cohesion: 0.26
Nodes (12): _brace(), _doc(), _js(), _kw_func(), _kw_type(), LanguageSpec, Pattern, Language-agnostic symbol extraction: one engine, the language is *data*.… (+4 more)

### Community 45 - "test_pcp_seams.py"
Cohesion: 0.23
Nodes (11): parse_predicate(), Parse "<kind>:<a>;<b>" -> Predicate, or None if absent/malformed/unknown-kind.…, parametrize, P0 gate (ADR-0033) — the frozen PCP seam parses its golden fixtures and exposes…, test_golden_certificate_round_trips(), test_golden_graph_loads(), test_golden_marks_and_pyramid_config_parse(), test_pcp_subcommands_are_registered() (+3 more)

### Community 46 - "src-isidore-export_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 47 - "src-isidore-impact_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 48 - "src-isidore-journal_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 49 - "src-isidore-llm_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 54 - "test_incremental.py"
Cohesion: 0.11
Nodes (43): load_state(), (preamble, [(heading title, full section text)]) split on `## ` headings., Apply a revision reply to the old page. Returns (new page, titles of…, _sections(), splice(), _commit(), _compile(), _git() (+35 more)

### Community 55 - "pyramid.py"
Cohesion: 0.06
Nodes (68): cert_file_digest(), sha256 of a certificate FILE as a pyramid page records it, line endings…, _chain_verdicts(), _cmd_overview(), _cmd_pyramid(), _cmd_subsystems(), compile_overview(), compile_subsystems() (+60 more)

### Community 56 - "restrict_to_tracked"
Cohesion: 0.20
Nodes (11): _norm_source_file(), Drop graph nodes whose source_file is gitignored/untracked, from ANY producer.…, restrict_to_tracked(), _git_repo(), A third-party graph (e.g. Graphify) that indexed a gitignored path gets cleaned…, Tracked code that is not part of the product (parked modules, a vendored copy)…, Init a minimal git repo at `path`; skip the test if git is unavailable., The reported GIMO bug: a gitignored build-artifact copy must NOT be indexed as… (+3 more)

### Community 57 - "_make_repo"
Cohesion: 0.29
Nodes (6): _make_repo(), fixture, Path, Three modules of twelve symbols each — over `min_symbols`, so each earns its…, No provider, no key, no network — the loop must work with nothing configured., repo()

### Community 58 - "git_listed_files"
Cohesion: 0.33
Nodes (7): git_listed_files(), isidore_ignored(), Repo files git tracks or would track: `git ls-files` cached + untracked-not-…, Patterns of `.isidoreignore` at the repo root: tracked code that is not the…, A subset of .gitignore, case-sensitive like git: `name/` is a directory of that…, read_isidoreignore(), test_isidoreignore_absent_or_unreadable_changes_nothing()

### Community 59 - "test_langspec.py"
Cohesion: 0.19
Nodes (17): extract(), _Pending, Extract (symbols, imported-module-names) from one file's source. symbols:…, The LanguageSpec for a file extension (lowercased), or None if we do not…, Blank out comment (and, by default, string) *contents*, preserving newlines and…, sanitize(), spec_for(), _names() (+9 more)

### Community 60 - "src-isidore-plain_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 61 - "src-isidore-toon_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 63 - "overview.md"
Cohesion: 0.50
Nodes (3): How the pieces fit together, What this is, What you can do with it

### Community 64 - "surface.py"
Cohesion: 0.13
Nodes (18): _declaration_tail(), generic_surface(), _is_declaration(), _is_public(), logical_lines(), _param_group(), Match, API surface extraction from SOURCE TEXT — the zero-LLM substrate of `isidore… (+10 more)

### Community 65 - "pcp.py"
Cohesion: 0.06
Nodes (51): Certificate, certificate_from_dict(), certificate_to_dict(), ClaimVerdict, get_verifier(), parse_stored_predicate(), parse_wiki_uri(), Protocol (+43 more)

### Community 66 - "render_whatsnew_toon"
Cohesion: 0.50
Nodes (4): _cmd_whatsnew(), The machine/agent view: one table per area, product surface first., render_whatsnew_toon(), test_test_files_are_reported_in_their_own_area()

### Community 67 - "knowledge.py"
Cohesion: 0.11
Nodes (40): _cmd_connect(), _cmd_ingest(), connector_summary(), load_config(), Path, `isidore connect` and `isidore ingest` — the CLI face of the connector layer…, Add `isidore connect` and `isidore ingest` (registrar loop in cli.main)., A connector's stored config, or {} if absent/corrupt. Never raises. (+32 more)

### Community 68 - "strip_inline_claim_rows"
Cohesion: 0.50
Nodes (4): Drop the pipe-separated citation a model appends to its own bullets. Observed…, strip_inline_claim_rows(), test_a_bare_trailing_citation_is_stripped_too(), test_a_real_markdown_table_is_left_alone()

### Community 69 - "build_delta"
Cohesion: 0.12
Nodes (19): build_delta(), _file_summary(), impact_summary(), A compact roll-up of what a whole added/removed file declares., The zero-LLM core: a typed API-surface difference between two revisions.…, The consequence of this range, in plain words, with zero LLM calls. A non-…, The page, layered by READER rather than by topic. The same range has three…, render_whatsnew_md() (+11 more)

### Community 70 - "whatsnew.py"
Cohesion: 0.14
Nodes (25): _blob(), commit_hints(), _git(), _is_comparable(), _name_status(), _prompt_for_module(), Path, RuntimeError (+17 more)

### Community 71 - "src-isidore-changeset_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 72 - "src-isidore-claims_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 73 - "src-isidore-cli_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 74 - "src-isidore-connectors.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 75 - "src-isidore-detectors_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 76 - "src-isidore-findings_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 77 - "src-isidore-graph_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 78 - "src-isidore-home_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 79 - "src-isidore-humanpack_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 80 - "src-isidore-knowledge_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 81 - "src-isidore-langspec_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 82 - "src-isidore-pcp_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 83 - "src-isidore-pipeline_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 84 - "src-isidore-pyramid_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 85 - "src-isidore-qa_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 86 - "src-isidore-surface_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 87 - "src-isidore-verify_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 88 - "src-isidore-whatsnew_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 89 - "reconcile.py"
Cohesion: 0.32
Nodes (7): A reconciler finding (lane B): the model's own outputs contradict each other.…, Violation, Lane B (part 1) — the reconciler: the model's own outputs cross-checked, 0 LLM.…, Helper to split file:line into (file, line)., Cross-check prose vs findings vs claims vs marks -> internal contradictions.…, reconcile(), _split_evidence()

### Community 90 - "is_test_path"
Cohesion: 0.40
Nodes (5): is_test_path(), Is this file part of a test suite rather than of the product? By the…, parametrize, test_product_files_are_not(), test_test_files_are_recognised_across_languages()

### Community 91 - "_env_read_pattern"
Cohesion: 0.67
Nodes (3): _env_read_pattern(), Pattern, The ways a language spells "read this from the environment", for a literal or a…

### Community 101 - "scan_repo"
Cohesion: 0.15
Nodes (13): python_import_roots(), Directories an absolute Python import is resolved from: the repo root, plus the…, Map an import to a repo file id if the module resolves inside the repo.…, Build a structure graph for a repo in ANY language, zero dependencies (see…, _resolve_import(), scan_repo(), test_scan_repo_is_multilanguage(), test_scan_repo_resolves_python_imports_the_way_python_does() (+5 more)

### Community 102 - "subsystem-src.md"
Cohesion: 0.40
Nodes (4): How the work is divided, What it depends on, and what depends on it, What this area is responsible for, Where to start reading

### Community 103 - "src-isidore-citations_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 104 - "configured_wiki_dirname"
Cohesion: 0.09
Nodes (40): _cmd_llms(), configured_wiki_dirname(), _first_sentence(), Path, The wiki, in the layout agents are converging on for being handed…, Write llms.txt at the repo root — where the convention puts it, so a fetcher…, Where this repository keeps its living docs, relative to its root. Precedence:…, Add `isidore llms` (regenerate llms.txt from whatever is compiled). 0 LLM. (+32 more)

### Community 106 - "src-isidore-recertify_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 107 - "src-isidore-render_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 111 - "read_state"
Cohesion: 0.19
Nodes (22): Current state, or a fresh default if missing OR corrupt (I13-style recovery,…, read_state(), home(), _item(), fixture, usefixtures, F6's hostile gate: what the knowledge home does when its own data is broken,…, A cap that bites silently turns a partial answer into a confident one. (+14 more)

### Community 114 - "Slack — instance recipe for the MCP connector"
Cohesion: 0.20
Nodes (9): Confirm the tool names before you trust this block, Setup, Slack — instance recipe for the MCP connector, Sources, The config, The part you should actually worry about, Verifying it works, What you get (+1 more)

### Community 115 - "llm.py"
Cohesion: 0.17
Nodes (14): Request, build_request(), _cost(), default_generator(), generate(), generate_via_cli(), GenerationError, RuntimeError (+6 more)

### Community 117 - "test_wiki_not_input.py"
Cohesion: 0.19
Nodes (11): _Cert, nested_wiki_dir(), fixture, The wiki is OUTPUT. It must never round-trip into the input. Reported from GIMO…, GIMO's actual numbers. Writing this silently is how it reached 13 MB before…, Point the toolchain at GIMO's layout. WIKI_DIRNAME is resolved once at import…, GIMO's shape: the wiki lives several directories deep, at whatever the…, repo_with_nested_wiki() (+3 more)

### Community 120 - "generate_prose"
Cohesion: 0.14
Nodes (14): DeltaEntry, _diff_surfaces(), generate_prose(), _group_by_module(), _llm_entries(), _md_section(), parse_plain_block(), One typed novelty row. `file` is always the path as of `until` (renames map old… (+6 more)

### Community 121 - "src-isidore-connect_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 123 - "_wikichain_verifier"
Cohesion: 0.16
Nodes (15): _claim_verdict(), plan_pyramid(), Plan deterministic N2 subsystem + N3 product pages. 0 LLM. Explicit…, Resolve (verdict, state) for a cited claim. Truth comes from the page's…, Resolve a wiki:// chain. Fail-closed: None/invalid/missing -> not TRUE, never…, _wikichain_verifier(), _graph(), Lane D gate — the pyramid plans from the real graph, uses imports for cohesion,… (+7 more)

### Community 128 - "read_contracts"
Cohesion: 0.13
Nodes (22): _cmd_contracts(), Add `isidore contracts` (promote / list / check)., Command implementation for `isidore contracts`., register_cli(), Contract, Path, Load promoted contracts (empty list if the file is absent). Malformed ->…, Persist contracts as JSON (machine-read gate input). (+14 more)

### Community 129 - "src-isidore-revise_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

### Community 133 - "src-isidore-handoff_py.md"
Cohesion: 0.33
Nodes (5): Architecture, Dependencies, How to change safely, Key entry points, Purpose

## Knowledge Gaps
- **222 isolated node(s):** `isidore-wiki`, `Knowledge home (local, not in this repo)`, `Why`, `Quickstart`, `What you get` (+217 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `IngestOptions` connect `IngestOptions` to `knowledge.py`, `cli.py`, `_JsonRpcClient`, `test_connect_cli.py`, `read_state`, `iter_items`, `hackernews.py`, `store.py`, `test_mcp_barrier.py`?**
  _High betweenness centrality (0.103) - this node is a cross-community bridge._
- **Why does `compile_wiki()` connect `compile_wiki` to `test_handoff.py`, `test_units.py`, `verify.py`, `impact.py`, `claims.py`, `load_graph`, `qa.py`, `citations.py`, `build_cards`, `anchor_claims`, `humanpack.py`, `isidore/__init__.py`, `test_source_disclosure_gate.py`, `handoff.py`, `read_certificate`, `render.py`, `cli.py`, `pipeline.py`, `parse_claims_block`, `test_incremental.py`, `restrict_to_tracked`, `pcp.py`, `reconcile.py`, `is_test_path`, `llm.py`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Why does `VerifyContext` connect `verify.py` to `read_contracts`, `pcp.py`, `compile_wiki`, `pipeline.py`, `whatsnew.py`, `test_whatsnew.py`, `parse_claims_block`, `test_pcp_seams.py`, `humanpack.py`, `pyramid.py`, `generate_prose`, `handoff.py`, `_wikichain_verifier`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `compile_wiki()` (e.g. with `read_excerpt()` and `test_a_page_with_no_usable_certificate_never_stampedes_a_recompile()`) actually correct?**
  _`compile_wiki()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Are the 7 inferred relationships involving `VerifyContext` (e.g. with `CompileResult` and `PageSpec`) actually correct?**
  _`VerifyContext` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Are the 9 inferred relationships involving `IngestOptions` (e.g. with `GitRepoConnector` and `HackerNewsConnector`) actually correct?**
  _`IngestOptions` has 9 INFERRED edges - model-reasoned connections that need verification._
- **What connects `isidore-wiki`, `Knowledge home (local, not in this repo)`, `Why` to the rest of the system?**
  _222 weakly-connected nodes found - possible documentation gaps or missing edges._