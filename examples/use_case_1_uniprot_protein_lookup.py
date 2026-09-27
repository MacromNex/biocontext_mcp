#!/usr/bin/env python3
"""
Use Case 1: UniProt Protein Information Lookup
==============================================

Description:
Retrieve protein information from UniProt database using various identifiers
(protein ID, name, gene symbol) with comprehensive protein details.

Usage:
    python examples/use_case_1_uniprot_protein_lookup.py --gene-symbol P53 --species 9606
    python examples/use_case_1_uniprot_protein_lookup.py --protein-id P04637
    python examples/use_case_1_uniprot_protein_lookup.py --protein-name "Tumor protein P53"

Example with sample data:
    python examples/use_case_1_uniprot_protein_lookup.py --gene-symbol BRCA1 --species 9606 --output examples/data/brca1_uniprot.json
"""

import argparse
import json
import sys
import os
from datetime import datetime

# Add the patch functions to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'patches'))

try:
    from fix_use_case_functions import get_uniprot_protein_info
except ImportError as e:
    print(f"Import error: {e}")
    print("This script requires the patch functions to be available.")
    print("Please ensure the patches directory is accessible.")
    sys.exit(1)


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
        help="Protein name (e.g., 'Tumor protein P53')"
    )
    input_group.add_argument(
        "--gene-symbol",
        help="Gene symbol (e.g., TP53, BRCA1)"
    )

    # Additional parameters
    parser.add_argument(
        "--species",
        default="9606",
        help="Species taxonomy ID (default: 9606 for human)"
    )
    parser.add_argument(
        "--include-references",
        action="store_true",
        help="Include reference citations in output"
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

        # Print summary to stderr
        if isinstance(result, list) and len(result) > 0:
            entry = result[0]
            print(f"Found protein: {entry.get('primaryAccession', 'Unknown')}", file=sys.stderr)
            if 'genes' in entry and len(entry['genes']) > 0:
                gene_names = [g.get('geneName', {}).get('value', 'Unknown') for g in entry['genes']]
                print(f"Gene names: {', '.join(gene_names)}", file=sys.stderr)
            if 'organism' in entry:
                organism = entry['organism'].get('scientificName', 'Unknown')
                print(f"Organism: {organism}", file=sys.stderr)

    except Exception as e:
        print(f"Error executing UniProt lookup: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()