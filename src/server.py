"""MCP Server for biocontext-mcp

Provides both synchronous and asynchronous (submit) APIs for biological data analysis tools.
Includes tools for UniProt, AlphaFold, Clinical Trials, KEGG, Gene Ontology, Ensembl, and comprehensive analysis.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List, Union
import sys

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager
from loguru import logger

# Create MCP server
mcp = FastMCP("biocontext-mcp")

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (for fast operations)
# ==============================================================================

@mcp.tool()
def uniprot_protein_lookup(
    gene_symbol: Optional[str] = None,
    protein_id: Optional[str] = None,
    protein_name: Optional[str] = None,
    species: Optional[str] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Look up protein information from UniProt database.

    Retrieve detailed protein information using gene symbols, protein IDs, or protein names.
    Supports multiple species and provides comprehensive protein data including sequences,
    functions, and annotations.

    Args:
        gene_symbol: Gene symbol (e.g., "TP53", "BRCA1")
        protein_id: UniProt protein ID (e.g., "P04637")
        protein_name: Protein name to search for
        species: Species taxonomy ID (default: "9606" for human)
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with protein information from UniProt or error message
    """
    from uniprot_protein_lookup import run_uniprot_lookup

    try:
        result = run_uniprot_lookup(
            gene_symbol=gene_symbol,
            protein_id=protein_id,
            protein_name=protein_name,
            species=species,
            output_file=output_file
        )
        return {"status": "success", **result}
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except Exception as e:
        logger.error(f"UniProt lookup failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def alphafold_structure_lookup(
    protein_symbol: Optional[str] = None,
    uniprot_id: Optional[str] = None,
    species: Optional[str] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Look up AlphaFold protein structure predictions.

    Retrieve AlphaFold structure predictions and confidence scores for proteins.
    Provides links to 3D structure files and detailed structure information.

    Args:
        protein_symbol: Gene/protein symbol (e.g., "TP53", "BRCA1")
        uniprot_id: UniProt protein ID (e.g., "P04637")
        species: Species taxonomy ID (default: "9606" for human)
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with AlphaFold structure information or error message
    """
    from alphafold_structure_lookup import run_alphafold_lookup

    try:
        result = run_alphafold_lookup(
            protein_symbol=protein_symbol,
            uniprot_id=uniprot_id,
            species=species,
            output_file=output_file
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"AlphaFold lookup failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def clinical_trials_search(
    condition: Optional[str] = None,
    intervention: Optional[str] = None,
    location: Optional[str] = None,
    status: Optional[str] = None,
    search_type: str = "condition",
    page_size: Optional[int] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Search clinical trials from ClinicalTrials.gov database.

    Search for clinical trials by medical condition, intervention/treatment,
    location, or study status. Provides detailed trial information including
    eligibility criteria, study design, and contact information.

    Args:
        condition: Medical condition (e.g., "breast cancer", "diabetes")
        intervention: Treatment/intervention (e.g., "immunotherapy", "metformin")
        location: Geographic location for trials
        status: Study status (e.g., "Recruiting", "Completed")
        search_type: Type of search ("condition", "intervention", "location")
        page_size: Maximum number of results to return
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with clinical trials search results or error message
    """
    from clinical_trials_search import run_clinical_trials_search

    try:
        result = run_clinical_trials_search(
            condition=condition,
            intervention=intervention,
            location=location,
            status=status,
            search_type=search_type,
            page_size=page_size,
            output_file=output_file
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Clinical trials search failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def kegg_pathways_analysis(
    gene_symbol: str,
    organism: Optional[str] = None,
    include_pathways: bool = True,
    output_file: Optional[str] = None
) -> dict:
    """
    Analyze KEGG pathways and gene information.

    Retrieve gene information from KEGG database and optionally include
    pathway analysis. Provides gene details, enzyme information, and
    associated biological pathways.

    Args:
        gene_symbol: Gene symbol to analyze (e.g., "BRCA1", "EGFR")
        organism: KEGG organism code (default: "hsa" for human)
        include_pathways: Whether to include pathway information
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with KEGG gene and pathway information or error message
    """
    from kegg_pathways_analysis import run_kegg_analysis

    try:
        result = run_kegg_analysis(
            gene_symbol=gene_symbol,
            organism=organism,
            include_pathways=include_pathways,
            output_file=output_file
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"KEGG analysis failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def gene_ontology_search(
    gene_name: Optional[str] = None,
    ontology: str = "go",
    query: Optional[str] = None,
    search_type: str = "gene",
    size: Optional[int] = None,
    exact_match: bool = False,
    output_file: Optional[str] = None
) -> dict:
    """
    Search Gene Ontology and other biological ontologies.

    Search for gene annotations, ontology terms, diseases, or cell types
    across multiple biological ontologies including GO, EFO, CL, CHEBI, etc.

    Args:
        gene_name: Gene name for annotation search
        ontology: Ontology to search ("go", "efo", "cl", "chebi", "mondo", etc.)
        query: Search query for term search
        search_type: Type of search ("gene", "term", "disease", "cell")
        size: Maximum number of results to return
        exact_match: Whether to use exact matching
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with ontology search results or error message
    """
    from gene_ontology_search import run_gene_ontology_search

    try:
        result = run_gene_ontology_search(
            gene_name=gene_name,
            ontology=ontology,
            query=query,
            search_type=search_type,
            size=size,
            exact_match=exact_match,
            output_file=output_file
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Gene Ontology search failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def ensembl_gene_lookup(
    gene_symbol: str,
    species: Optional[str] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Look up Ensembl gene identifiers and genomic information.

    Convert gene symbols to Ensembl gene IDs and retrieve detailed genomic
    information including chromosomal location, coordinates, and gene structure.

    Args:
        gene_symbol: Gene symbol to look up (e.g., "BRCA1", "TP53")
        species: Species ID or name (default: "9606" for human)
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with Ensembl gene information or error message
    """
    from ensembl_gene_lookup import run_ensembl_lookup

    try:
        result = run_ensembl_lookup(
            gene_symbol=gene_symbol,
            species=species,
            output_file=output_file
        )
        return {"status": "success", **result}
    except Exception as e:
        logger.error(f"Ensembl lookup failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (for long-running operations)
# ==============================================================================

@mcp.tool()
def submit_comprehensive_analysis(
    gene_symbol: str,
    species: Optional[str] = None,
    include_structure: bool = False,
    include_trials: bool = False,
    include_kegg: bool = False,
    max_trials: int = 5,
    delay: float = 1.0,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit comprehensive multi-database gene analysis for background processing.

    Runs a complete analysis workflow combining Ensembl, UniProt, Gene Ontology,
    and optionally AlphaFold structure, KEGG pathways, and clinical trials.
    This operation takes several minutes due to multiple API calls with rate limiting.

    Args:
        gene_symbol: Gene symbol to analyze (e.g., "BRCA1", "TP53")
        species: Species taxonomy ID (default: "9606" for human)
        include_structure: Include AlphaFold structure analysis
        include_trials: Include clinical trials search
        include_kegg: Include KEGG pathway analysis
        max_trials: Maximum clinical trials to retrieve
        delay: Delay between API calls (seconds)
        output_dir: Directory to save outputs
        job_name: Optional name for easier tracking

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs
    """
    script_path = str(SCRIPTS_DIR / "comprehensive_gene_analysis.py")

    args = {
        "gene_symbol": gene_symbol,
        "species": species,
        "max_trials": max_trials,
        "delay": delay
    }

    if include_structure:
        args["include_structure"] = True
    if include_trials:
        args["include_trials"] = True
    if include_kegg:
        args["include_kegg"] = True
    if output_dir:
        args["output_dir"] = output_dir

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"comprehensive_{gene_symbol}"
    )

@mcp.tool()
def submit_batch_uniprot_lookup(
    gene_symbols: Optional[List[str]] = None,
    protein_ids: Optional[List[str]] = None,
    species: Optional[str] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch UniProt protein lookup for multiple genes/proteins.

    Process multiple gene symbols or protein IDs in a single background job.
    Useful for analyzing gene lists or protein sets with automatic rate limiting.

    Args:
        gene_symbols: List of gene symbols to look up
        protein_ids: List of protein IDs to look up
        species: Species taxonomy ID (default: "9606" for human)
        output_dir: Directory to save individual results
        job_name: Optional name for tracking the batch job

    Returns:
        Dictionary with job_id for tracking the batch job
    """
    if not gene_symbols and not protein_ids:
        return {
            "status": "error",
            "error": "Either gene_symbols or protein_ids must be provided"
        }

    if not gene_symbols:
        # TODO(known gap): batch protein_ids input is not wired up yet.
        return {
            "status": "error",
            "error": "Batch lookup by protein_ids is not supported yet; "
                     "pass gene_symbols instead."
        }

    script_path = str(SCRIPTS_DIR / "uniprot_protein_lookup.py")

    # The job manager materialises list values into a file inside the job
    # directory and passes its path, so --gene-file receives a real file.
    args = {
        "gene_file": list(gene_symbols),
        "species": species,
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_uniprot_{len(gene_symbols)}_items"
    )

@mcp.tool()
def submit_batch_clinical_trials_search(
    conditions: List[str],
    status: Optional[str] = None,
    max_per_condition: int = 10,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch clinical trials search for multiple conditions.

    Search clinical trials for multiple medical conditions in a single job.
    Useful for systematic literature reviews or comparative studies.

    Args:
        conditions: List of medical conditions to search
        status: Study status filter (e.g., "Recruiting")
        max_per_condition: Maximum trials per condition
        output_dir: Directory to save results
        job_name: Optional name for tracking

    Returns:
        Dictionary with job_id for tracking the batch search
    """
    script_path = str(SCRIPTS_DIR / "clinical_trials_search.py")

    # The job manager materialises list values into a file inside the job
    # directory and passes its path, so --condition-file receives a real file.
    args = {
        "condition_file": list(conditions),
        "status": status,
        "page_size": max_per_condition,
    }

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or f"batch_trials_{len(conditions)}_conditions"
    )

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    # Run in stdio mode for MCP protocol
    mcp.run()