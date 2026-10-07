#!/usr/bin/env python3
"""Offline contract checks for biocontext-mcp.

Everything here runs WITHOUT network access and WITHOUT the Claude Code CLI,
so it is safe to run in CI. It locks two contracts that were previously
unguarded and had both been violated in practice:

* failure paths -- a CLI that fails must exit non-zero (BUG-P), and a job
  whose script fails must be reported as ``failed`` (not ``completed``);
* retry policy -- every script's inline ``_get_with_retry()`` and the shared
  reference in ``scripts/lib/api_utils.py`` must agree (OBS-2);
* dependency declaration -- requirements.txt must cover every third-party
  import in src/ and scripts/;
* Ensembl cache -- hit / miss / stale-fallback behaviour (REC-4).

Run:  ./env/bin/python tests/run_offline_checks.py
Exit: 0 only if every check passes.
"""

import ast
import asyncio
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_ENV_PYTHON = ROOT / "env" / "bin" / "python"
PYTHON = _ENV_PYTHON if _ENV_PYTHON.exists() else Path(sys.executable)

# script -> minimal required CLI arguments (so argparse passes and the run
# reaches the runtime path we actually want to exercise)
SCRIPTS = {
    "uniprot_protein_lookup.py": ["--gene-symbol", "TP53"],
    "alphafold_structure_lookup.py": ["--protein-symbol", "BRCA1"],
    "clinical_trials_search.py": ["--condition", "breast cancer"],
    "kegg_pathways_analysis.py": ["--gene-symbol", "TP53"],
    "gene_ontology_search.py": ["--gene-name", "TP53"],
    "ensembl_gene_lookup.py": ["--gene-symbol", "TP53"],
    "comprehensive_gene_analysis.py": ["--gene-symbol", "EGFR"],
}
BATCH_SCRIPTS = {
    "uniprot_protein_lookup.py": "--gene-file",
    "clinical_trials_search.py": "--condition-file",
}
MISSING = "/nonexistent/definitely-missing-input"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  -- {detail}" if detail else ""))
    return ok


def run_cli(args, timeout=60):
    proc = subprocess.run(
        [str(PYTHON), *[str(a) for a in args]],
        cwd=str(ROOT), capture_output=True, text=True, timeout=timeout,
    )
    return proc.returncode, proc.stdout + proc.stderr


def check_cli_failures():
    print("\n[1] CLI failure contract: a failed run must exit non-zero")
    for script, required in SCRIPTS.items():
        rc, out = run_cli([ROOT / "scripts" / script, *required,
                           "--config", f"{MISSING}.json"])
        check(f"{script}: missing --config -> exit!=0 with a message",
              rc != 0 and "❌ Error" in out, f"exit={rc}")



# which config keys must be redirected to the stub server so that each script
# fails in its *runtime* path (not in argparse and not while loading a config)
RUNTIME_CONFIG_KEYS = {
    "uniprot_protein_lookup.py": ["base_url"],
    "alphafold_structure_lookup.py": ["uniprot_base_url", "alphafold_base_url"],
    "clinical_trials_search.py": ["base_url"],
    "kegg_pathways_analysis.py": ["base_url"],
    "gene_ontology_search.py": ["quickgo_base_url", "quickgo_terms_base_url", "ols_base_url"],
    "ensembl_gene_lookup.py": ["base_url"],
    "comprehensive_gene_analysis.py": [
        "ensembl_base_url", "uniprot_base_url", "alphafold_base_url",
        "trials_base_url", "kegg_base_url", "quickgo_base_url", "ols_base_url",
    ],
}


class _AlwaysNotFound(BaseHTTPRequestHandler):
    """Every request 404s: a fast, offline stand-in for a broken upstream.

    404 is deliberately not retried by the scripts, so this stays fast.
    """

    def do_GET(self):  # noqa: N802 (http.server API)
        self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"error": "stub upstream is down"}')

    def log_message(self, *args):  # silence the default stderr logging
        pass


