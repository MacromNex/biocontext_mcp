#!/usr/bin/env python3
"""
Use Case 7: Comprehensive Gene Analysis Workflow
===============================================

Description:
Comprehensive multi-database gene analysis workflow combining UniProt, AlphaFold,
KEGG pathways, Gene Ontology, Ensembl, and clinical trials data for a given gene.

This workflow demonstrates how to chain multiple biocontext tools together:
1. Convert gene symbol to various database IDs
2. Retrieve protein information and structure
3. Analyze pathways and ontology terms
4. Search related clinical trials

Usage:
    python examples/use_case_7_comprehensive_gene_analysis.py --gene-symbol TP53
    python examples/use_case_7_comprehensive_gene_analysis.py --gene-symbol BRCA1 --species 9606 --output examples/data/brca1_comprehensive.json

Example comprehensive analysis:
    python examples/use_case_7_comprehensive_gene_analysis.py --gene-symbol EGFR --include-trials --include-structure --output examples/data/egfr_analysis.json
"""

import argparse
import json
import sys
import os
import time
from datetime import datetime

# Add the patch functions to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'patches'))

try:
    from fix_use_case_functions import (
        get_uniprot_protein_info, get_ensembl_id_from_gene_symbol,
        get_alphafold_info_by_protein_symbol, get_go_terms_by_gene,
        get_studies_by_condition, get_kegg_id_by_gene_symbol,
        query_kegg, KeggOperation, KeggDatabase
    )
    KEGG_AVAILABLE = True  # Our patch functions include KEGG

except ImportError as e:
    print(f"Import error: {e}")
    print("This script requires the patch functions to be available.")
    print("Please ensure the patches directory is accessible.")
    sys.exit(1)


def safe_api_call(func, *args, **kwargs):
    """Safely call an API function and handle errors"""
    try:
        result = func(*args, **kwargs)
        if isinstance(result, dict) and "error" in result:
            return {"status": "api_error", "error": result["error"], "data": None}
        return {"status": "success", "error": None, "data": result}
    except Exception as e:
        return {"status": "exception", "error": str(e), "data": None}


