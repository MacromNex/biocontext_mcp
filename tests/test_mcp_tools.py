#!/usr/bin/env python3
"""
Test suite for MCP tools in biocontext-mcp server.
"""

import sys
from pathlib import Path
import json
import tempfile

# Add paths for imports
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir / "src"))
sys.path.insert(0, str(root_dir / "scripts"))

from server import mcp

class TestSyncTools:
    """Test synchronous MCP tools."""

    def test_uniprot_protein_lookup_by_gene(self):
        """Test UniProt lookup with gene symbol."""
        result = mcp.call_tool("uniprot_protein_lookup", {
            "gene_symbol": "TP53",
            "species": "9606"
        })

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "result" in result
        assert "data" in result

    def test_uniprot_protein_lookup_by_id(self):
        """Test UniProt lookup with protein ID."""
        result = mcp.call_tool("uniprot_protein_lookup", {
            "protein_id": "P04637"
        })

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "result" in result

    def test_alphafold_structure_lookup(self):
        """Test AlphaFold structure lookup."""
        result = mcp.call_tool("alphafold_structure_lookup", {
            "protein_symbol": "TP53",
            "species": "9606"
        })

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "result" in result

    def test_clinical_trials_search(self):
        """Test clinical trials search."""
        result = mcp.call_tool("clinical_trials_search", {
            "condition": "lung cancer",
            "status": "Recruiting",
            "page_size": 2
        })

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "result" in result

    def test_kegg_pathways_analysis(self):
        """Test KEGG pathways analysis."""
        result = mcp.call_tool("kegg_pathways_analysis", {
            "gene_symbol": "EGFR",
            "organism": "hsa",
            "include_pathways": False
        })

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "result" in result

    def test_gene_ontology_search(self):
        """Test Gene Ontology search."""
        result = mcp.call_tool("gene_ontology_search", {
            "gene_name": "BRCA1",
            "search_type": "gene",
            "size": 5
        })

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "result" in result

    def test_ensembl_gene_lookup(self):
        """Test Ensembl gene lookup."""
        result = mcp.call_tool("ensembl_gene_lookup", {
            "gene_symbol": "BRCA1",
            "species": "9606"
        })

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "result" in result

class TestJobManagement:
    """Test job management tools."""

    def test_submit_comprehensive_analysis(self):
        """Test submitting a comprehensive analysis job."""
        result = mcp.call_tool("submit_comprehensive_analysis", {
            "gene_symbol": "TP53",
            "species": "9606",
            "include_structure": False,
            "include_trials": False,
            "include_kegg": False,
            "job_name": "test_tp53"
        })

        assert result["status"] == "submitted", f"Expected submitted, got: {result}"
        assert "job_id" in result

        # Test job status check
        job_id = result["job_id"]
        status = mcp.call_tool("get_job_status", {"job_id": job_id})
        assert status["job_id"] == job_id
        assert status["status"] in ["pending", "running", "completed", "failed"]

    def test_list_jobs(self):
        """Test listing jobs."""
        result = mcp.call_tool("list_jobs", {})

        assert result["status"] == "success", f"Expected success, got: {result}"
        assert "jobs" in result
        assert "total" in result

    def test_job_management_workflow(self):
        """Test complete job management workflow."""
        # Submit a job
        submit_result = mcp.call_tool("submit_comprehensive_analysis", {
            "gene_symbol": "EGFR",
            "job_name": "test_workflow"
        })
        assert submit_result["status"] == "submitted"
        job_id = submit_result["job_id"]

        # Check status
        status_result = mcp.call_tool("get_job_status", {"job_id": job_id})
        assert status_result["job_id"] == job_id
        assert "status" in status_result

        # Get logs (should work even if job hasn't started)
        log_result = mcp.call_tool("get_job_log", {"job_id": job_id, "tail": 10})
        assert log_result["status"] in ["success", "error"]  # May not exist yet

class TestErrorHandling:
    """Test error handling in tools."""

    def test_uniprot_missing_params(self):
        """Test UniProt with missing parameters."""
        result = mcp.call_tool("uniprot_protein_lookup", {})

        # Should either work (return error in result) or fail gracefully
        assert "status" in result

    def test_invalid_job_id(self):
        """Test job status with invalid job ID."""
        result = mcp.call_tool("get_job_status", {"job_id": "invalid_id"})

        assert result["status"] == "error"
        assert "not found" in result["error"]

    def test_kegg_invalid_gene(self):
        """Test KEGG with invalid gene symbol."""
        result = mcp.call_tool("kegg_pathways_analysis", {
            "gene_symbol": "INVALID_GENE_SYMBOL_12345"
        })

        # Should return error or handle gracefully
        assert "status" in result

if __name__ == "__main__":
    # Simple test runner for development
    import traceback

    test_sync = TestSyncTools()
    test_jobs = TestJobManagement()
    test_errors = TestErrorHandling()

    tests = [
        # Sync tools (fast tests)
        (test_sync.test_uniprot_protein_lookup_by_gene, "UniProt by gene"),
        (test_sync.test_ensembl_gene_lookup, "Ensembl lookup"),

        # Job management
        (test_jobs.test_list_jobs, "List jobs"),
        (test_jobs.test_submit_comprehensive_analysis, "Submit job"),

        # Error handling
        (test_errors.test_invalid_job_id, "Invalid job ID"),
    ]

    print("Running MCP tools tests...")
    passed = 0
    failed = 0

    for test_func, test_name in tests:
        try:
            print(f"Running: {test_name}...")
            test_func()
            print(f"✅ {test_name} PASSED")
            passed += 1
        except Exception as e:
            print(f"❌ {test_name} FAILED: {e}")
            traceback.print_exc()
            failed += 1

    print(f"\nTest Summary: {passed} passed, {failed} failed")

    if failed == 0:
        print("🎉 All tests passed!")
    else:
        print(f"⚠️  {failed} tests failed")
        sys.exit(1)