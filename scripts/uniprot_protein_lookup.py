#!/usr/bin/env python3
"""
Script: uniprot_protein_lookup.py
Description: Retrieve protein information from UniProt database using various identifiers

Original Use Case: examples/use_case_1_uniprot_protein_lookup.py
Dependencies Removed: Inlined get_uniprot_protein_info from patches/fix_use_case_functions.py

Usage:
    python scripts/uniprot_protein_lookup.py --gene-symbol <gene_symbol> --output <output_file>

Example:
    python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --species 9606 --output results/tp53_uniprot.json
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
    "base_url": "https://rest.uniprot.org/uniprotkb/search",
    "format": "json",
    "include_references": False,
    "default_species": "9606",  # Human
    "timeout": 30,
    "max_retries": 2
}

# ==============================================================================
# Core Function (inlined from patches/fix_use_case_functions.py)
# ==============================================================================
def get_uniprot_protein_info(
    protein_id: Optional[str] = None,
    protein_name: Optional[str] = None,
    gene_symbol: Optional[str] = None,
    species: Optional[str] = None,
    include_references: bool = False,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Retrieve protein information from UniProt database.

    Inlined from patches/fix_use_case_functions.py to minimize dependencies.

    Args:
        protein_id: UniProt protein ID (e.g., P04637 for TP53)
        protein_name: Protein name to search for
        gene_symbol: Gene symbol to search for
        species: Species taxonomy ID or name
        include_references: Include references in response
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)

    Returns:
        Dict containing protein information or error details
    """
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["base_url"]

    # Ensure at least one search parameter was provided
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
        # Try to determine if it's a taxonomy ID (numeric) or a name
        if species.isdigit():
            query_parts.append(f"organism_id:{species}")
        else:
            query_parts.append(f'taxonomy_name:"{species}"')

    query = " AND ".join(query_parts)

    params = {
        "query": query,
        "format": config["format"],
    }

    try:
        response = _get_with_retry(
            base_url,
            params=params,
            timeout=config["timeout"],
            max_retries=config.get("max_retries", 2),
        )
        response.raise_for_status()

        result = response.json()
        if not result.get("results"):
            return {"error": "No results found for the given query."}

        first_result = result["results"][0]

        # Remove references and cross-references by default to reduce response size
        if not include_references:
            first_result.pop("references", None)
            first_result.pop("uniProtKBCrossReferences", None)

        return first_result
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# ==============================================================================
# Main Function (main logic extracted from use case)
# ==============================================================================
def run_uniprot_lookup(
    gene_symbol: Optional[str] = None,
    protein_id: Optional[str] = None,
    protein_name: Optional[str] = None,
    species: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for UniProt protein information lookup.

    Args:
        gene_symbol: Gene symbol (e.g., TP53)
        protein_id: UniProt protein ID (e.g., P04637)
        protein_name: Protein name
        species: Species taxonomy ID or name (default: 9606 for human)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Protein information from UniProt
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_uniprot_lookup(gene_symbol="TP53", species="9606")
        >>> print(result['result']['primaryAccession'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if species is None:
        species = config["default_species"]

    # Validate inputs
    if not gene_symbol and not protein_id and not protein_name:
        raise ValueError("At least one of gene_symbol, protein_id, or protein_name must be provided")

    # Run UniProt lookup
    result = get_uniprot_protein_info(
        protein_id=protein_id,
        protein_name=protein_name,
        gene_symbol=gene_symbol,
        species=species,
        include_references=config.get("include_references", False),
        config=config
    )

    if "error" in result:
        raise RuntimeError(f"UniProt lookup failed: {result['error']}")

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "result": result,
            "metadata": {
                "gene_symbol": gene_symbol,
                "protein_id": protein_id,
                "protein_name": protein_name,
                "species": species,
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
            "protein_id": protein_id,
            "protein_name": protein_name,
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
        "--protein-id",
        help="UniProt protein ID (e.g., P04637 for TP53)"
    )
    input_group.add_argument(
        "--protein-name",
        help="Protein name to search for"
    )
    input_group.add_argument(
        "--gene-symbol",
        help="Gene symbol to search for (e.g., TP53)"
    )
    input_group.add_argument(
        "--gene-file",
        help="File with one gene symbol per line (batch mode)"
    )
    input_group.add_argument(
        "--protein-id-file",
        help="File with one UniProt protein ID per line (batch mode)"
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
        "--include-references",
        action="store_true",
        help="Include references in output (makes response larger)"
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
        "include_references": args.include_references,
        "timeout": args.timeout
    }

    # Batch mode: one identifier per line from --gene-file / --protein-id-file
    batch_file = args.gene_file or args.protein_id_file
    if batch_file:
        by_gene = bool(args.gene_file)
        id_label = "gene symbol" if by_gene else "protein ID"
        id_key = "gene_symbol" if by_gene else "protein_id"
        file_key = "gene_file" if by_gene else "protein_id_file"

        try:
            identifiers = [
                line.strip()
                for line in Path(batch_file).read_text().splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
        except OSError as e:
            print(f"❌ Error: cannot read --{'gene-file' if by_gene else 'protein-id-file'}: {e}", file=sys.stderr)
            sys.exit(1)

        if not identifiers:
            print(f"❌ Error: {batch_file} contains no {id_label}s", file=sys.stderr)
            sys.exit(1)

        results = {}
        for identifier in identifiers:
            try:
                r = run_uniprot_lookup(
                    species=args.species,
                    output_file=None,
                    config=config,
                    **{id_key: identifier},
                    **cli_config
                )
                results[identifier] = r["result"]
            except Exception as e:
                results[identifier] = {"error": str(e)}

        output_data = {
            "results": results,
            "metadata": {
                file_key: batch_file,
                "count": len(identifiers),
                "species": args.species,
                "timestamp": __import__('datetime').datetime.now().isoformat(),
                "config": config
            }
        }

        output_path = None
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(output_data, f, indent=2)

        succeeded = sum(1 for v in results.values() if "error" not in v)
        print(f"✅ Success: UniProt batch lookup completed ({succeeded}/{len(identifiers)} succeeded)")
        if output_path:
            print(f"📄 Output saved: {output_path}")
        if succeeded == 0:
            print(f"❌ Error: every {id_label} lookup failed", file=sys.stderr)
            sys.exit(1)
        return output_data

    try:
        # Run
        result = run_uniprot_lookup(
            gene_symbol=args.gene_symbol,
            protein_id=args.protein_id,
            protein_name=args.protein_name,
            species=args.species,
            output_file=args.output,
            config=config,
            **cli_config
        )

        print(f"✅ Success: UniProt lookup completed")
        if result.get('output_file'):
            print(f"📄 Output saved: {result['output_file']}")

        # Print key result info
        protein_info = result['result']
        if 'primaryAccession' in protein_info:
            print(f"🧬 Protein ID: {protein_info['primaryAccession']}")
        if 'proteinDescription' in protein_info:
            description = protein_info['proteinDescription'].get('recommendedName', {}).get('fullName', {})
            if description:
                print(f"📋 Description: {description.get('value', 'N/A')}")

        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
