#!/usr/bin/env python3
"""
Use Case 3: KEGG Pathways Analysis
=================================

Description:
Analyze gene pathways and interactions using KEGG database. Convert gene symbols
to KEGG IDs and query pathway information, gene sequences, and related data.

Usage:
    python examples/use_case_3_kegg_pathways_analysis.py --gene-symbol TP53 --organism hsa
    python examples/use_case_3_kegg_pathways_analysis.py --kegg-id hsa:7157 --operation LIST --database pathway

Example pathway analysis:
    python examples/use_case_3_kegg_pathways_analysis.py --gene-symbol BRCA1 --organism hsa --output examples/data/brca1_kegg_pathways.json

Note: KEGG tools require DEVELOPMENT mode or MCP_INCLUDE_KEGG=true due to licensing.
"""

import argparse
import json
import sys
import os
from datetime import datetime

# Add the patch functions to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'patches'))

try:
    from fix_use_case_functions import get_kegg_id_by_gene_symbol, query_kegg, KeggOperation, KeggDatabase, KeggQueryOption
except ImportError as e:
    print(f"Import error: {e}")
    print("This script requires the patch functions to be available.")
    print("Please ensure the patches directory is accessible.")
    print("Note: KEGG tools may require DEVELOPMENT mode or MCP_INCLUDE_KEGG=true")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Analyze gene pathways using KEGG database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options
    parser.add_argument(
        "--gene-symbol",
        help="Gene symbol (e.g., TP53, BRCA1)"
    )
    parser.add_argument(
        "--kegg-id",
        help="KEGG gene ID (e.g., hsa:7157)"
    )
    parser.add_argument(
        "--organism",
        default="hsa",
        help="KEGG organism code (default: hsa for human)"
    )

    # KEGG query parameters
    parser.add_argument(
        "--operation",
        type=str,
        choices=['INFO', 'LIST', 'FIND', 'GET', 'CONV', 'LINK', 'DDI'],
        default="GET",
        help="KEGG operation type (default: GET)"
    )
    parser.add_argument(
        "--database",
        type=str,
        choices=['pathway', 'compound', 'genes', 'drug', 'disease', 'reaction', 'enzyme', 'glycan', 'rclass', 'ko', 'genome', 'module', 'brite'],
        default="pathway",
        help="KEGG database (default: pathway)"
    )
    parser.add_argument(
        "--option",
        type=str,
        choices=['aaseq', 'ntseq', 'mol', 'kcf', 'image', 'formula', 'exact_mass', 'mol_weight'],
        help="Query option for specific data types"
    )

    # Output parameters
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )
    parser.add_argument(
        "--comprehensive-analysis",
        action="store_true",
        help="Perform comprehensive pathway analysis (gene info + pathways + sequences)"
    )

    args = parser.parse_args()

    if not args.gene_symbol and not args.kegg_id:
        parser.error("Either --gene-symbol or --kegg-id must be provided")

    try:
        results = {}

        # Step 1: Get KEGG ID if gene symbol provided
        if args.gene_symbol:
            print(f"Converting gene symbol {args.gene_symbol} to KEGG ID...", file=sys.stderr)
            kegg_id_result = get_kegg_id_by_gene_symbol(
                gene_symbol=args.gene_symbol,
                organism_code=args.organism
            )

            if isinstance(kegg_id_result, dict) and "error" in kegg_id_result:
                print(f"Error getting KEGG ID: {kegg_id_result['error']}", file=sys.stderr)
                sys.exit(1)

            results['gene_symbol'] = args.gene_symbol
            results['kegg_id_lookup'] = kegg_id_result

            # Extract KEGG ID for further queries
            if isinstance(kegg_id_result, str):
                kegg_id = kegg_id_result.strip()
            else:
                kegg_id = args.kegg_id
        else:
            kegg_id = args.kegg_id

        # Step 2: Query KEGG database
        if kegg_id:
            print(f"Querying KEGG database for {kegg_id}...", file=sys.stderr)

            if args.comprehensive_analysis:
                # Comprehensive analysis: get gene info, pathways, and sequences
                analyses = [
                    ("gene_info", KeggOperation.GET, KeggDatabase.GENES, None, kegg_id),
                    ("pathways", KeggOperation.LINK, KeggDatabase.PATHWAY, None, kegg_id),
                    ("aa_sequence", KeggOperation.GET, KeggDatabase.GENES, KeggQueryOption.AASEQ, kegg_id),
                    ("nt_sequence", KeggOperation.GET, KeggDatabase.GENES, KeggQueryOption.NTSEQ, kegg_id),
                ]

                for analysis_name, operation, database, option, entries in analyses:
                    print(f"Running {analysis_name} analysis...", file=sys.stderr)
                    try:
                        result = query_kegg(
                            operation=operation,
                            database=database,
                            option=option,
                            entries=entries
                        )
                        results[analysis_name] = result
                    except Exception as e:
                        print(f"Warning: {analysis_name} analysis failed: {e}", file=sys.stderr)
                        results[analysis_name] = {"error": str(e)}

            else:
                # Single query as specified
                result = query_kegg(
                    operation=KeggOperation(args.operation),
                    database=KeggDatabase(args.database) if args.database else None,
                    option=KeggQueryOption(args.option) if args.option else None,
                    entries=kegg_id
                )
                results['kegg_query'] = result

        # Add metadata
        metadata = {
            "gene_symbol": args.gene_symbol,
            "kegg_id": kegg_id,
            "organism": args.organism,
            "operation": args.operation,
            "database": args.database,
            "option": args.option,
            "comprehensive_analysis": args.comprehensive_analysis,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        output_data = {
            "metadata": metadata,
            "results": results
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
        if args.gene_symbol and 'kegg_id_lookup' in results:
            print(f"KEGG ID: {results['kegg_id_lookup']}", file=sys.stderr)

        if args.comprehensive_analysis:
            if 'pathways' in results and not isinstance(results['pathways'], dict):
                pathway_count = len(str(results['pathways']).split('\n')) if results['pathways'] else 0
                print(f"Found {pathway_count} pathway associations", file=sys.stderr)

            if 'aa_sequence' in results and results['aa_sequence']:
                aa_length = len(str(results['aa_sequence']).replace('>', '').replace('\n', ''))
                print(f"Amino acid sequence length: {aa_length}", file=sys.stderr)

    except Exception as e:
        print(f"Error executing KEGG analysis: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()