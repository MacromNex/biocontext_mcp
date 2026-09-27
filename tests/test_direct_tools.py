#!/usr/bin/env python3
"""
Direct test of MCP tool functions (bypassing MCP server for development testing).
"""

import sys
from pathlib import Path

# Add paths for imports
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir / "src"))
sys.path.insert(0, str(root_dir / "scripts"))

def test_uniprot_lookup():
    """Test UniProt lookup function directly."""
    from server import uniprot_protein_lookup

    result = uniprot_protein_lookup(gene_symbol="TP53", species="9606")
    print(f"UniProt result: {result.get('status', 'no status')}")
    return result.get("status") == "success"

def test_ensembl_lookup():
    """Test Ensembl lookup function directly."""
    from server import ensembl_gene_lookup

    result = ensembl_gene_lookup(gene_symbol="BRCA1", species="9606")
    print(f"Ensembl result: {result.get('status', 'no status')}")
    return result.get("status") == "success"

def test_job_management():
    """Test job management functions."""
    from server import list_jobs, submit_comprehensive_analysis, get_job_status

    # Test list jobs
    jobs_result = list_jobs()
    print(f"List jobs result: {jobs_result.get('status', 'no status')}")

    # Test submit job
    submit_result = submit_comprehensive_analysis(
        gene_symbol="TP53",
        job_name="test_job",
        include_structure=False,
        include_trials=False,
        include_kegg=False
    )
    print(f"Submit result: {submit_result.get('status', 'no status')}")

    if "job_id" in submit_result:
        job_id = submit_result["job_id"]
        status_result = get_job_status(job_id)
        print(f"Job status: {status_result.get('status', 'no status')}")

    return True

def test_import_all_scripts():
    """Test that all scripts can be imported."""
    scripts = [
        "uniprot_protein_lookup",
        "alphafold_structure_lookup",
        "clinical_trials_search",
        "kegg_pathways_analysis",
        "gene_ontology_search",
        "ensembl_gene_lookup",
        "comprehensive_gene_analysis"
    ]

    for script in scripts:
        try:
            module = __import__(script)
            run_func = getattr(module, f"run_{script.replace('_lookup', '_lookup').replace('_search', '_search').replace('_analysis', '_analysis')}")
            print(f"✅ Successfully imported {script} with function {run_func.__name__}")
        except ImportError as e:
            print(f"❌ Failed to import {script}: {e}")
            return False
        except AttributeError as e:
            print(f"❌ Failed to find run function in {script}: {e}")
            return False

    return True

if __name__ == "__main__":
    print("Running direct tool tests...")

    tests = [
        (test_import_all_scripts, "Import all scripts"),
        (test_uniprot_lookup, "UniProt lookup"),
        (test_ensembl_lookup, "Ensembl lookup"),
        (test_job_management, "Job management"),
    ]

    passed = 0
    failed = 0

    for test_func, test_name in tests:
        try:
            print(f"\nRunning: {test_name}...")
            if test_func():
                print(f"✅ {test_name} PASSED")
                passed += 1
            else:
                print(f"❌ {test_name} FAILED")
                failed += 1
        except Exception as e:
            print(f"❌ {test_name} FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print(f"\nTest Summary: {passed} passed, {failed} failed")

    if failed == 0:
        print("🎉 All direct tests passed!")
    else:
        print(f"⚠️  {failed} tests failed")