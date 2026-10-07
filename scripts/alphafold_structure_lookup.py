#!/usr/bin/env python3
"""
Script: alphafold_structure_lookup.py
Description: Retrieve protein structure predictions from AlphaFold database

Original Use Case: examples/use_case_2_alphafold_structure_lookup.py
Dependencies Removed: Inlined AlphaFold and UniProt functions from patches/fix_use_case_functions.py

Usage:
    python scripts/alphafold_structure_lookup.py --input <protein_symbol> --output <output_file>

Example:
    python scripts/alphafold_structure_lookup.py --protein-symbol TP53 --species 9606 --output results/tp53_alphafold.json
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
    "uniprot_base_url": "https://rest.uniprot.org/uniprotkb/search",
    "alphafold_base_url": "https://alphafold.ebi.ac.uk/api/prediction",
    "format": "json",
    "default_species": "9606",  # Human
    "timeout": 30
}

# ==============================================================================
# Utility Functions (inlined from patches/fix_use_case_functions.py)
# ==============================================================================
def get_uniprot_protein_info(
    protein_id: Optional[str] = None,
    protein_name: Optional[str] = None,
    gene_symbol: Optional[str] = None,
    species: Optional[str] = None,
    include_references: bool = False,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Retrieve protein information from UniProt database. Inlined from patch functions."""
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
    params = {"query": query, "format": config["format"]}

    try:
        response = _get_with_retry(base_url, params=params, timeout=config["timeout"])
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


def get_alphafold_info_by_uniprot_id(uniprot_id: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Get AlphaFold structure information for a UniProt ID. Inlined from patch functions."""
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["alphafold_base_url"]

    try:
        response = _get_with_retry(f"{base_url}/{uniprot_id}", timeout=config["timeout"])
        response.raise_for_status()
        result = response.json()
        return result[0] if result else {"error": "No AlphaFold data found"}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_alphafold_info_by_protein_symbol(
    protein_symbol: str,
    species: str = "9606",
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get AlphaFold structure information for a protein symbol. Inlined from patch functions."""
    # First get UniProt ID
    uniprot_result = get_uniprot_protein_info(gene_symbol=protein_symbol, species=species, config=config)
    if "error" in uniprot_result:
        return uniprot_result

    uniprot_id = uniprot_result.get("primaryAccession")
    if not uniprot_id:
        return {"error": "Could not find UniProt ID for protein symbol"}

    return get_alphafold_info_by_uniprot_id(uniprot_id, config=config)


# ==============================================================================
# Main Function (main logic extracted from use case)
# ==============================================================================
def run_alphafold_lookup(
    protein_symbol: Optional[str] = None,
    uniprot_id: Optional[str] = None,
    species: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for AlphaFold protein structure lookup.

    Args:
        protein_symbol: Gene/protein symbol (e.g., TP53)
        uniprot_id: UniProt protein ID (e.g., P04637)
        species: Species taxonomy ID or name (default: 9606 for human)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: AlphaFold structure information
            - uniprot_info: UniProt information (if looked up by symbol)
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_alphafold_lookup(protein_symbol="TP53", species="9606")
        >>> print(result['result']['uniprotId'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if species is None:
        species = config["default_species"]

    # Validate inputs
    if not protein_symbol and not uniprot_id:
        raise ValueError("Either protein_symbol or uniprot_id must be provided")

    uniprot_info = None
    result = None

    # Get AlphaFold structure information
    if uniprot_id:
        # Direct lookup by UniProt ID
        result = get_alphafold_info_by_uniprot_id(uniprot_id, config=config)
    else:
        # Lookup by protein symbol (requires UniProt lookup first)
        result = get_alphafold_info_by_protein_symbol(protein_symbol, species, config=config)

        # Also get UniProt info for metadata
        uniprot_info = get_uniprot_protein_info(gene_symbol=protein_symbol, species=species, config=config)

    if "error" in result:
        raise RuntimeError(f"AlphaFold lookup failed: {result['error']}")

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "result": result,
            "uniprot_info": uniprot_info,
            "metadata": {
                "protein_symbol": protein_symbol,
                "uniprot_id": uniprot_id,
                "species": species,
                "timestamp": __import__('datetime').datetime.now().isoformat(),
                "config": config
            }
        }

        with open(output_path, 'w') as f:
            json.dump(output_data, f, indent=2)

    return {
        "result": result,
        "uniprot_info": uniprot_info,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "protein_symbol": protein_symbol,
            "uniprot_id": uniprot_id,
            "species": species,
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

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--protein-symbol",
        help="Gene/protein symbol (e.g., TP53)"
    )
    input_group.add_argument(
        "--uniprot-id",
        help="UniProt protein ID (e.g., P04637)"
    )

    parser.add_argument(
        "--species",
        default="9606",
        help="Species taxonomy ID or name (default: 9606 for human)"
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
        result = run_alphafold_lookup(
            protein_symbol=args.protein_symbol,
            uniprot_id=args.uniprot_id,
            species=args.species,
            output_file=args.output,
            config=config,
            **cli_config
        )

        print(f"✅ Success: AlphaFold lookup completed")
        if result.get('output_file'):
            print(f"📄 Output saved: {result['output_file']}")

        # Print key result info
        structure_info = result['result']
        if 'uniprotId' in structure_info:
            print(f"🧬 UniProt ID: {structure_info['uniprotId']}")
        if 'modelCreatedDate' in structure_info:
            print(f"📅 Model Created: {structure_info['modelCreatedDate']}")
        if 'confidenceAvgLocalScore' in structure_info:
            confidence = structure_info['confidenceAvgLocalScore']
            print(f"🎯 Avg Confidence: {confidence:.2f}")

        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()