#!/usr/bin/env python3
"""
Patch file: Create callable versions of MCP functions for use case scripts
==========================================================================

This module provides direct callable versions of the MCP tool functions
that can be used in standalone scripts without the MCP framework.
"""

import requests
from typing import Optional


def get_uniprot_protein_info(
    protein_id: Optional[str] = None,
    protein_name: Optional[str] = None,
    gene_symbol: Optional[str] = None,
    species: Optional[str] = None,
    include_references: bool = False,
) -> dict:
    """Retrieve protein information from UniProt database. Provide at least one of protein_id, protein_name, or gene_symbol."""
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


def get_alphafold_info_by_uniprot_id(uniprot_id: str) -> dict:
    """Get AlphaFold structure information for a UniProt ID."""
    base_url = "https://alphafold.ebi.ac.uk/api/prediction"

    try:
        response = requests.get(f"{base_url}/{uniprot_id}")
        response.raise_for_status()
        return response.json()[0] if response.json() else {"error": "No AlphaFold data found"}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_alphafold_info_by_protein_symbol(protein_symbol: str, species: str = "9606") -> dict:
    """Get AlphaFold structure information for a protein symbol."""
    # First get UniProt ID
    uniprot_result = get_uniprot_protein_info(gene_symbol=protein_symbol, species=species)
    if "error" in uniprot_result:
        return uniprot_result

    uniprot_id = uniprot_result.get("primaryAccession")
    if not uniprot_id:
        return {"error": "Could not find UniProt ID for protein symbol"}

    return get_alphafold_info_by_uniprot_id(uniprot_id)


