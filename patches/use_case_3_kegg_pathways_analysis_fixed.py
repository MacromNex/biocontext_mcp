#!/usr/bin/env python3
"""
Use Case 3: KEGG Pathways Analysis (Fixed Version)
=================================================

Description:
Analyze gene pathways and interactions using KEGG database. Convert gene symbols
to KEGG IDs and query pathway information, gene sequences, and related data.

Usage:
    python patches/use_case_3_kegg_pathways_analysis_fixed.py --gene-symbol TP53 --organism hsa
    python patches/use_case_3_kegg_pathways_analysis_fixed.py --kegg-id hsa:7157 --operation get --database genes

Example pathway analysis:
    python patches/use_case_3_kegg_pathways_analysis_fixed.py --gene-symbol BRCA1 --organism hsa --output results/brca1_kegg_pathways.json

Note: This version implements the KEGG functionality directly to avoid MCP dependencies.
"""

import argparse
import json
import sys
import os
from typing import Optional, Union
import requests
from datetime import datetime


def execute_kegg_query(path: str) -> str:
    """Internal helper - executes the HTTP GET and returns raw text."""
    base = "https://rest.kegg.jp"
    url = f"{base}/{path.lstrip('/')}"
    r = requests.get(url, timeout=30.0)
    r.raise_for_status()
    return r.text


def get_kegg_id_by_gene_symbol(gene_symbol: str, organism_code: str) -> Union[str, dict]:
    """Convert gene symbol to KEGG ID for use in subsequent API calls."""
    if not gene_symbol or not organism_code:
        return {"error": "Gene symbol and organism code are required."}

    # Convert organism code to organism name for Ensembl API
    organism_mapping = {
        "9606": "human",
        "10090": "mouse",
        "10116": "rat"
    }
    organism_name = organism_mapping.get(organism_code)
    if organism_name is None:
        return {"error": f"Unsupported organism code. Please use {list(organism_mapping.keys())}."}

    # Get the Entrez ID via Ensembl
    entrez_url = f"https://rest.ensembl.org/xrefs/name/{organism_name}/{gene_symbol}?content-type=application/json&species={organism_code}"
    try:
        response = requests.get(entrez_url, timeout=10)
        response.raise_for_status()
        data = response.json()

        # Filter the data for the first entry where the dbname is "EntrezGene"
        entrez_id = next((item["primary_id"] for item in data if item["dbname"] == "EntrezGene"), None)
    except requests.exceptions.RequestException as e:
        return {"error": f"Failed to fetch Entrez ID: {e!s}"}

    if not entrez_id:
        return {"error": f"No Entrez ID found for gene symbol: {gene_symbol}"}

    # Construct the query to get KEGG ID from Entrez ID
    query = f"ncbi-geneid:{entrez_id}"
    path = f"conv/genes/{query}"

    # Execute the query
    try:
        result = execute_kegg_query(path)
        # KEGG returns results in format like "ncbi-geneid:7157\thsa:7157"
        lines = result.strip().split('\n')
        for line in lines:
            if '\t' in line:
                parts = line.split('\t')
                if len(parts) >= 2:
                    return parts[1]  # Return the KEGG gene ID (like "hsa:7157")
        return {"error": f"No KEGG ID found for gene symbol: {gene_symbol}"}
    except Exception as e:
        return {"error": f"Failed to fetch KEGG ID: {e!s}"}


def query_kegg(operation: str, database: str, option: Optional[str] = None, entries: Optional[str] = None) -> str:
    """Query KEGG database using REST API."""
    path_parts = [operation]

    if database:
        path_parts.append(database)

    if entries:
        path_parts.append(entries)

    if option:
        path_parts.append(option)

    path = "/".join(path_parts)

    try:
        return execute_kegg_query(path)
    except Exception as e:
        return f"Error: {e!s}"


def get_pathway_info(kegg_gene_id: str) -> dict:
    """Get pathway information for a KEGG gene ID."""
    try:
        # Get pathways linked to this gene
        pathway_result = query_kegg("link", "pathway", entries=kegg_gene_id)

        pathways = []
        if "Error:" not in pathway_result:
            lines = pathway_result.strip().split('\n')
            pathway_ids = []
            for line in lines:
                if '\t' in line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        pathway_ids.append(parts[1])

            # Get details for each pathway
            for pathway_id in pathway_ids[:10]:  # Limit to first 10 pathways
                pathway_info = query_kegg("get", pathway_id)
                if "Error:" not in pathway_info:
                    pathways.append({
                        "pathway_id": pathway_id,
                        "info": pathway_info[:500] + "..." if len(pathway_info) > 500 else pathway_info
                    })

        return {
            "kegg_gene_id": kegg_gene_id,
            "pathways": pathways,
            "pathway_count": len(pathways)
        }

    except Exception as e:
        return {"error": f"Failed to get pathway info: {e!s}"}


