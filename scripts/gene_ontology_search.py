#!/usr/bin/env python3
"""
Script: gene_ontology_search.py
Description: Search Gene Ontology and other biological ontologies

Original Use Case: examples/use_case_5_gene_ontology_search.py
Dependencies Removed: Inlined GO and ontology functions from patches/fix_use_case_functions.py

Usage:
    python scripts/gene_ontology_search.py --gene-name <gene> --output <output_file>

Example:
    python scripts/gene_ontology_search.py --gene-name TP53 --size 10 --output results/tp53_go_terms.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any, List
import requests
import time
import urllib.parse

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
    "quickgo_base_url": "https://www.ebi.ac.uk/QuickGO/services/annotation/search",
    "quickgo_terms_base_url": "https://www.ebi.ac.uk/QuickGO/services/ontology/go/terms",
    "ols_base_url": "https://www.ebi.ac.uk/ols/api",
    "default_taxon_id": "9606",  # Human
    "default_size": 10,
    "timeout": 30
}

# ==============================================================================
# Core Functions (inlined from patches/fix_use_case_functions.py)
# ==============================================================================
def get_go_terms_by_gene(
    gene_name: str,
    size: int = 10,
    exact_match: bool = False,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Get Gene Ontology terms for a gene.

    Inlined from patches/fix_use_case_functions.py to minimize dependencies.
    Includes fallback logic from QuickGO to OLS.

    Args:
        gene_name: Gene name to search for
        size: Maximum number of results to return
        exact_match: Whether to require exact match
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)

    Returns:
        Dict containing GO terms or error details
    """
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["quickgo_base_url"]

    params = {
        "symbol": gene_name,  # Use symbol instead of geneProductId
        "limit": size,
        "taxonId": config["default_taxon_id"]  # Human taxonomy ID
    }

    try:
        response = _get_with_retry(base_url, params=params, timeout=config["timeout"])
        response.raise_for_status()
        result = response.json()

        # If the direct symbol search fails, try with gene product ID format
        if not result.get("results") and not exact_match:
            # Try with gene product ID format (e.g., UniProtKB:P04637)
            params = {
                "geneProductId": f"UniProtKB:{gene_name}",
                "limit": size
            }
            response = _get_with_retry(base_url, params=params, timeout=config["timeout"])
            response.raise_for_status()
            result = response.json()

        return result
    except Exception as e:
        # If QuickGO fails, fall back to OLS gene ontology search
        return search_ontology_terms("go", gene_name, size, config=config)


