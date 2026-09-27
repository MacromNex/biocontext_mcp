#!/usr/bin/env python3
"""
Use Case 6: Ensembl Gene ID Lookup
=================================

Description:
Convert gene symbols to Ensembl gene identifiers using the Ensembl REST API.
Ensembl provides comprehensive genomic information including gene locations,
transcripts, and cross-references.

Usage:
    python examples/use_case_6_ensembl_gene_lookup.py --gene-symbol TP53
    python examples/use_case_6_ensembl_gene_lookup.py --gene-symbol BRCA1 --output examples/data/brca1_ensembl.json

Example batch lookup:
    python examples/use_case_6_ensembl_gene_lookup.py --gene-symbols TP53,BRCA1,EGFR,MYC --output examples/data/gene_batch_ensembl.json
"""

import argparse
import json
import sys
import os
from datetime import datetime

# Add the patch functions to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'patches'))

try:
    from fix_use_case_functions import get_ensembl_id_from_gene_symbol
except ImportError as e:
    print(f"Import error: {e}")
    print("This script requires the patch functions to be available.")
    print("Please ensure the patches directory is accessible.")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Convert gene symbols to Ensembl gene identifiers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--gene-symbol",
        help="Single gene symbol (e.g., TP53, BRCA1)"
    )
    input_group.add_argument(
        "--gene-symbols",
        help="Comma-separated list of gene symbols (e.g., TP53,BRCA1,EGFR)"
    )
    input_group.add_argument(
        "--gene-file",
        help="File containing gene symbols (one per line)"
    )

    # Additional parameters
    parser.add_argument(
        "--species",
        default="homo_sapiens",
        help="Species name (default: homo_sapiens)"
    )

    # Output parameters
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )
    parser.add_argument(
        "--format",
        choices=["json", "tsv", "csv"],
        default="json",
        help="Output format (default: json)"
    )
    parser.add_argument(
        "--include-failed",
        action="store_true",
        help="Include failed lookups in output"
    )

    args = parser.parse_args()

    try:
        # Prepare gene symbol list
        gene_symbols = []

        if args.gene_symbol:
            gene_symbols = [args.gene_symbol.strip()]
        elif args.gene_symbols:
            gene_symbols = [symbol.strip() for symbol in args.gene_symbols.split(',')]
        elif args.gene_file:
            if not os.path.exists(args.gene_file):
                print(f"Error: Gene file not found: {args.gene_file}", file=sys.stderr)
                sys.exit(1)
            with open(args.gene_file, 'r') as f:
                gene_symbols = [line.strip() for line in f if line.strip()]

        if not gene_symbols:
            print("Error: No gene symbols provided", file=sys.stderr)
            sys.exit(1)

        print(f"Looking up {len(gene_symbols)} gene symbol(s) in Ensembl...", file=sys.stderr)

        # Process each gene symbol
        results = []
        successful_lookups = 0
        failed_lookups = 0

        for gene_symbol in gene_symbols:
            print(f"Processing: {gene_symbol}", file=sys.stderr)

            try:
                ensembl_result = get_ensembl_id_from_gene_symbol(
                    gene_symbol=gene_symbol,
                    species=args.species
                )

                # Check for errors
                if isinstance(ensembl_result, dict) and "error" in ensembl_result:
                    result_entry = {
                        "gene_symbol": gene_symbol,
                        "ensembl_id": None,
                        "status": "failed",
                        "error": ensembl_result["error"]
                    }
                    failed_lookups += 1
                else:
                    result_entry = {
                        "gene_symbol": gene_symbol,
                        "ensembl_id": ensembl_result,
                        "status": "success",
                        "species": args.species
                    }
                    successful_lookups += 1

                # Include failed lookups only if requested
                if result_entry["status"] == "success" or args.include_failed:
                    results.append(result_entry)

            except Exception as e:
                error_entry = {
                    "gene_symbol": gene_symbol,
                    "ensembl_id": None,
                    "status": "error",
                    "error": str(e)
                }
                failed_lookups += 1

                if args.include_failed:
                    results.append(error_entry)

                print(f"Error processing {gene_symbol}: {e}", file=sys.stderr)

        # Add summary metadata
        metadata = {
            "total_genes": len(gene_symbols),
            "successful_lookups": successful_lookups,
            "failed_lookups": failed_lookups,
            "species": args.species,
            "include_failed": args.include_failed,
            "input_type": "single" if args.gene_symbol else ("list" if args.gene_symbols else "file"),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        # Prepare output data
        if args.format == "json":
            output_data = {
                "metadata": metadata,
                "results": results
            }
            output_content = json.dumps(output_data, indent=2)

        elif args.format == "tsv":
            # TSV format
            lines = ["gene_symbol\tensembl_id\tstatus\tspecies\terror"]
            for result in results:
                line = f"{result['gene_symbol']}\t{result.get('ensembl_id', '')}\t{result['status']}\t{result.get('species', '')}\t{result.get('error', '')}"
                lines.append(line)
            output_content = "\n".join(lines)

        elif args.format == "csv":
            # CSV format
            import csv
            import io
            output_buffer = io.StringIO()
            writer = csv.DictWriter(output_buffer, fieldnames=['gene_symbol', 'ensembl_id', 'status', 'species', 'error'])
            writer.writeheader()
            for result in results:
                writer.writerow({
                    'gene_symbol': result['gene_symbol'],
                    'ensembl_id': result.get('ensembl_id', ''),
                    'status': result['status'],
                    'species': result.get('species', ''),
                    'error': result.get('error', '')
                })
            output_content = output_buffer.getvalue()

        # Output results
        if args.output:
            os.makedirs(os.path.dirname(args.output), exist_ok=True)
            with open(args.output, 'w') as f:
                f.write(output_content)
            print(f"Results saved to: {args.output}", file=sys.stderr)
        else:
            print(output_content)

        # Print summary to stderr
        print(f"Summary: {successful_lookups} successful, {failed_lookups} failed", file=sys.stderr)

        if successful_lookups > 0:
            print("Example successful lookups:", file=sys.stderr)
            success_examples = [r for r in results if r['status'] == 'success'][:3]
            for example in success_examples:
                print(f"  {example['gene_symbol']} → {example['ensembl_id']}", file=sys.stderr)

        if failed_lookups > 0 and args.include_failed:
            print("Failed lookups included in output", file=sys.stderr)

    except Exception as e:
        print(f"Error executing Ensembl lookup: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()