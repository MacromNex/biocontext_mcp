#!/usr/bin/env python3
"""
Use Case 2: AlphaFold Protein Structure Lookup (Fixed Version)
=============================================================

Description:
Retrieve AlphaFold protein structure predictions from the AlphaFold database
using UniProt IDs or protein symbols with confidence scores and download URLs.

Usage:
    python patches/use_case_2_alphafold_structure_lookup_fixed.py --uniprot-id P04637
    python patches/use_case_2_alphafold_structure_lookup_fixed.py --protein-symbol TP53 --species 9606

Example with sample data:
    python patches/use_case_2_alphafold_structure_lookup_fixed.py --uniprot-id P62258 --output results/p62258_alphafold.json
"""

import argparse
import json
import sys
import os
import re
from typing import Optional
import requests
from datetime import datetime


def get_uniprot_id_by_protein_symbol(protein_symbol: str, species: str = "9606") -> Optional[str]:
    """Retrieve UniProt accession ID from protein name and species. Returns the primary accession or None if not found."""
    url = f"https://rest.uniprot.org/uniprotkb/search?query=gene:{protein_symbol}+AND+organism_id:{species}&format=json"

    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()

        if data["results"]:
            return data["results"][0]["primaryAccession"]
    except Exception as e:
        print(f"Warning: Failed to get UniProt ID for {protein_symbol}: {e}", file=sys.stderr)

    return None


def get_alphafold_info_by_uniprot_id(uniprot_id: str) -> dict:
    """Query AlphaFold database for protein structure data."""
    # Ensure the UniProt ID is in uppercase
    uniprot_id = uniprot_id.upper()

    # Validate the UniProt ID format
    if not re.match(r"^[A-Z0-9]{6}$", uniprot_id):
        return {"error": "Invalid UniProt ID format"}

    # Construct the URL for AlphaFold database query
    url = f"https://alphafold.ebi.ac.uk/api/prediction/{uniprot_id}"

    try:
        # Make the request and get the response
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"Failed to fetch AlphaFold info: {e!s}"}


def get_alphafold_info_by_protein_symbol(protein_symbol: str, species: str = "9606") -> dict:
    """Query AlphaFold database using protein name. First converts protein symbol to UniProt ID, then fetches structure predictions."""
    # Get the UniProt Id from the protein_symbol
    try:
        uniprot_id = get_uniprot_id_by_protein_symbol(protein_symbol, species)

        if uniprot_id:
            result = get_alphafold_info_by_uniprot_id(uniprot_id)
            if isinstance(result, dict) and "error" in result:
                return {"error": result["error"]}
            elif isinstance(result, list) and len(result) > 0:
                # If result is a list, return the first item
                return result[0]
            elif isinstance(result, dict):
                # If result is a dict, return it directly
                return result
            else:
                return {"error": "Unexpected result format from AlphaFold query"}
        else:
            return {"error": "No results found for the given protein name"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Failed to fetch AlphaFold info: {e!s}"}


def download_structure_file(url: str, output_path: str) -> bool:
    """Download structure file from URL."""
    try:
        response = requests.get(url)
        response.raise_for_status()

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'wb') as f:
            f.write(response.content)
        return True
    except Exception as e:
        print(f"Warning: Failed to download {url}: {e}", file=sys.stderr)
        return False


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
        help="UniProt protein ID (e.g., P04637 for TP53)"
    )
    input_group.add_argument(
        "--protein-symbol",
        help="Protein/gene symbol to search for (e.g., TP53)"
    )

    # Additional options
    parser.add_argument(
        "--species", "-s",
        default="9606",  # Human
        help="Species taxonomy ID (default: 9606 for Homo sapiens)"
    )
    parser.add_argument(
        "--download-structures", "-d",
        action="store_true",
        help="Download structure files (PDB and CIF formats)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )
    parser.add_argument(
        "--structures-dir",
        help="Directory to save downloaded structure files (default: structures/)"
    )

    args = parser.parse_args()

    try:
        # Call the AlphaFold API function
        print("Querying AlphaFold database...", file=sys.stderr)

        if args.uniprot_id:
            result = get_alphafold_info_by_uniprot_id(args.uniprot_id)
            query_type = "uniprot_id"
            query_value = args.uniprot_id
        else:
            result = get_alphafold_info_by_protein_symbol(args.protein_symbol, args.species)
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

        # Download structures if requested
        downloaded_files = {}
        if args.download_structures and isinstance(result, dict):
            structures_dir = args.structures_dir or "structures"

            for file_type in ["pdbUrl", "cifUrl"]:
                if file_type in result:
                    url = result[file_type]
                    extension = "pdb" if "pdb" in file_type.lower() else "cif"
                    filename = f"{result.get('uniprotAccession', 'unknown')}_{result.get('entryId', 'unknown')}.{extension}"
                    file_path = os.path.join(structures_dir, filename)

                    if download_structure_file(url, file_path):
                        downloaded_files[file_type] = file_path
                        print(f"Downloaded {file_type}: {file_path}", file=sys.stderr)

        # Add metadata
        metadata = {
            "query_type": query_type,
            "query_value": query_value,
            "species": args.species if args.protein_symbol else None,
            "download_structures": args.download_structures,
            "downloaded_files": downloaded_files,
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

        # Print summary
        if isinstance(result, dict):
            print(f"Successfully retrieved AlphaFold prediction for {query_type}: {query_value}", file=sys.stderr)
            if "uniprotAccession" in result:
                print(f"UniProt ID: {result['uniprotAccession']}", file=sys.stderr)
            if "entryId" in result:
                print(f"Entry ID: {result['entryId']}", file=sys.stderr)
            if "latestVersion" in result:
                print(f"Latest Version: {result['latestVersion']}", file=sys.stderr)

    except Exception as e:
        print(f"Error executing AlphaFold lookup: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()