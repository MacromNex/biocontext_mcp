#!/usr/bin/env python3
"""Offline contract checks for biocontext-mcp.

Everything here runs WITHOUT network access and WITHOUT the Claude Code CLI,
so it is safe to run in CI. It locks the failure contract that was
previously unguarded and had been violated in practice:

* failure paths -- a CLI that fails must exit non-zero (BUG-P), and a job
  whose script fails must be reported as ``failed`` (not ``completed``);

Run:  ./env/bin/python tests/run_offline_checks.py
Exit: 0 only if every check passes.
"""

import ast
import asyncio
import json
import subprocess
import sys
import time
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
    check_batch_failures()
    check_job_manager_failure()
    check_server_surface()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print("\n" + "=" * 60)
    print(f"TOTAL {passed}/{total} passed")
    print("=" * 60)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
