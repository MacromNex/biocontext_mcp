#!/usr/bin/env python3
"""
Use Case 2: AlphaFold Protein Structure Lookup
=============================================

Description:
Retrieve AlphaFold protein structure predictions from the AlphaFold database
using UniProt IDs or protein symbols with confidence scores and download URLs.

Usage:
    python examples/use_case_2_alphafold_structure_lookup.py --uniprot-id P04637
    python examples/use_case_2_alphafold_structure_lookup.py --protein-symbol TP53 --species 9606

Example with sample data:
    python examples/use_case_2_alphafold_structure_lookup.py --uniprot-id P62258 --output examples/data/p62258_alphafold.json
"""

import argparse
import json
import sys
import os
from datetime import datetime

# Add the patch functions to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'patches'))

try:
    from fix_use_case_functions import get_alphafold_info_by_uniprot_id, get_alphafold_info_by_protein_symbol
except ImportError as e:
    print(f"Import error: {e}")
    print("This script requires the patch functions to be available.")
    print("Please ensure the patches directory is accessible.")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Lookup protein structure predictions from AlphaFold database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--uniprot-id",
        help="UniProt ID (6-character format, e.g., P04637, P62258)"
    )
    input_group.add_argument(
        "--protein-symbol",
        help="Protein symbol (e.g., TP53, BRCA1)"
    )

    # Additional parameters
    parser.add_argument(
        "--species",
        default="9606",
        help="Species taxonomy ID (default: 9606 for human, required with --protein-symbol)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )
    parser.add_argument(
        "--download-structures",
        action="store_true",
        help="Download structure files to examples/data/ directory"
    )

    args = parser.parse_args()

    try:
        # Call the appropriate AlphaFold API function
        print("Querying AlphaFold database...", file=sys.stderr)

        if args.uniprot_id:
            result = get_alphafold_info_by_uniprot_id(args.uniprot_id)
            query_type = "uniprot_id"
            query_value = args.uniprot_id
        else:
            result = get_alphafold_info_by_protein_symbol(
                protein_symbol=args.protein_symbol,
                species=args.species
            )
            query_type = "protein_symbol"
            query_value = args.protein_symbol

        # Check for errors
        if isinstance(result, dict) and "error" in result:
            print(f"Error: {result['error']}", file=sys.stderr)
            sys.exit(1)

        # Process results
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except json.JSONDecodeError:
                print(f"Error: Invalid JSON response from AlphaFold API", file=sys.stderr)
                sys.exit(1)

        # Add metadata
        metadata = {
            "query_type": query_type,
            "query_value": query_value,
            "species": args.species if args.protein_symbol else None,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        output_data = {
            "metadata": metadata,
            "results": result
        }

        # Download structure files if requested
        if args.download_structures and isinstance(result, list):
            import requests
            os.makedirs("examples/data", exist_ok=True)

            for entry in result:
                uniprot_id = entry.get('uniprotAccession', 'unknown')

                # Download PDB file
                if 'pdbUrl' in entry:
                    pdb_filename = f"examples/data/{uniprot_id}_alphafold.pdb"
                    print(f"Downloading PDB file: {pdb_filename}", file=sys.stderr)
                    response = requests.get(entry['pdbUrl'])
                    if response.status_code == 200:
                        with open(pdb_filename, 'wb') as f:
                            f.write(response.content)
                        print(f"Downloaded: {pdb_filename}", file=sys.stderr)

                # Download CIF file
                if 'cifUrl' in entry:
                    cif_filename = f"examples/data/{uniprot_id}_alphafold.cif"
                    print(f"Downloading CIF file: {cif_filename}", file=sys.stderr)
                    response = requests.get(entry['cifUrl'])
                    if response.status_code == 200:
                        with open(cif_filename, 'wb') as f:
                            f.write(response.content)
                        print(f"Downloaded: {cif_filename}", file=sys.stderr)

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
            for entry in result:
                uniprot_id = entry.get('uniprotAccession', 'Unknown')
                gene_name = entry.get('geneName', 'Unknown')
                confidence_avg = entry.get('confidenceAvgLocalDdt', 'Unknown')
                print(f"Found structure: {uniprot_id} ({gene_name}) - Avg confidence: {confidence_avg}", file=sys.stderr)

                if 'pdbUrl' in entry:
                    print(f"  PDB URL: {entry['pdbUrl']}", file=sys.stderr)
                if 'cifUrl' in entry:
                    print(f"  CIF URL: {entry['cifUrl']}", file=sys.stderr)

    except Exception as e:
        print(f"Error executing AlphaFold lookup: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()