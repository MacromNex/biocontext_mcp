#!/usr/bin/env python3
"""
Script: kegg_pathways_analysis.py
Description: Analyze KEGG pathways and gene information

Original Use Case: examples/use_case_3_kegg_pathways_analysis.py
Dependencies Removed: Inlined KEGG functions and enum classes from patches/fix_use_case_functions.py

Usage:
    python scripts/kegg_pathways_analysis.py --gene-symbol <gene> --organism <code> --output <output_file>

Example:
    python scripts/kegg_pathways_analysis.py --gene-symbol BRCA1 --organism hsa --output results/brca1_kegg.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any
import requests
import time

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
def _get_with_retry(url, *, max_retries: int = 2, backoff: float = 1.5, **kwargs):
    """GET with retries on transient failures (connection errors, 429, 5xx).

    Drop-in replacement for requests.get(): a non-retryable response is
    returned unchanged, so the caller's own raise_for_status() logic still
    applies.
    """
    delay = 1.0
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            response = requests.get(url, **kwargs)
            status = response.status_code
            if status < 500 and status != 429:
                return response
            last_error = requests.HTTPError(
                f"{status} {response.reason} for url: {response.url}"
            )
        except requests.RequestException as exc:
            last_error = exc
        if attempt < max_retries:
            time.sleep(delay)
            delay *= backoff
    raise last_error


DEFAULT_CONFIG = {
    "base_url": "https://rest.kegg.jp",
    "default_organism": "hsa",  # Homo sapiens
    "timeout": 30
}

# ==============================================================================
# KEGG Enums (inlined from patches/fix_use_case_functions.py)
# ==============================================================================
class KeggOperation:
    """KEGG operation types. Inlined from patch functions."""
    GET = "get"
    FIND = "find"
    LIST = "list"
    LINK = "link"
    CONV = "conv"


class KeggDatabase:
    """KEGG database types. Inlined from patch functions."""
    PATHWAY = "pathway"
    BRITE = "brite"
    MODULE = "module"
    COMPOUND = "compound"
    REACTION = "reaction"
    ENZYME = "enzyme"
    GENE = "gene"
    GENOME = "genome"
    ORGANISM = "organism"


class KeggQueryOption:
    """KEGG query options. Inlined from patch functions."""
    AASEQ = "aaseq"
    NTSEQ = "ntseq"


# ==============================================================================
# Core Functions (inlined from patches/fix_use_case_functions.py)
# ==============================================================================
def get_kegg_id_by_gene_symbol(
    gene_symbol: str,
    organism_code: str = "hsa",
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Get KEGG ID by gene symbol.

    Inlined from patches/fix_use_case_functions.py to minimize dependencies.

    Args:
        gene_symbol: Gene symbol to search for
        organism_code: KEGG organism code (e.g., 'hsa' for human)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)

    Returns:
        Dict containing KEGG data or error details
    """
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = f"{config['base_url']}/find/{organism_code}"

    try:
        response = _get_with_retry(f"{base_url}/{gene_symbol}", timeout=config["timeout"])
        response.raise_for_status()
        return {"data": response.text, "gene_symbol": gene_symbol}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def query_kegg(
    operation: str,
    database: str,
    option: str = "",
    entries: str = "",
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Query KEGG database.

    Inlined from patches/fix_use_case_functions.py to minimize dependencies.

    Args:
        operation: KEGG operation (use KeggOperation class constants)
        database: KEGG database (use KeggDatabase class constants)
        option: Query option (use KeggQueryOption class constants)
        entries: Specific entries to query
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)

    Returns:
        Dict containing KEGG data or error details
    """
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["base_url"]
    url_parts = [base_url, operation, database]

    if option:
        url_parts.append(option)
    if entries:
        url_parts.append(entries)

    url = "/".join(url_parts)

    try:
        response = _get_with_retry(url, timeout=config["timeout"])
        response.raise_for_status()
        return {"data": response.text}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# ==============================================================================
# Helper Functions
# ==============================================================================
def parse_kegg_gene_data(kegg_data: str) -> Dict[str, Any]:
    """Parse KEGG gene search results."""
    if not kegg_data.strip():
        return {"genes": [], "total": 0}

    genes = []
    for line in kegg_data.strip().split('\n'):
        if '\t' in line:
            kegg_id, description = line.split('\t', 1)
            genes.append({
                "kegg_id": kegg_id.strip(),
                "description": description.strip()
            })

    return {"genes": genes, "total": len(genes)}


def get_pathway_info(kegg_id: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Get pathway information for a KEGG gene ID."""
    # Get pathway links for the gene
    pathway_result = query_kegg(
        operation=KeggOperation.LINK,
        database=KeggDatabase.PATHWAY,
        entries=kegg_id,
        config=config
    )

    if "error" in pathway_result:
        return pathway_result

    pathways = []
    if pathway_result.get("data", "").strip():
        for line in pathway_result["data"].strip().split('\n'):
            if '\t' in line:
                pathway_id, gene_ref = line.split('\t', 1)
                pathways.append({
                    "pathway_id": pathway_id.strip(),
                    "gene_reference": gene_ref.strip()
                })

    return {"pathways": pathways, "total": len(pathways)}


