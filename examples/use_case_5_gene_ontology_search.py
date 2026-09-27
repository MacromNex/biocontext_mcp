#!/usr/bin/env python3
"""
Use Case 5: Gene Ontology Search using OLS (Ontology Lookup Service)
===================================================================

Description:
Search and analyze Gene Ontology (GO) terms, disease ontologies, and other biological
ontologies using EMBL-EBI's Ontology Lookup Service. Find GO terms for genes,
explore ontology hierarchies, and search across multiple ontology systems.

Usage:
    python examples/use_case_5_gene_ontology_search.py --gene-name TP53
    python examples/use_case_5_gene_ontology_search.py --search-term "DNA repair"
    python examples/use_case_5_gene_ontology_search.py --disease-name "breast cancer"

Example comprehensive searches:
    python examples/use_case_5_gene_ontology_search.py --gene-name BRCA1 --comprehensive --output examples/data/brca1_ontology.json
"""

import argparse
import json
import sys
import os
from datetime import datetime

# Add the patch functions to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'patches'))

try:
    from fix_use_case_functions import (
        get_go_terms_by_gene, search_ontology_terms, get_available_ontologies,
        get_term_details, get_term_hierarchical_children, get_efo_id_by_disease_name,
        get_cell_ontology_terms
    )
except ImportError as e:
    print(f"Import error: {e}")
    print("This script requires the patch functions to be available.")
    print("Please ensure the patches directory is accessible.")
    sys.exit(1)


def get_chebi_terms_by_chemical(chemical_name: str, size: int = 10) -> dict:
    """Get ChEBI terms by chemical name."""
    from fix_use_case_functions import search_ontology_terms
    return search_ontology_terms("chebi", chemical_name, size)