def get_gene_info(kegg_gene_id: str) -> dict:
    """Get detailed gene information from KEGG."""
    try:
        gene_info = query_kegg("get", kegg_gene_id)

        if "Error:" in gene_info:
            return {"error": gene_info}

        # Parse gene info (simplified)
        lines = gene_info.strip().split('\n')
        parsed_info = {
            "kegg_gene_id": kegg_gene_id,
            "full_info": gene_info
        }

        # Extract key information
        for line in lines[:20]:  # Look at first 20 lines for key info
            if line.startswith("ENTRY"):
                parsed_info["entry"] = line.replace("ENTRY", "").strip()
            elif line.startswith("NAME"):
                parsed_info["name"] = line.replace("NAME", "").strip()
            elif line.startswith("DEFINITION"):
                parsed_info["definition"] = line.replace("DEFINITION", "").strip()

        return parsed_info

    except Exception as e:
        return {"error": f"Failed to get gene info: {e!s}"}


def main():
    parser = argparse.ArgumentParser(
        description="Analyze gene pathways using KEGG database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Input options
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--gene-symbol",
        help="Gene symbol to analyze (e.g., TP53, BRCA1)"
    )
    input_group.add_argument(
        "--kegg-id",
        help="KEGG gene ID (e.g., hsa:7157 for TP53)"
    )

    # Options for gene symbol input
    parser.add_argument(
        "--organism", "-org",
        default="hsa",
        help="KEGG organism code (default: hsa for human). For gene symbols, use taxonomy ID (9606, 10090, etc.)"
    )

    # Options for KEGG query
    parser.add_argument(
        "--operation",
        default="get",
        choices=["info", "list", "find", "get", "conv", "link"],
        help="KEGG operation to perform (default: get)"
    )
    parser.add_argument(
        "--database",
        default="genes",
        help="KEGG database to query (default: genes)"
    )
    parser.add_argument(
        "--comprehensive-analysis", "-c",
        action="store_true",
        help="Perform comprehensive analysis (gene info + pathway analysis)"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )

    args = parser.parse_args()

    try:
        print("Starting KEGG analysis...", file=sys.stderr)

        results = {}

        # Get KEGG ID if gene symbol provided
        if args.gene_symbol:
            print(f"Converting gene symbol {args.gene_symbol} to KEGG ID...", file=sys.stderr)
            # Convert organism code (taxonomy ID) to KEGG organism code
            organism_mapping = {"9606": "hsa", "10090": "mmu", "10116": "rno"}
            organism_code = args.organism
            if args.organism in organism_mapping:
                kegg_organism = organism_mapping[args.organism]
            else:
                kegg_organism = args.organism  # Assume it's already a KEGG code
                organism_code = "9606"  # Default to human for gene lookup

            kegg_id_result = get_kegg_id_by_gene_symbol(args.gene_symbol, organism_code)

            if isinstance(kegg_id_result, dict) and "error" in kegg_id_result:
                print(f"Error: {kegg_id_result['error']}", file=sys.stderr)
                sys.exit(1)

            kegg_gene_id = kegg_id_result
            results["gene_symbol"] = args.gene_symbol
            results["kegg_gene_id"] = kegg_gene_id
            query_value = args.gene_symbol
        else:
            kegg_gene_id = args.kegg_id
            results["kegg_gene_id"] = kegg_gene_id
            query_value = args.kegg_id

        print(f"Using KEGG gene ID: {kegg_gene_id}", file=sys.stderr)

        # Perform the requested operation
        if args.comprehensive_analysis:
            print("Performing comprehensive analysis...", file=sys.stderr)

            # Get gene information
            gene_info = get_gene_info(kegg_gene_id)
            results["gene_info"] = gene_info

            # Get pathway information
            pathway_info = get_pathway_info(kegg_gene_id)
            results["pathway_info"] = pathway_info

            operation_type = "comprehensive_analysis"
        else:
            print(f"Performing {args.operation} operation on {args.database}...", file=sys.stderr)

            query_result = query_kegg(args.operation, args.database, entries=kegg_gene_id)
            results["query_result"] = query_result
            operation_type = f"{args.operation}_{args.database}"

        # Add metadata
        metadata = {
            "operation_type": operation_type,
            "query_value": query_value,
            "kegg_gene_id": kegg_gene_id,
            "operation": args.operation if not args.comprehensive_analysis else "comprehensive",
            "database": args.database if not args.comprehensive_analysis else "multiple",
            "organism": args.organism,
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

        print(f"Successfully completed KEGG analysis for: {query_value}", file=sys.stderr)

    except Exception as e:
        print(f"Error executing KEGG analysis: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()