def get_ensembl_id_from_gene_symbol(gene_symbol: str, species: str = "9606") -> dict:
    """Get Ensembl ID from gene symbol."""
    species_name = "human" if species == "9606" else "mouse" if species == "10090" else "human"
    base_url = f"https://rest.ensembl.org/lookup/symbol/{species_name}/{gene_symbol}"

    headers = {"Content-Type": "application/json"}

    try:
        response = requests.get(base_url, headers=headers)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def search_studies(condition: str, intervention: Optional[str] = None, location: Optional[str] = None, status: Optional[str] = None) -> dict:
    """Search clinical trials using ClinicalTrials.gov REST API."""
    base_url = "https://clinicaltrials.gov/api/v2/studies"

    # Build query parameters
    query_params = []
    if condition and condition.strip():
        query_params.append(f"AREA[ConditionSearch]{condition}")
    if intervention and intervention.strip():
        query_params.append(f"AREA[InterventionSearch]{intervention}")
    if location and location.strip():
        query_params.append(f"AREA[LocationSearch]{location}")
    if status and status.strip():
        query_params.append(f"AREA[OverallStatus]{status}")

    params = {
        "query.cond": " AND ".join(query_params) if query_params else condition,
        "countTotal": "true",
        "pageSize": 20,
        "format": "json"
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        result = response.json()

        # Transform to expected format
        studies = []
        if "studies" in result:
            for study in result["studies"]:
                protocol_section = study.get("protocolSection", {})
                identification_module = protocol_section.get("identificationModule", {})
                status_module = protocol_section.get("statusModule", {})
                design_module = protocol_section.get("designModule", {})

                studies.append({
                    "nctId": identification_module.get("nctId", ""),
                    "briefTitle": identification_module.get("briefTitle", ""),
                    "condition": protocol_section.get("conditionsModule", {}).get("conditions", []),
                    "overallStatus": status_module.get("overallStatus", ""),
                    "phase": design_module.get("phases", []),
                    "studyType": design_module.get("studyType", ""),
                    "briefSummary": identification_module.get("briefSummary", "")
                })

        return {
            "studies": studies,
            "totalCount": result.get("totalCount", len(studies)),
            "nextPageToken": result.get("nextPageToken")
        }
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_studies_by_condition(condition: str, status: Optional[str] = None, study_type: Optional[str] = None,
                           location_country: Optional[str] = None, location_state: Optional[str] = None) -> dict:
    """Get studies by condition."""
    location = None
    if location_country and location_state:
        location = f"{location_state}, {location_country}"
    elif location_country:
        location = location_country
    elif location_state:
        location = location_state

    # Build search expression
    expr = condition
    if study_type:
        expr += f" AND {study_type}"

    return search_studies(condition=expr, status=status, location=location)


def get_studies_by_intervention(intervention: str, condition: Optional[str] = None, status: Optional[str] = None,
                               study_type: Optional[str] = None, location_country: Optional[str] = None,
                               location_state: Optional[str] = None) -> dict:
    """Get studies by intervention."""
    location = None
    if location_country and location_state:
        location = f"{location_state}, {location_country}"
    elif location_country:
        location = location_country
    elif location_state:
        location = location_state

    # Build search expression
    search_condition = condition or ""
    if study_type:
        search_condition += f" AND {study_type}" if search_condition else study_type

    return search_studies(condition=search_condition, intervention=intervention, status=status, location=location)


def get_recruiting_studies_by_location(location: str) -> dict:
    """Get recruiting studies by location."""
    return search_studies(condition="", location=location, status="Recruiting")


def get_go_terms_by_gene(gene_name: str, size: int = 10, exact_match: bool = False) -> dict:
    """Get Gene Ontology terms for a gene."""
    base_url = "https://www.ebi.ac.uk/QuickGO/services/annotation/search"

    params = {
        "symbol": gene_name,  # Use symbol instead of geneProductId
        "limit": size,
        "taxonId": "9606"  # Human taxonomy ID
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        result = response.json()

        # If the direct symbol search fails, try with gene product ID format
        if not result.get("results") and not exact_match:
            # Try with gene product ID format (e.g., UniProtKB:P04637)
            params = {
                "geneProductId": f"UniProtKB:{gene_name}",
                "limit": size
            }
            response = requests.get(base_url, params=params)
            response.raise_for_status()
            result = response.json()

        return result
    except Exception as e:
        # If QuickGO fails, fall back to OLS gene ontology search
        return search_ontology_terms("go", gene_name, size)


def search_ontology_terms(ontology: str, query: str, size: int = 10) -> dict:
    """Search ontology terms."""
    base_url = "https://www.ebi.ac.uk/ols/api/search"

    params = {
        "q": query,
        "ontology": ontology,
        "rows": size
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# KEGG functions (simplified versions)

# KEGG enums as simple classes
class KeggOperation:
    GET = "get"
    FIND = "find"
    LIST = "list"
    LINK = "link"
    CONV = "conv"

class KeggDatabase:
    PATHWAY = "pathway"
    BRITE = "brite"
    MODULE = "module"
    COMPOUND = "compound"
    REACTION = "reaction"
    ENZYME = "enzyme"
    GENE = "gene"
    GENOME = "genome"
    ORGANISM = "organism"

class KeggQueryOption:
    AASEQ = "aaseq"
    NTSEQ = "ntseq"


def get_kegg_id_by_gene_symbol(gene_symbol: str, organism_code: str = "hsa") -> dict:
    """Get KEGG ID by gene symbol."""
    base_url = f"https://rest.kegg.jp/find/{organism_code}"

    try:
        response = requests.get(f"{base_url}/{gene_symbol}")
        response.raise_for_status()
        return {"data": response.text, "gene_symbol": gene_symbol}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def query_kegg(operation: str, database: str, option: str = "", entries: str = "") -> dict:
    """Query KEGG database."""
    base_url = "https://rest.kegg.jp"
    url_parts = [base_url, operation, database]

    if option:
        url_parts.append(option)
    if entries:
        url_parts.append(entries)

    url = "/".join(url_parts)

    try:
        response = requests.get(url)
        response.raise_for_status()
        return {"data": response.text}
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


# Additional OLS (Ontology Lookup Service) functions

def get_available_ontologies() -> dict:
    """Get available ontologies from OLS."""
    base_url = "https://www.ebi.ac.uk/ols/api/ontologies"

    try:
        response = requests.get(base_url)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_term_details(ontology: str, term_id: str) -> dict:
    """Get details for a specific ontology term."""
    base_url = f"https://www.ebi.ac.uk/ols/api/ontologies/{ontology}/terms"

    # Encode term_id for URL
    import urllib.parse
    encoded_term_id = urllib.parse.quote(term_id, safe='')

    try:
        response = requests.get(f"{base_url}/{encoded_term_id}")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_term_hierarchical_children(ontology: str, term_id: str, size: int = 20) -> dict:
    """Get hierarchical children of a term."""
    base_url = f"https://www.ebi.ac.uk/ols/api/ontologies/{ontology}/terms"

    import urllib.parse
    encoded_term_id = urllib.parse.quote(term_id, safe='')

    params = {
        "size": size
    }

    try:
        response = requests.get(f"{base_url}/{encoded_term_id}/hierarchicalChildren", params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_efo_id_by_disease_name(disease_name: str) -> dict:
    """Get EFO ID by disease name."""
    return search_ontology_terms("efo", disease_name, 10)


def get_cell_ontology_terms(cell_type: str, size: int = 10) -> dict:
    """Get cell ontology terms."""
    return search_ontology_terms("cl", cell_type, size)