def check_runtime_failure_contract():
    """A script whose upstream is unreachable must exit non-zero.

    This is the path BUG-P (exit code) and BUG-Q (comprehensive headline)
    fixed. The deliberate CI negative test showed the earlier suite only
    covered the --config path and let a runtime-path regression through.
    """
    print("\n[1b] Runtime failure contract: unreachable upstream -> exit!=0")
    server = ThreadingHTTPServer(("127.0.0.1", 0), _AlwaysNotFound)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        for script, keys in RUNTIME_CONFIG_KEYS.items():
            cfg = {key: f"{base}/{key}" for key in keys}
            # keep the failure fast and independent of any local cache
            cfg.update({"use_cache": False, "cache_path": "/nonexistent/cache.json",
                        "delay": 0, "max_retries": 0})
            with tempfile.TemporaryDirectory() as tmp:
                cfg_path = Path(tmp) / "config.json"
                cfg_path.write_text(json.dumps(cfg))
                rc, out = run_cli([ROOT / "scripts" / script, *SCRIPTS[script],
                                   "--config", str(cfg_path)], timeout=180)
            check(f"{script}: unreachable upstream -> exit!=0",
                  rc != 0 and "❌ Error" in out, f"exit={rc}")
    finally:
        server.shutdown()
        server.server_close()


def check_batch_failures():
    print("\n[2] Batch input contract: unreadable input file must exit 1")
    for script, flag in BATCH_SCRIPTS.items():
        rc, out = run_cli([ROOT / "scripts" / script, flag, MISSING])
        check(f"{script}: {flag} missing file -> exit 1",
              rc == 1 and "cannot read" in out, f"exit={rc}")


def check_job_manager_failure():
    print("\n[3] Job contract: a script that fails must be reported as failed")
    sys.path.insert(0, str(ROOT / "src"))
    from jobs.manager import job_manager  # noqa: E402

    submitted = job_manager.submit_job(
        script_path=str(ROOT / "scripts" / "uniprot_protein_lookup.py"),
        args={"gene_symbol": "TP53", "config": f"{MISSING}.json"},
        job_name="offline-failure-contract",
    )
    job_id = submitted["job_id"]
    status = None
    for _ in range(60):
        status = job_manager.get_job_status(job_id)
        if status.get("status") in ("completed", "failed"):
            break
        time.sleep(0.5)
    check("failing job reports status='failed'",
          status.get("status") == "failed", f"status={status.get('status')}")

    ok = job_manager.submit_job(
        script_path=str(ROOT / "scripts" / "uniprot_protein_lookup.py"),
        args={"gene_symbol": "TP53", "config": f"{MISSING}.json"},
        job_name="continue-after-failure",
    )
    check("job manager still accepts new jobs after a failure",
          ok.get("status") == "submitted", f"status={ok.get('status')}")


def _defaults(func_node):
    """Return {kw: literal_value} for a FunctionDef's parameter defaults."""
    out = {}
    pos = func_node.args.posonlyargs + func_node.args.args
    for arg, default in zip(pos[-len(func_node.args.defaults):], func_node.args.defaults) \
            if func_node.args.defaults else []:
        if isinstance(default, ast.Constant):
            out[arg.arg] = default.value
    for arg, default in zip(func_node.args.kwonlyargs, func_node.args.kw_defaults):
        if isinstance(default, ast.Constant):
            out[arg.arg] = default.value
    return out


def check_retry_policy_consistency():
    print("\n[4] Retry policy consistency across scripts and the shared library")
    expected = {"max_retries": 2, "backoff": 1.5}
    for path in sorted((ROOT / "scripts").glob("*.py")):
        src = path.read_text()
        tree = ast.parse(src)
        fn = next((n for n in ast.walk(tree)
                   if isinstance(n, ast.FunctionDef) and n.name == "_get_with_retry"), None)
        if fn is None:
            check(f"{path.name}: defines _get_with_retry()", False, "not found")
            continue
        defaults = _defaults(fn)
        ok_defaults = all(defaults.get(k) == v for k, v in expected.items())
        ok_rule = "status != 429" in src and "status < 500" in src
        check(f"{path.name}: retry defaults + 429/5xx rule",
              ok_defaults and ok_rule,
              f"defaults={ {k: defaults.get(k) for k in expected} } rule={ok_rule}")

    lib = ast.parse((ROOT / "scripts" / "lib" / "api_utils.py").read_text())
    shared = next((n for n in ast.walk(lib)
                   if isinstance(n, ast.FunctionDef) and n.name == "safe_api_call_with_retry"), None)
    shared_defaults = _defaults(shared) if shared else {}
    check("scripts/lib/api_utils.py: shared reference matches the same defaults",
          all(shared_defaults.get(k) == v for k, v in expected.items()),
          f"defaults={ {k: shared_defaults.get(k) for k in expected} }")

    comp = (ROOT / "scripts" / "comprehensive_gene_analysis.py").read_text()
    check("comprehensive_gene_analysis.py: retries honour DEFAULT_CONFIG['max_retries']",
          "_get_with_retry_cfg" in comp and 'DEFAULT_CONFIG.get("max_retries"' in comp)