def main():
    parser = argparse.ArgumentParser(
        description="Comprehensive gene analysis using multiple biomedical databases",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Required parameters
    parser.add_argument(
        "--gene-symbol",
        required=True,
        help="Gene symbol to analyze (e.g., TP53, BRCA1)"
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
        help="Include KEGG pathway analysis (if available)"
    )
    parser.add_argument(
        "--max-trials",
        type=int,
        default=5,
        help="Maximum number of clinical trials to include (default: 5)"
    )

    # Output parameters
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay between API calls in seconds (default: 1.0)"
    )

    args = parser.parse_args()

    gene_symbol = args.gene_symbol
    analysis_results = {
        "gene_symbol": gene_symbol,
        "species": args.species,
        "analysis_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "workflow_steps": {}
    }

    print(f"Starting comprehensive analysis for gene: {gene_symbol}", file=sys.stderr)

    # Step 1: Get Ensembl ID
    print("Step 1: Getting Ensembl gene ID...", file=sys.stderr)
    ensembl_result = safe_api_call(get_ensembl_id_from_gene_symbol,
                                   gene_symbol=gene_symbol, species="homo_sapiens")
    analysis_results["workflow_steps"]["ensembl_lookup"] = ensembl_result

    if ensembl_result["status"] == "success":
        print(f"  Ensembl ID: {ensembl_result['data']}", file=sys.stderr)
    else:
        print(f"  Ensembl lookup failed: {ensembl_result['error']}", file=sys.stderr)

    time.sleep(args.delay)

    # Step 2: Get UniProt protein information
    print("Step 2: Getting UniProt protein information...", file=sys.stderr)
    uniprot_result = safe_api_call(get_uniprot_protein_info,
                                   gene_symbol=gene_symbol,
                                   species=args.species,
                                   include_references=False)
    analysis_results["workflow_steps"]["uniprot_lookup"] = uniprot_result

    uniprot_id = None
    if uniprot_result["status"] == "success" and isinstance(uniprot_result["data"], list):
        if len(uniprot_result["data"]) > 0:
            entry = uniprot_result["data"][0]
            uniprot_id = entry.get("primaryAccession")
            print(f"  UniProt ID: {uniprot_id}", file=sys.stderr)
            print(f"  Protein name: {entry.get('proteinDescription', {}).get('recommendedName', {}).get('fullName', 'Unknown')}", file=sys.stderr)
    else:
        print(f"  UniProt lookup failed: {uniprot_result['error']}", file=sys.stderr)

    time.sleep(args.delay)

    # Step 3: Get Gene Ontology terms
    print("Step 3: Getting Gene Ontology terms...", file=sys.stderr)
    go_result = safe_api_call(get_go_terms_by_gene,
                              gene_name=gene_symbol,
                              size=10)
    analysis_results["workflow_steps"]["go_terms"] = go_result

    if go_result["status"] == "success" and isinstance(go_result["data"], dict):
        go_data = go_result["data"]
        if "terms" in go_data:
            print(f"  Found {len(go_data['terms'])} GO terms", file=sys.stderr)
            # Show a few examples
            for term in go_data["terms"][:3]:
                print(f"    {term.get('id')}: {term.get('label')} ({term.get('type')})", file=sys.stderr)
    else:
        print(f"  GO terms lookup failed: {go_result['error']}", file=sys.stderr)

    time.sleep(args.delay)

    # Step 4: AlphaFold structure (optional)
    if args.include_structure:
        print("Step 4: Getting AlphaFold structure information...", file=sys.stderr)
        alphafold_result = safe_api_call(get_alphafold_info_by_protein_symbol,
                                         protein_symbol=gene_symbol,
                                         species=args.species)
        analysis_results["workflow_steps"]["alphafold_structure"] = alphafold_result

        if alphafold_result["status"] == "success" and isinstance(alphafold_result["data"], list):
            for structure in alphafold_result["data"]:
                print(f"  Structure found: {structure.get('uniprotAccession')} (confidence: {structure.get('confidenceAvgLocalDdt')})", file=sys.stderr)
        else:
            print(f"  AlphaFold structure lookup failed: {alphafold_result['error']}", file=sys.stderr)

        time.sleep(args.delay)

    # Step 5: KEGG pathway analysis (optional)
    if args.include_kegg and KEGG_AVAILABLE:
        print("Step 5: Getting KEGG pathway information...", file=sys.stderr)
        kegg_id_result = safe_api_call(get_kegg_id_by_gene_symbol,
                                       gene_symbol=gene_symbol,
                                       organism_code="hsa")
        analysis_results["workflow_steps"]["kegg_lookup"] = kegg_id_result

        if kegg_id_result["status"] == "success":
            kegg_id = kegg_id_result["data"]
            print(f"  KEGG ID: {kegg_id}", file=sys.stderr)

            # Get pathway information
            pathway_result = safe_api_call(query_kegg,
                                           operation=KeggOperation.LINK,
                                           database=KeggDatabase.PATHWAY,
                                           entries=kegg_id)
            analysis_results["workflow_steps"]["kegg_pathways"] = pathway_result

            if pathway_result["status"] == "success":
                pathways = str(pathway_result["data"]).split('\n') if pathway_result["data"] else []
                print(f"  Found {len(pathways)} pathway associations", file=sys.stderr)
            else:
                print(f"  KEGG pathway lookup failed: {pathway_result['error']}", file=sys.stderr)

            time.sleep(args.delay)
        else:
            print(f"  KEGG ID lookup failed: {kegg_id_result['error']}", file=sys.stderr)

    # Step 6: Clinical trials (optional)
    if args.include_trials:
        print("Step 6: Searching for related clinical trials...", file=sys.stderr)

        # Search for trials related to the gene
        trials_result = safe_api_call(get_studies_by_condition,
                                      condition=gene_symbol,
                                      status="Recruiting")
        analysis_results["workflow_steps"]["clinical_trials"] = trials_result

        if trials_result["status"] == "success" and isinstance(trials_result["data"], dict):
            trials_data = trials_result["data"]
            if "studies" in trials_data:
                trial_count = len(trials_data["studies"])
                print(f"  Found {trial_count} related clinical trials", file=sys.stderr)

                # Limit the number of trials in output
                if trial_count > args.max_trials:
                    trials_data["studies"] = trials_data["studies"][:args.max_trials]
                    print(f"  Limiting output to {args.max_trials} trials", file=sys.stderr)
        else:
            print(f"  Clinical trials search failed: {trials_result['error']}", file=sys.stderr)

        time.sleep(args.delay)

    # Step 7: Compile summary
    print("Compiling analysis summary...", file=sys.stderr)

    summary = {
        "gene_analyzed": gene_symbol,
        "databases_queried": list(analysis_results["workflow_steps"].keys()),
        "successful_queries": len([step for step in analysis_results["workflow_steps"].values()
                                  if step["status"] == "success"]),
        "failed_queries": len([step for step in analysis_results["workflow_steps"].values()
                              if step["status"] != "success"]),
    }

    # Extract key findings
    key_findings = {}

    if uniprot_id:
        key_findings["uniprot_id"] = uniprot_id

    if ensembl_result["status"] == "success":
        key_findings["ensembl_id"] = ensembl_result["data"]

    if go_result["status"] == "success" and isinstance(go_result["data"], dict):
        go_data = go_result["data"]
        if "terms" in go_data:
            key_findings["go_term_count"] = len(go_data["terms"])
            key_findings["top_go_terms"] = [
                {"id": term.get("id"), "label": term.get("label"), "type": term.get("type")}
                for term in go_data["terms"][:5]
            ]

    analysis_results["summary"] = summary
    analysis_results["key_findings"] = key_findings

    # Add metadata
    metadata = {
        "workflow_version": "1.0",
        "gene_symbol": gene_symbol,
        "species": args.species,
        "include_structure": args.include_structure,
        "include_trials": args.include_trials,
        "include_kegg": args.include_kegg and KEGG_AVAILABLE,
        "max_trials": args.max_trials,
        "delay_between_calls": args.delay,
        "kegg_available": KEGG_AVAILABLE,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    final_output = {
        "metadata": metadata,
        "analysis_results": analysis_results
    }

    # Output results
    if args.output:
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        with open(args.output, 'w') as f:
            json.dump(final_output, f, indent=2)
        print(f"Comprehensive analysis saved to: {args.output}", file=sys.stderr)
    else:
        print(json.dumps(final_output, indent=2))

    # Print final summary
    print(f"\nAnalysis complete for {gene_symbol}:", file=sys.stderr)
    print(f"  Successful queries: {summary['successful_queries']}", file=sys.stderr)
    print(f"  Failed queries: {summary['failed_queries']}", file=sys.stderr)
    print(f"  Databases queried: {', '.join(summary['databases_queried'])}", file=sys.stderr)

    if key_findings:
        print(f"  Key findings:", file=sys.stderr)
        for key, value in key_findings.items():
            if isinstance(value, (str, int)):
                print(f"    {key}: {value}", file=sys.stderr)


if __name__ == "__main__":
    main()