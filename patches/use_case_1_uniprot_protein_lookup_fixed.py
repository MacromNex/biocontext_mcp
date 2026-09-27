#!/usr/bin/env python3
"""
Use Case 1: UniProt Protein Information Lookup (Fixed Version)
=============================================================

Description:
Retrieve protein information from UniProt database using various identifiers
(protein ID, name, gene symbol) with comprehensive protein details.

Usage:
    python patches/use_case_1_uniprot_protein_lookup_fixed.py --gene-symbol TP53 --species 9606
    python patches/use_case_1_uniprot_protein_lookup_fixed.py --protein-id P04637
    python patches/use_case_1_uniprot_protein_lookup_fixed.py --protein-name "Tumor protein P53"

Example with sample data:
    python patches/use_case_1_uniprot_protein_lookup_fixed.py --gene-symbol BRCA1 --species 9606 --output results/brca1_uniprot.json
"""

import argparse
import json
import sys
import os
from typing import Optional
import requests
from datetime import datetime

def get_uniprot_protein_info(
    protein_id: Optional[str] = None,
    protein_name: Optional[str] = None,
    gene_symbol: Optional[str] = None,
    species: Optional[str] = None,
    include_references: bool = False,
) -> dict:
    """Retrieve protein information from UniProt database. Provide at least one of protein_id, protein_name, or gene_symbol.

    Returns:
        dict: Protein information with accession, proteinDescription, genes, organism, sequence, functions, keywords, references or error message.
    """
    base_url = "https://rest.uniprot.org/uniprotkb/search"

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
        "format": "json",
    }

    try:
        response = requests.get(base_url, params=params)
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


def main():
    parser = argparse.ArgumentParser(
        description="Lookup protein information from UniProt database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--protein-id",
        help="UniProt protein ID (e.g., P04637 for TP53)"
    )
    input_group.add_argument(
        "--protein-name",
        help="Protein name to search for (e.g., 'tumor protein p53')"
    )
    input_group.add_argument(
        "--gene-symbol",
        help="Gene symbol to search for (e.g., TP53)"
    )

    # Additional options
    parser.add_argument(
        "--species", "-s",
        default="9606",  # Human
        help="Species taxonomy ID (default: 9606 for Homo sapiens) or name"
    )
    parser.add_argument(
        "--include-references", "-r",
        action="store_true",
        help="Include references and cross-references in output"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )

    args = parser.parse_args()

    try:
        # Call the UniProt API function
        print("Querying UniProt database...", file=sys.stderr)

        result = get_uniprot_protein_info(
            protein_id=args.protein_id,
            protein_name=args.protein_name,
            gene_symbol=args.gene_symbol,
            species=args.species,
            include_references=args.include_references
        )

        # Check for errors
        if isinstance(result, dict) and "error" in result:
            print(f"Error: {result['error']}", file=sys.stderr)
            sys.exit(1)

        # Process results
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except json.JSONDecodeError:
                print(f"Error: Invalid JSON response from UniProt API", file=sys.stderr)
                sys.exit(1)

        # Add metadata
        metadata = {
            "query_type": "protein_id" if args.protein_id else ("protein_name" if args.protein_name else "gene_symbol"),
            "query_value": args.protein_id or args.protein_name or args.gene_symbol,
            "species": args.species,
            "include_references": args.include_references,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        output_data = {
            "metadata": metadata,
            "results": result
        }

        # Output results
        if args.output:
            os.makedirs(os.path.dirname(args.output), exist_ok=True)
            with open(args.output, 'w') as f:
                json.dump(output_data, f, indent=2)
            print(f"Results saved to: {args.output}", file=sys.stderr)
        else:
            print(json.dumps(output_data, indent=2))

        print(f"Successfully retrieved information for {metadata['query_type']}: {metadata['query_value']}", file=sys.stderr)

    except Exception as e:
        print(f"Error executing UniProt lookup: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()