def main():
    parser = argparse.ArgumentParser(
        description="Search Gene Ontology and other biological ontologies using OLS",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Search criteria (mutually exclusive primary searches)
    search_group = parser.add_mutually_exclusive_group()
    search_group.add_argument(
        "--gene-name",
        help="Gene name to find associated GO terms (e.g., TP53, BRCA1)"
    )
    search_group.add_argument(
        "--search-term",
        help="General search term across ontologies (e.g., 'DNA repair', 'apoptosis')"
    )
    search_group.add_argument(
        "--disease-name",
        help="Disease name to find EFO (Experimental Factor Ontology) ID"
    )
    search_group.add_argument(
        "--chemical-name",
        help="Chemical compound name to find ChEBI terms"
    )
    search_group.add_argument(
        "--cell-type",
        help="Cell type to search in Cell Ontology"
    )

    # Specific term analysis
    parser.add_argument(
        "--term-id",
        help="Specific ontology term ID for detailed analysis (e.g., GO:0006915)"
    )
    parser.add_argument(
        "--ontology",
        help="Specific ontology to search in (e.g., go, efo, chebi, cl)"
    )

    # Search parameters
    parser.add_argument(
        "--size",
        type=int,
        default=20,
        help="Number of results to return (default: 20)"
    )
    parser.add_argument(
        "--exact-match",
        action="store_true",
        help="Require exact match for search terms"
    )

    # Analysis options
    parser.add_argument(
        "--comprehensive",
        action="store_true",
        help="Perform comprehensive ontology analysis including hierarchies"
    )
    parser.add_argument(
        "--show-hierarchies",
        action="store_true",
        help="Include term hierarchical relationships"
    )
    parser.add_argument(
        "--list-ontologies",
        action="store_true",
        help="List all available ontologies and exit"
    )

    # Output parameters
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )

    args = parser.parse_args()

    # Handle list ontologies option
    if args.list_ontologies:
        try:
            print("Fetching available ontologies...", file=sys.stderr)
            ontologies = get_available_ontologies()
            print(json.dumps(ontologies, indent=2))
            return
        except Exception as e:
            print(f"Error fetching ontologies: {e}", file=sys.stderr)
            sys.exit(1)

    if not any([args.gene_name, args.search_term, args.disease_name, args.chemical_name,
               args.cell_type, args.term_id]):
        parser.error("At least one search criterion must be provided")

    try:
        results = {}

        # Gene-based GO term search
        if args.gene_name:
            print(f"Searching GO terms for gene: {args.gene_name}", file=sys.stderr)
            go_results = get_go_terms_by_gene(
                gene_name=args.gene_name,
                size=args.size,
                exact_match=args.exact_match
            )
            results['go_terms'] = go_results

            if args.comprehensive and isinstance(go_results, dict) and 'terms' in go_results:
                # Get detailed info for each GO term
                term_details = []
                for term in go_results['terms'][:5]:  # Limit to first 5 for comprehensive analysis
                    if 'id' in term:
                        print(f"Getting details for term: {term['id']}", file=sys.stderr)
                        details = get_term_details(term_id=term['id'])
                        term_details.append(details)
                results['term_details'] = term_details

        # General ontology search
        if args.search_term:
            print(f"Searching ontologies for term: {args.search_term}", file=sys.stderr)
            search_results = search_ontology_terms(
                search_term=args.search_term,
                ontology=args.ontology,
                size=args.size,
                exact_match=args.exact_match
            )
            results['ontology_search'] = search_results

        # Disease name to EFO ID
        if args.disease_name:
            print(f"Searching EFO ID for disease: {args.disease_name}", file=sys.stderr)
            efo_results = get_efo_id_by_disease_name(disease_name=args.disease_name)
            results['efo_search'] = efo_results

        # Chemical compound search
        if args.chemical_name:
            print(f"Searching ChEBI terms for chemical: {args.chemical_name}", file=sys.stderr)
            chebi_results = get_chebi_terms_by_chemical(chemical_name=args.chemical_name)
            results['chebi_search'] = chebi_results

        # Cell type search
        if args.cell_type:
            print(f"Searching Cell Ontology for: {args.cell_type}", file=sys.stderr)
            cell_results = get_cell_ontology_terms(cell_type=args.cell_type)
            results['cell_ontology_search'] = cell_results

        # Specific term analysis
        if args.term_id:
            print(f"Getting details for term: {args.term_id}", file=sys.stderr)
            term_details = get_term_details(term_id=args.term_id)
            results['term_details'] = term_details

            if args.show_hierarchies or args.comprehensive:
                print(f"Getting hierarchical relationships for: {args.term_id}", file=sys.stderr)
                hierarchy = get_term_hierarchical_children(term_id=args.term_id)
                results['term_hierarchy'] = hierarchy

        # Check for errors in any result
        for key, result in results.items():
            if isinstance(result, dict) and "error" in result:
                print(f"Error in {key}: {result['error']}", file=sys.stderr)

        # Add metadata
        metadata = {
            "gene_name": args.gene_name,
            "search_term": args.search_term,
            "disease_name": args.disease_name,
            "chemical_name": args.chemical_name,
            "cell_type": args.cell_type,
            "term_id": args.term_id,
            "ontology": args.ontology,
            "size": args.size,
            "exact_match": args.exact_match,
            "comprehensive": args.comprehensive,
            "show_hierarchies": args.show_hierarchies,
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
        total_terms = 0
        for search_key, search_result in results.items():
            if isinstance(search_result, dict):
                if 'terms' in search_result:
                    term_count = len(search_result['terms'])
                    total_terms += term_count
                    print(f"{search_key}: {term_count} terms found", file=sys.stderr)
                elif 'results' in search_result:
                    result_count = len(search_result['results'])
                    total_terms += result_count
                    print(f"{search_key}: {result_count} results found", file=sys.stderr)
                elif search_key == 'term_details' and isinstance(search_result, list):
                    print(f"{search_key}: {len(search_result)} detailed terms analyzed", file=sys.stderr)

        print(f"Total terms/results found: {total_terms}", file=sys.stderr)

        # Show some example terms
        if args.gene_name and 'go_terms' in results and isinstance(results['go_terms'], dict):
            go_data = results['go_terms']
            if 'terms' in go_data and len(go_data['terms']) > 0:
                print("Example GO terms found:", file=sys.stderr)
                for term in go_data['terms'][:3]:  # Show first 3
                    term_id = term.get('id', 'Unknown')
                    term_label = term.get('label', 'Unknown')
                    term_type = term.get('type', 'Unknown')
                    print(f"  {term_id}: {term_label} ({term_type})", file=sys.stderr)

    except Exception as e:
        print(f"Error executing ontology search: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()