def _declared_requirements():
    """Requirement names declared in requirements.txt (comments stripped)."""
    names = set()
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            names.add(re.split(r"[=<>!~\[]", line, 1)[0].strip().lower())
    return names


def check_ensembl_cache_contract():
    """The Ensembl cache must hit, store, and degrade to stale - offline."""
    print("\n[7] Ensembl cache contract (hit / miss / stale fallback)")
    sys.path.insert(0, str(ROOT / "scripts"))
    from ensembl_gene_lookup import cached_ensembl_lookup  # noqa: E402

    payload = {"id": "ENSG00000141510", "display_name": "TP53"}
    with tempfile.TemporaryDirectory() as tmp:
        cache_path = Path(tmp) / "cache.json"
        cfg = {"cache_path": str(cache_path), "cache_ttl_seconds": 3600}

        calls = {"n": 0}

        def fetch():
            calls["n"] += 1
            return dict(payload)

        first = cached_ensembl_lookup("human:TP53", fetch, cfg)
        check("first lookup is a miss and is stored",
              first.get("_cache") == "miss" and calls["n"] == 1 and cache_path.exists(),
              f"cache={first.get('_cache')} calls={calls['n']}")

        second = cached_ensembl_lookup("human:TP53", fetch, cfg)
        check("second lookup is served from cache without calling fetch",
              second.get("_cache") == "hit" and calls["n"] == 1,
              f"cache={second.get('_cache')} calls={calls['n']}")

        # age the entry past the TTL so the next call must go live and fail
        stale = json.loads(cache_path.read_text())
        stale["human:TP53"]["stored_at"] = time.time() - 999999
        cache_path.write_text(json.dumps(stale))

        def boom():
            raise RuntimeError("upstream 500")

        degraded = cached_ensembl_lookup("human:TP53", boom, cfg)
        check("dead upstream falls back to the stale entry and says so",
              degraded.get("_cache") == "stale" and degraded.get("_warning")
              and degraded.get("id") == payload["id"],
              f"cache={degraded.get('_cache')}")

        empty = Path(tmp) / "empty.json"
        failed = cached_ensembl_lookup("human:NEW", boom,
                                       {"cache_path": str(empty), "cache_ttl_seconds": 3600})
        check("dead upstream with no cache still reports an error",
              "error" in failed, f"keys={list(failed)}")


def check_dependency_declaration():
    """Every third-party import in the runtime code must be declared.

    Guards the class of drift behind BUG-H/I: the code starts importing
    something that requirements.txt does not pin, so a fresh environment
    behaves differently from the verified one.
    """
    print("\n[6] Dependency declaration covers every third-party import")
    stdlib = set(sys.stdlib_module_names)
    local = {p.stem for p in list((ROOT / "src").rglob("*.py")) +
                            list((ROOT / "scripts").rglob("*.py"))}
    local |= {d.name for d in (ROOT / "scripts").iterdir() if d.is_dir()}
    local |= {"src", "jobs", "lib"}

    imported = set()
    for root in (ROOT / "src", ROOT / "scripts"):
        for path in root.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Import):
                    imported |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                    imported.add(node.module.split(".")[0])

    third_party = {m for m in imported if m not in stdlib and m not in local}
    declared = _declared_requirements()
    missing = sorted(third_party - declared)
    check("every third-party import is declared in requirements.txt",
          not missing,
          f"third_party={sorted(third_party)} declared={sorted(declared)}"
          + (f" MISSING={missing}" if missing else ""))


def check_server_surface():
    print("\n[5] Server surface: importable and still exposes 14 tools")
    code = ("import asyncio, json;"
            "from src.server import mcp;"
            "print(json.dumps(sorted(t.name for t in asyncio.run(mcp.list_tools()))))")
    proc = subprocess.run([str(PYTHON), "-c", code], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=90)
    names = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("["):
            names = json.loads(line)
    check("server imports and registers exactly 14 tools",
          proc.returncode == 0 and len(names) == 14,
          f"exit={proc.returncode} tools={len(names)}")


def main():
    print(f"Offline contract checks for {ROOT}")
    print(f"Interpreter: {PYTHON}")
    check_cli_failures()
    check_runtime_failure_contract()
    check_batch_failures()
    check_job_manager_failure()
    check_retry_policy_consistency()
    check_server_surface()
    check_dependency_declaration()
    check_ensembl_cache_contract()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print("\n" + "=" * 60)
    print(f"TOTAL {passed}/{total} passed")
    print("=" * 60)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