# ==============================================================================
# Main Function (main logic extracted from use case)
# ==============================================================================
def run_kegg_analysis(
    gene_symbol: str,
    organism: Optional[str] = None,
    include_pathways: bool = True,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for KEGG pathways analysis.

    Args:
        gene_symbol: Gene symbol to search for (e.g., BRCA1)
        organism: KEGG organism code (default: hsa for human)
        include_pathways: Whether to fetch pathway information
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: KEGG analysis results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_kegg_analysis(gene_symbol="BRCA1", organism="hsa")
        >>> print(len(result['result']['genes']))
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if organism is None:
        organism = config["default_organism"]

    # Validate inputs
    if not gene_symbol:
        raise ValueError("Gene symbol must be provided")

    # Get KEGG gene information
    gene_result = get_kegg_id_by_gene_symbol(
        gene_symbol=gene_symbol,
        organism_code=organism,
        config=config
    )

    if "error" in gene_result:
        raise RuntimeError(f"KEGG gene lookup failed: {gene_result['error']}")

    # Parse gene data
    parsed_genes = parse_kegg_gene_data(gene_result.get("data", ""))

    result = {
        "gene_symbol": gene_symbol,
        "organism": organism,
        "genes": parsed_genes["genes"],
        "total_genes": parsed_genes["total"],
        "pathways": [],
        "total_pathways": 0
    }

    # Get pathway information if requested and genes found
    if include_pathways and parsed_genes["genes"]:
        all_pathways = []
        for gene in parsed_genes["genes"][:5]:  # Limit to first 5 genes to avoid too many requests
            kegg_id = gene["kegg_id"]
            pathway_info = get_pathway_info(kegg_id, config=config)

            if "pathways" in pathway_info:
                for pathway in pathway_info["pathways"]:
                    pathway["source_gene"] = kegg_id
                    all_pathways.append(pathway)

        result["pathways"] = all_pathways
        result["total_pathways"] = len(all_pathways)

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "result": result,
            "metadata": {
                "gene_symbol": gene_symbol,
                "organism": organism,
                "include_pathways": include_pathways,
                "timestamp": __import__('datetime').datetime.now().isoformat(),
                "config": config
            }
        }

        with open(output_path, 'w') as f:
            json.dump(output_data, f, indent=2)

    return {
        "result": result,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "gene_symbol": gene_symbol,
            "organism": organism,
            "include_pathways": include_pathways,
            "total_genes": result["total_genes"],
            "total_pathways": result["total_pathways"],
            "config": config
        }
    }


# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--gene-symbol",
        required=True,
        help="Gene symbol to search for (e.g., BRCA1, TP53)"
    )
    parser.add_argument(
        "--organism",
        default="hsa",
        help="KEGG organism code (default: hsa for human)"
    )
    parser.add_argument(
        "--include-pathways",
        action="store_true",
        default=True,
        help="Include pathway information (default: True)"
    )
    parser.add_argument(
        "--no-pathways",
        action="store_true",
        help="Skip pathway information retrieval"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format)"
    )
    parser.add_argument(
        "--config", "-c",
        help="Config file (JSON)"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30)"
    )

    args = parser.parse_args()

    # Handle pathway inclusion logic
    include_pathways = args.include_pathways and not args.no_pathways

    # Load config if provided
    config = None
    if args.config:
        try:
            with open(args.config) as f:
                config = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"❌ Error: cannot read --config {args.config}: {e}", file=sys.stderr)
            sys.exit(1)

    # Override config with CLI arguments
    cli_config = {
        "timeout": args.timeout
    }

    try:
        # Run
        result = run_kegg_analysis(
            gene_symbol=args.gene_symbol,
            organism=args.organism,
            include_pathways=include_pathways,
            output_file=args.output,
            config=config,
            **cli_config
        )

        print(f"✅ Success: KEGG analysis completed")
        if result.get('output_file'):
            print(f"📄 Output saved: {result['output_file']}")

        # Print key result info
        analysis_result = result['result']
        print(f"🧬 Gene: {analysis_result['gene_symbol']} (organism: {analysis_result['organism']})")
        print(f"🔬 Found {analysis_result['total_genes']} gene matches")

        if include_pathways:
            print(f"🛤️  Found {analysis_result['total_pathways']} pathway associations")

        # Show first few genes
        genes = analysis_result.get('genes', [])
        for i, gene in enumerate(genes[:3]):
            kegg_id = gene.get('kegg_id', 'N/A')
            description = gene.get('description', 'N/A')
            print(f"  {i+1}. {kegg_id}: {description[:60]}...")

        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()