def search_ontology_terms(
    ontology: str,
    query: str,
    size: int = 10,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Search ontology terms.

    Inlined from patches/fix_use_case_functions.py to minimize dependencies.

    Args:
        ontology: Ontology to search (e.g., 'go', 'efo', 'cl')
        query: Search query
        size: Maximum number of results to return
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)

    Returns:
        Dict containing ontology search results or error details
    """
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = f"{config['ols_base_url']}/search"

    params = {
        "q": query,
        "ontology": ontology,
        "rows": size
    }

    try:
        response = _get_with_retry(base_url, params=params, timeout=config["timeout"])
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_available_ontologies(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Get available ontologies from OLS. Inlined from patch functions."""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = f"{config['ols_base_url']}/ontologies"

    try:
        response = _get_with_retry(base_url, timeout=config["timeout"])
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_term_details(
    ontology: str,
    term_id: str,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get details for a specific ontology term. Inlined from patch functions."""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = f"{config['ols_base_url']}/ontologies/{ontology}/terms"

    # Encode term_id for URL
    encoded_term_id = urllib.parse.quote(term_id, safe='')

    try:
        response = _get_with_retry(f"{base_url}/{encoded_term_id}", timeout=config["timeout"])
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_term_hierarchical_children(
    ontology: str,
    term_id: str,
    size: int = 20,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get hierarchical children of a term. Inlined from patch functions."""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = f"{config['ols_base_url']}/ontologies/{ontology}/terms"

    encoded_term_id = urllib.parse.quote(term_id, safe='')
    params = {"size": size}

    try:
        response = _get_with_retry(
            f"{base_url}/{encoded_term_id}/hierarchicalChildren",
            params=params,
            timeout=config["timeout"]
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_efo_id_by_disease_name(
    disease_name: str,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get EFO ID by disease name. Inlined from patch functions."""
    return search_ontology_terms("efo", disease_name, 10, config=config)


def get_cell_ontology_terms(
    cell_type: str,
    size: int = 10,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get cell ontology terms. Inlined from patch functions."""
    return search_ontology_terms("cl", cell_type, size, config=config)


# ==============================================================================
# Helper Functions
# ==============================================================================
def fetch_go_term_names(
    go_ids: List[str],
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, str]:
    """Resolve GO term ids to human-readable names with ONE QuickGO request.

    The annotation/search endpoint returns ``goName: null``, so names have to
    come from the ontology term endpoint. It accepts a comma-separated id list,
    which keeps this to a single extra call per annotation batch.

    Returns a mapping {go_id: name}; an empty dict if the lookup fails.
    """
    config = {**DEFAULT_CONFIG, **(config or {})}
    unique_ids = sorted({term_id for term_id in go_ids if term_id})
    if not unique_ids:
        return {}

    terms_base = config["quickgo_terms_base_url"]
    encoded = ",".join(urllib.parse.quote(term_id, safe='') for term_id in unique_ids)

    try:
        response = _get_with_retry(
            f"{terms_base}/{encoded}",
            headers={"Accept": "application/json"},
            timeout=config["timeout"]
        )
        response.raise_for_status()
        data = response.json()
    except Exception:
        return {}

    return {
        entry.get("id"): entry.get("name", "")
        for entry in data.get("results", [])
        if entry.get("id")
    }


def parse_go_annotation_results(
    go_data: Dict[str, Any],
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Parse QuickGO annotation results, filling in missing GO term names."""
    if "error" in go_data:
        return go_data

    results = go_data.get("results", [])

    # Annotation results carry goName: null, so resolve the names separately.
    term_names: Dict[str, str] = {}
    if any(not annotation.get("goName") for annotation in results):
        term_names = fetch_go_term_names(
            [annotation.get("goId", "") for annotation in results], config
        )

    parsed_annotations = []

    for annotation in results:
        go_id = annotation.get("goId", "")
        parsed_annotations.append({
            "go_id": go_id,
            "go_name": annotation.get("goName") or term_names.get(go_id, ""),
            "go_aspect": annotation.get("goAspect", ""),
            "evidence_code": annotation.get("goEvidence", ""),
            "gene_product_id": annotation.get("geneProductId", ""),
            "symbol": annotation.get("symbol", ""),
            "taxon_id": annotation.get("taxonId", "")
        })

    return {
        "annotations": parsed_annotations,
        "total": len(parsed_annotations),
        "page_info": go_data.get("pageInfo", {})
    }


def parse_ontology_search_results(search_data: Dict[str, Any]) -> Dict[str, Any]:
    """Parse OLS ontology search results."""
    if "error" in search_data:
        return search_data

    response = search_data.get("response", {})
    docs = response.get("docs", [])
    parsed_terms = []

    for doc in docs:
        parsed_terms.append({
            "id": doc.get("obo_id", doc.get("iri", "")),
            "label": doc.get("label", ""),
            "description": doc.get("description", []),
            "ontology_name": doc.get("ontology_name", ""),
            "type": doc.get("type", "")
        })

    return {
        "terms": parsed_terms,
        "total": response.get("numFound", len(parsed_terms)),
        "start": response.get("start", 0)
    }


# ==============================================================================
# Main Function (main logic extracted from use case)
# ==============================================================================
def run_gene_ontology_search(
    gene_name: Optional[str] = None,
    ontology: str = "go",
    query: Optional[str] = None,
    search_type: str = "gene",
    size: Optional[int] = None,
    exact_match: bool = False,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for Gene Ontology and ontology term search.

    Args:
        gene_name: Gene name to search for (for gene-based search)
        ontology: Ontology to search (go, efo, cl, etc.)
        query: General search query (for term-based search)
        search_type: Type of search ('gene', 'term', 'disease', 'cell')
        size: Maximum number of results to return
        exact_match: Whether to require exact match
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Ontology search results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_gene_ontology_search(gene_name="TP53", size=10)
        >>> print(len(result['result']['annotations']))
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if size is None:
        size = config["default_size"]

    # Validate inputs
    if search_type == "gene" and not gene_name:
        raise ValueError("Gene name must be provided for gene search")
    elif search_type in ["term", "disease", "cell"] and not query:
        raise ValueError("Query must be provided for term/disease/cell search")

    result = None

    # Perform search based on type
    if search_type == "gene":
        # Gene Ontology annotation search
        raw_result = get_go_terms_by_gene(
            gene_name=gene_name,
            size=size,
            exact_match=exact_match,
            config=config
        )
        result = parse_go_annotation_results(raw_result, config=config)
        result["search_type"] = "gene_annotation"
        result["gene_name"] = gene_name

    elif search_type == "disease":
        # Disease/phenotype search using EFO
        raw_result = get_efo_id_by_disease_name(query or gene_name, config=config)
        result = parse_ontology_search_results(raw_result)
        result["search_type"] = "disease"
        result["query"] = query or gene_name

    elif search_type == "cell":
        # Cell type search using Cell Ontology
        raw_result = get_cell_ontology_terms(query or gene_name, size, config=config)
        result = parse_ontology_search_results(raw_result)
        result["search_type"] = "cell"
        result["query"] = query or gene_name

    else:  # term search
        # General ontology term search
        raw_result = search_ontology_terms(ontology, query, size, config=config)
        result = parse_ontology_search_results(raw_result)
        result["search_type"] = "term"
        result["ontology"] = ontology
        result["query"] = query

    if "error" in result:
        raise RuntimeError(f"Ontology search failed: {result['error']}")

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "result": result,
            "metadata": {
                "gene_name": gene_name,
                "ontology": ontology,
                "query": query,
                "search_type": search_type,
                "size": size,
                "exact_match": exact_match,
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
            "gene_name": gene_name,
            "ontology": ontology,
            "query": query,
            "search_type": search_type,
            "size": size,
            "exact_match": exact_match,
            "total_results": result.get("total", 0),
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

    # Main search parameters
    search_group = parser.add_mutually_exclusive_group(required=True)
    search_group.add_argument(
        "--gene-name",
        help="Gene name for GO annotation search (e.g., TP53)"
    )
    search_group.add_argument(
        "--query",
        help="General search query for ontology terms"
    )

    parser.add_argument(
        "--search-type",
        choices=["gene", "term", "disease", "cell"],
        default="gene",
        help="Type of search to perform (default: gene)"
    )
    parser.add_argument(
        "--ontology",
        default="go",
        help="Ontology to search for term search (default: go)"
    )
    parser.add_argument(
        "--size",
        type=int,
        default=10,
        help="Maximum number of results to return (default: 10)"
    )
    parser.add_argument(
        "--exact-match",
        action="store_true",
        help="Require exact match for gene search"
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

    # Determine search parameters
    gene_name = args.gene_name
    query = args.query
    search_type = args.search_type

    # Auto-detect search type if not explicitly set
    if gene_name and search_type == "gene":
        pass  # Gene search
    elif query and search_type == "term":
        pass  # Term search
    elif args.gene_name:
        gene_name = args.gene_name
        search_type = "gene"
    elif args.query:
        query = args.query
        search_type = "term"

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
        result = run_gene_ontology_search(
            gene_name=gene_name,
            ontology=args.ontology,
            query=query,
            search_type=search_type,
            size=args.size,
            exact_match=args.exact_match,
            output_file=args.output,
            config=config,
            **cli_config
        )

        print(f"✅ Success: Gene ontology search completed")
        if result.get('output_file'):
            print(f"📄 Output saved: {result['output_file']}")

        # Print key result info
        search_result = result['result']
        search_type = search_result.get('search_type', 'unknown')
        total = search_result.get('total', 0)

        if search_type == "gene_annotation":
            print(f"🧬 Gene: {search_result.get('gene_name', 'N/A')}")
            print(f"🔬 Found {total} GO annotations")

            annotations = search_result.get('annotations', [])
            for i, annotation in enumerate(annotations[:3]):
                go_id = annotation.get('go_id', 'N/A')
                go_name = annotation.get('go_name', 'N/A')
                aspect = annotation.get('go_aspect', 'N/A')
                print(f"  {i+1}. {go_id}: {go_name} [{aspect}]")

        else:
            ontology = search_result.get('ontology', args.ontology)
            query_term = search_result.get('query', 'N/A')
            print(f"🔍 Query: {query_term} (ontology: {ontology})")
            print(f"📝 Found {total} terms")

            terms = search_result.get('terms', [])
            for i, term in enumerate(terms[:3]):
                term_id = term.get('id', 'N/A')
                label = term.get('label', 'N/A')
                print(f"  {i+1}. {term_id}: {label}")

        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()