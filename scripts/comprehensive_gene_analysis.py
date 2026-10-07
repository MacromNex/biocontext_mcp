#!/usr/bin/env python3
"""
Script: comprehensive_gene_analysis.py
Description: Comprehensive multi-database gene analysis combining UniProt, AlphaFold, KEGG, GO, Ensembl, and clinical trials

Original Use Case: examples/use_case_7_comprehensive_gene_analysis.py
Dependencies Removed: Inlined all functions from the individual clean scripts

Usage:
    python scripts/comprehensive_gene_analysis.py --gene-symbol <gene> --output <output_file>

Example:
    python scripts/comprehensive_gene_analysis.py --gene-symbol EGFR --include-structure --include-trials --output results/egfr_comprehensive.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import sys
import time
from pathlib import Path
from typing import Union, Optional, Dict, Any, List
import requests
import urllib.parse

# ==============================================================================
# Configuration (extracted and combined from all scripts)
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


def _get_with_retry_cfg(url, **kwargs):
    """_get_with_retry() honouring DEFAULT_CONFIG['max_retries']."""
    return _get_with_retry(url, max_retries=DEFAULT_CONFIG.get("max_retries", 2), **kwargs)


# ---------------------------------------------------------------------------
# Ensembl result cache
#
# Ensembl's REST service intermittently returns 5xx. The retry helper absorbs
# short blips; this cache lets a previously fetched result be reused while it
# is fresh and, when the live lookup fails outright, be served explicitly as
# a stale fallback (marked ``_cache`` = hit | miss | stale). Failures are
# never cached.
# ---------------------------------------------------------------------------
DEFAULT_CACHE_TTL_SECONDS = 86400
DEFAULT_CACHE_PATH = Path(__file__).resolve().parent.parent / ".cache" / "ensembl_lookup.json"


def _cache_load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return {}


def _cache_store(path, cache):
    try:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(cache, indent=2))
        tmp.replace(target)
    except OSError:
        pass


def cached_ensembl_lookup(cache_key, fetch, config=None):
    """Call ``fetch()`` through a TTL cache, with stale fallback on failure."""
    config = config or {}
    use_cache = config.get("use_cache", True)
    ttl = config.get("cache_ttl_seconds", DEFAULT_CACHE_TTL_SECONDS)
    cache_path = config.get("cache_path", DEFAULT_CACHE_PATH)

    cache = _cache_load(cache_path) if use_cache else {}
    entry = cache.get(cache_key) if use_cache else None

    if entry and (time.time() - entry.get("stored_at", 0)) <= ttl:
        data = dict(entry["data"])
        data["_cache"] = "hit"
        return data

    failure = None
    try:
        data = fetch()
        if isinstance(data, dict) and "error" in data:
            failure = str(data["error"])
        else:
            if use_cache:
                cache[cache_key] = {"stored_at": time.time(), "data": data}
                _cache_store(cache_path, cache)
            result = dict(data) if isinstance(data, dict) else {"data": data}
            result["_cache"] = "miss"
            return result
    except Exception as exc:
        failure = str(exc)

    if entry:
        stale = dict(entry["data"])
        stale["_cache"] = "stale"
        stale["_warning"] = f"live lookup failed ({failure}); served cached result"
        return stale
    return {"error": f"Exception occurred: {failure}"}


DEFAULT_CONFIG = {
    # UniProt
    "uniprot_base_url": "https://rest.uniprot.org/uniprotkb/search",
    # AlphaFold
    "alphafold_base_url": "https://alphafold.ebi.ac.uk/api/prediction",
    # Ensembl
    "ensembl_base_url": "https://rest.ensembl.org/lookup/symbol",
    # Clinical Trials
    "trials_base_url": "https://clinicaltrials.gov/api/v2/studies",
    # KEGG
    "kegg_base_url": "https://rest.kegg.jp",
    # Gene Ontology
    "quickgo_base_url": "https://www.ebi.ac.uk/QuickGO/services/annotation/search",
    "ols_base_url": "https://www.ebi.ac.uk/ols/api",

    # Common settings
    "default_species": "9606",  # Human
    "timeout": 30,
    "delay_between_calls": 1.0,  # Rate limiting
    "max_retries": 2
}

# ==============================================================================
# All Core Functions (inlined from individual scripts)
# ==============================================================================

# UniProt functions
def get_uniprot_protein_info(
    protein_id: Optional[str] = None,
    protein_name: Optional[str] = None,
    gene_symbol: Optional[str] = None,
    species: Optional[str] = None,
    include_references: bool = False,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get UniProt protein information. Inlined from uniprot_protein_lookup.py"""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["uniprot_base_url"]

    if not protein_id and not protein_name and not gene_symbol:
        return {"error": "At least one of protein_id or protein_name or gene_symbol must be provided."}

    query_parts = []
    if protein_id:
        query_parts.append(f"accession:{protein_id}")
    elif protein_name:
        query_parts.append(f"protein_name:{protein_name}")
    elif gene_symbol:
        query_parts.append(f"gene:{gene_symbol}")

    if species:
        species = str(species).strip()
        if species.isdigit():
            query_parts.append(f"organism_id:{species}")
        else:
            query_parts.append(f'taxonomy_name:"{species}"')

    query = " AND ".join(query_parts)
    params = {"query": query, "format": "json"}

    try:
        response = _get_with_retry_cfg(base_url, params=params, timeout=config["timeout"])
        response.raise_for_status()
        result = response.json()
        if not result.get("results"):
            return {"error": "No results found for the given query."}

        first_result = result["results"][0]
        if not include_references:
            first_result.pop("references", None)
            first_result.pop("uniProtKBCrossReferences", None)

        return first_result
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# AlphaFold functions
def get_alphafold_info_by_uniprot_id(uniprot_id: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Get AlphaFold structure by UniProt ID. Inlined from alphafold_structure_lookup.py"""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["alphafold_base_url"]

    try:
        response = _get_with_retry_cfg(f"{base_url}/{uniprot_id}", timeout=config["timeout"])
        response.raise_for_status()
        result = response.json()
        return result[0] if result else {"error": "No AlphaFold data found"}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_alphafold_info_by_protein_symbol(
    protein_symbol: str, species: str = "9606", config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get AlphaFold structure by protein symbol. Inlined from alphafold_structure_lookup.py"""
    uniprot_result = get_uniprot_protein_info(gene_symbol=protein_symbol, species=species, config=config)
    if "error" in uniprot_result:
        return uniprot_result

    uniprot_id = uniprot_result.get("primaryAccession")
    if not uniprot_id:
        return {"error": "Could not find UniProt ID for protein symbol"}

    return get_alphafold_info_by_uniprot_id(uniprot_id, config=config)


# Ensembl functions
def get_ensembl_id_from_gene_symbol(
    gene_symbol: str, species: str = "9606", config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get Ensembl ID from gene symbol. Inlined from ensembl_gene_lookup.py"""
    config = {**DEFAULT_CONFIG, **(config or {})}
    species_map = {"9606": "human", "10090": "mouse"}
    species_name = species_map.get(species, "human")
    base_url = f"{config['ensembl_base_url']}/{species_name}/{gene_symbol}"

    def _fetch():
        response = _get_with_retry_cfg(
            base_url,
            headers={"Content-Type": "application/json"},
            timeout=config["timeout"]
        )
        response.raise_for_status()
        return response.json()

    return cached_ensembl_lookup(f"{species_name}:{gene_symbol}", _fetch, config)


# Clinical trials functions
def search_studies(
    condition: str,
    intervention: Optional[str] = None,
    location: Optional[str] = None,
    status: Optional[str] = None,
    page_size: int = 20,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Search clinical trials. Inlined from clinical_trials_search.py"""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["trials_base_url"]

    query_params = []
    if condition and condition.strip():
        query_params.append(f"AREA[ConditionSearch]{condition}")
    if intervention and intervention.strip():
        query_params.append(f"AREA[InterventionSearch]{intervention}")
    if location and location.strip():
        query_params.append(f"AREA[LocationSearch]{location}")
    if status and status.strip():
        query_params.append(f"AREA[OverallStatus]{status}")

    params = {
        "query.cond": " AND ".join(query_params) if query_params else condition,
        "countTotal": "true",
        "pageSize": page_size,
        "format": "json"
    }

    try:
        response = _get_with_retry_cfg(base_url, params=params, timeout=config["timeout"])
        response.raise_for_status()
        result = response.json()

        studies = []
        if "studies" in result:
            for study in result["studies"]:
                protocol_section = study.get("protocolSection", {})
                identification_module = protocol_section.get("identificationModule", {})
                status_module = protocol_section.get("statusModule", {})
                design_module = protocol_section.get("designModule", {})

                studies.append({
                    "nctId": identification_module.get("nctId", ""),
                    "briefTitle": identification_module.get("briefTitle", ""),
                    "condition": protocol_section.get("conditionsModule", {}).get("conditions", []),
                    "overallStatus": status_module.get("overallStatus", ""),
                    "phase": design_module.get("phases", []),
                    "studyType": design_module.get("studyType", ""),
                    "briefSummary": identification_module.get("briefSummary", "")
                })

        return {
            "studies": studies,
            "totalCount": result.get("totalCount", len(studies)),
            "nextPageToken": result.get("nextPageToken")
        }
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# KEGG functions
def get_kegg_id_by_gene_symbol(
    gene_symbol: str, organism_code: str = "hsa", config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get KEGG ID by gene symbol. Inlined from kegg_pathways_analysis.py"""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = f"{config['kegg_base_url']}/find/{organism_code}"

    try:
        response = _get_with_retry_cfg(f"{base_url}/{gene_symbol}", timeout=config["timeout"])
        response.raise_for_status()
        return {"data": response.text, "gene_symbol": gene_symbol}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# Gene Ontology functions
def get_go_terms_by_gene(
    gene_name: str, size: int = 10, exact_match: bool = False, config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get GO terms by gene. Inlined from gene_ontology_search.py"""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["quickgo_base_url"]

    params = {"symbol": gene_name, "limit": size, "taxonId": config["default_species"]}

    try:
        response = _get_with_retry_cfg(base_url, params=params, timeout=config["timeout"])
        response.raise_for_status()
        result = response.json()

        if not result.get("results") and not exact_match:
            params = {"geneProductId": f"UniProtKB:{gene_name}", "limit": size}
            response = _get_with_retry_cfg(base_url, params=params, timeout=config["timeout"])
            response.raise_for_status()
            result = response.json()

        return result
    except Exception as e:
        # Fallback to OLS search
        return search_ontology_terms("go", gene_name, size, config=config)


def search_ontology_terms(
    ontology: str, query: str, size: int = 10, config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Search ontology terms. Inlined from gene_ontology_search.py"""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = f"{config['ols_base_url']}/search"

    params = {"q": query, "ontology": ontology, "rows": size}

    try:
        response = _get_with_retry_cfg(base_url, params=params, timeout=config["timeout"])
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# ==============================================================================
# Workflow Functions
# ==============================================================================
def safe_api_call(func, *args, **kwargs):
    """Safely call an API function with error handling."""
    try:
        result = func(*args, **kwargs)
        if isinstance(result, dict) and "error" in result:
            return {"status": "api_error", "error": result["error"], "data": None}
        return {"status": "success", "error": None, "data": result}
    except Exception as e:
        return {"status": "exception", "error": str(e), "data": None}


def extract_key_info(step_result: Dict[str, Any], step_name: str) -> Dict[str, Any]:
    """Extract key information from each step for summary."""
    if step_result["status"] != "success":
        return {"status": "failed", "error": step_result.get("error", "Unknown error")}

    data = step_result["data"]

    if step_name == "uniprot":
        return {
            "status": "success",
            "protein_id": data.get("primaryAccession", ""),
            "protein_name": data.get("proteinDescription", {}).get("recommendedName", {}).get("fullName", {}).get("value", ""),
            "organism": data.get("organism", {}).get("scientificName", "")
        }
    elif step_name == "ensembl":
        return {
            "status": "success",
            "gene_id": data.get("id", ""),
            "chromosome": data.get("seq_region_name", ""),
            "start": data.get("start", 0),
            "end": data.get("end", 0),
            "biotype": data.get("biotype", "")
        }
    elif step_name == "alphafold":
        return {
            "status": "success",
            "model_confidence": data.get("confidenceAvgLocalScore", 0),
            "model_date": data.get("modelCreatedDate", ""),
            "uniprot_id": data.get("uniprotId", "")
        }
    elif step_name == "go_terms":
        if "results" in data:
            return {
                "status": "success",
                "total_annotations": len(data.get("results", [])),
                "sample_terms": [r.get("goId", "") for r in data.get("results", [])[:5]]
            }
        elif "response" in data and "docs" in data["response"]:
            return {
                "status": "success",
                "total_terms": len(data["response"]["docs"]),
                "sample_terms": [d.get("obo_id", "") for d in data["response"]["docs"][:5]]
            }
    elif step_name == "clinical_trials":
        return {
            "status": "success",
            "total_studies": data.get("totalCount", 0),
            "retrieved_studies": len(data.get("studies", [])),
            "sample_nct_ids": [s.get("nctId", "") for s in data.get("studies", [])[:3]]
        }
    elif step_name == "kegg":
        lines = data.get("data", "").strip().split('\n') if data.get("data") else []
        return {
            "status": "success",
            "total_genes": len([l for l in lines if l.strip()]),
            "sample_ids": [l.split('\t')[0] if '\t' in l else l for l in lines[:3] if l.strip()]
        }

    return {"status": "success", "data_type": type(data).__name__}


# ==============================================================================
# Main Function
# ==============================================================================
def run_comprehensive_analysis(
    gene_symbol: str,
    species: Optional[str] = None,
    include_structure: bool = False,
    include_trials: bool = False,
    include_kegg: bool = False,
    max_trials: int = 5,
    delay: float = 1.0,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Run comprehensive gene analysis combining multiple databases.

    Args:
        gene_symbol: Gene symbol to analyze
        species: Species taxonomy ID (default: 9606 for human)
        include_structure: Include AlphaFold structure analysis
        include_trials: Include clinical trials search
        include_kegg: Include KEGG pathway analysis
        max_trials: Maximum number of clinical trials to retrieve
        delay: Delay between API calls in seconds
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing comprehensive analysis results
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}
    config["delay_between_calls"] = delay

    if species is None:
        species = config["default_species"]

    analysis_results = {
        "gene_symbol": gene_symbol,
        "species": species,
        "analysis_timestamp": __import__('datetime').datetime.now().isoformat(),
        "workflow_steps": {},
        "summary": {}
    }

    print(f"Starting comprehensive analysis for gene: {gene_symbol}", file=sys.stderr)

    # Step 1: Ensembl lookup
    print("Step 1: Getting Ensembl gene ID...", file=sys.stderr)
    ensembl_result = safe_api_call(get_ensembl_id_from_gene_symbol, gene_symbol, species, config)
    analysis_results["workflow_steps"]["ensembl"] = ensembl_result
    analysis_results["summary"]["ensembl"] = extract_key_info(ensembl_result, "ensembl")

    if ensembl_result["status"] == "success":
        print(f"  ✓ Ensembl ID: {ensembl_result['data'].get('id', 'N/A')}", file=sys.stderr)
    else:
        print(f"  ✗ Ensembl lookup failed: {ensembl_result.get('error', 'Unknown error')}", file=sys.stderr)

    time.sleep(delay)

    # Step 2: UniProt lookup
    print("Step 2: Getting UniProt protein information...", file=sys.stderr)
    uniprot_result = safe_api_call(
        get_uniprot_protein_info, gene_symbol=gene_symbol, species=species, config=config
    )
    analysis_results["workflow_steps"]["uniprot"] = uniprot_result
    analysis_results["summary"]["uniprot"] = extract_key_info(uniprot_result, "uniprot")

    uniprot_id = None
    if uniprot_result["status"] == "success":
        uniprot_id = uniprot_result["data"].get("primaryAccession")
        print(f"  ✓ UniProt ID: {uniprot_id}", file=sys.stderr)
    else:
        print(f"  ✗ UniProt lookup failed: {uniprot_result.get('error', 'Unknown error')}", file=sys.stderr)

    time.sleep(delay)

    # Step 3: Gene Ontology
    print("Step 3: Getting Gene Ontology terms...", file=sys.stderr)
    go_result = safe_api_call(get_go_terms_by_gene, gene_symbol, 10, False, config)
    analysis_results["workflow_steps"]["go_terms"] = go_result
    analysis_results["summary"]["go_terms"] = extract_key_info(go_result, "go_terms")

    if go_result["status"] == "success":
        go_data = go_result["data"]
        if "results" in go_data:
            print(f"  ✓ Found {len(go_data['results'])} GO annotations", file=sys.stderr)
        elif "response" in go_data:
            print(f"  ✓ Found {len(go_data['response'].get('docs', []))} GO terms", file=sys.stderr)
    else:
        print(f"  ✗ GO lookup failed: {go_result.get('error', 'Unknown error')}", file=sys.stderr)

    time.sleep(delay)

    # Step 4: AlphaFold structure (optional)
    if include_structure:
        print("Step 4: Getting AlphaFold structure information...", file=sys.stderr)
        alphafold_result = safe_api_call(
            get_alphafold_info_by_protein_symbol, gene_symbol, species, config
        )
        analysis_results["workflow_steps"]["alphafold"] = alphafold_result
        analysis_results["summary"]["alphafold"] = extract_key_info(alphafold_result, "alphafold")

        if alphafold_result["status"] == "success":
            confidence = alphafold_result["data"].get("confidenceAvgLocalScore", 0)
            print(f"  ✓ AlphaFold structure found (avg confidence: {confidence:.2f})", file=sys.stderr)
        else:
            print(f"  ✗ AlphaFold lookup failed: {alphafold_result.get('error', 'Unknown error')}", file=sys.stderr)

        time.sleep(delay)

    # Step 5: KEGG pathways (optional)
    if include_kegg:
        print("Step 5: Getting KEGG pathway information...", file=sys.stderr)
        kegg_result = safe_api_call(get_kegg_id_by_gene_symbol, gene_symbol, "hsa", config)
        analysis_results["workflow_steps"]["kegg"] = kegg_result
        analysis_results["summary"]["kegg"] = extract_key_info(kegg_result, "kegg")

        if kegg_result["status"] == "success":
            kegg_data = kegg_result["data"].get("data", "")
            gene_count = len([l for l in kegg_data.split('\n') if l.strip()])
            print(f"  ✓ Found {gene_count} KEGG gene entries", file=sys.stderr)
        else:
            print(f"  ✗ KEGG lookup failed: {kegg_result.get('error', 'Unknown error')}", file=sys.stderr)

        time.sleep(delay)

    # Step 6: Clinical trials (optional)
    if include_trials:
        print("Step 6: Searching clinical trials...", file=sys.stderr)
        trials_result = safe_api_call(
            search_studies, gene_symbol, None, None, "Recruiting", max_trials, config
        )
        analysis_results["workflow_steps"]["clinical_trials"] = trials_result
        analysis_results["summary"]["clinical_trials"] = extract_key_info(trials_result, "clinical_trials")

        if trials_result["status"] == "success":
            total_count = trials_result["data"].get("totalCount", 0)
            retrieved = len(trials_result["data"].get("studies", []))
            print(f"  ✓ Found {retrieved} recruiting trials ({total_count} total)", file=sys.stderr)
        else:
            print(f"  ✗ Clinical trials search failed: {trials_result.get('error', 'Unknown error')}", file=sys.stderr)

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(analysis_results, f, indent=2)

    failed_steps = [name for name, step in analysis_results["summary"].items()
                    if step.get("status") != "success"]
    if failed_steps:
        print(f"\n⚠️  Comprehensive analysis finished with {len(failed_steps)} failed "
              f"step(s): {', '.join(failed_steps)}", file=sys.stderr)
    else:
        print(f"\n✅ Comprehensive analysis completed for {gene_symbol}", file=sys.stderr)

    return {
        "result": analysis_results,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "gene_symbol": gene_symbol,
            "species": species,
            "steps_completed": len(analysis_results["workflow_steps"]),
            "include_structure": include_structure,
            "include_trials": include_trials,
            "include_kegg": include_kegg,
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

    # Required parameters
    parser.add_argument(
        "--gene-symbol",
        required=True,
        help="Gene symbol to analyze (e.g., TP53, BRCA1, EGFR)"
    )
    parser.add_argument(
        "--species",
        default="9606",
        help="Species taxonomy ID (default: 9606 for human)"
    )

    # Analysis options
    parser.add_argument(
        "--include-structure",
        action="store_true",
        help="Include AlphaFold structure information"
    )
    parser.add_argument(
        "--include-trials",
        action="store_true",
        help="Search for related clinical trials"
    )
    parser.add_argument(
        "--include-kegg",
        action="store_true",
        help="Include KEGG pathway analysis"
    )
    parser.add_argument(
        "--max-trials",
        type=int,
        default=5,
        help="Maximum number of clinical trials to include (default: 5)"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay between API calls in seconds (default: 1.0)"
    )

    # Output
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format)"
    )
    parser.add_argument(
        "--config", "-c",
        help="Config file (JSON)"
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Bypass the local Ensembl result cache (forces a live lookup)"
    )

    args = parser.parse_args()

    # Load config if provided
    config = None
    if args.config:
        try:
            with open(args.config) as f:
                config = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"❌ Error: cannot read --config {args.config}: {e}", file=sys.stderr)
            sys.exit(1)

    if args.no_cache:
        config = {**(config or {}), "use_cache": False}

    try:
        # Run comprehensive analysis
        result = run_comprehensive_analysis(
            gene_symbol=args.gene_symbol,
            species=args.species,
            include_structure=args.include_structure,
            include_trials=args.include_trials,
            include_kegg=args.include_kegg,
            max_trials=args.max_trials,
            delay=args.delay,
            output_file=args.output,
            config=config
        )

        if result.get('output_file'):
            print(f"📄 Comprehensive analysis saved: {result['output_file']}")

        # Print summary
        analysis_data = result['result']
        summary = analysis_data.get('summary', {})

        print(f"\n📊 Analysis Summary for {args.gene_symbol}:")

        succeeded, failed = [], []
        for step_name, step_summary in summary.items():
            status = step_summary.get('status', 'unknown')
            if status == 'success':
                succeeded.append(step_name)
                print(f"  ✓ {step_name.replace('_', ' ').title()}: Success")
            else:
                failed.append(step_name)
                print(f"  ✗ {step_name.replace('_', ' ').title()}: Failed")

        if summary and not succeeded:
            print(f"❌ Error: every analysis step failed "
                  f"({len(failed)}/{len(summary)})", file=sys.stderr)
            sys.exit(1)
        if failed:
            print(f"⚠️  {len(failed)}/{len(summary)} step(s) failed: {', '.join(failed)}",
                  file=sys.stderr)

        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()