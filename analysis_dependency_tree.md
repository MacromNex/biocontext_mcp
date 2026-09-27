# Step 5: Dependency Analysis for Clean Scripts

## Overview
Analysis of all 7 verified use cases to identify dependencies and create extraction plan.

## Use Case Dependency Analysis

### UC-001: UniProt Protein Lookup (`examples/use_case_1_uniprot_protein_lookup.py`)

**Standard Library Imports (Keep):**
- `argparse` - CLI argument parsing
- `json` - JSON serialization  
- `sys` - System operations
- `os` - OS path operations
- `datetime` - Timestamp generation

**External Dependencies:**
- `requests` - HTTP requests to UniProt API

**Patch Functions Used:**
- `get_uniprot_protein_info()` - Core UniProt API wrapper

**Complexity:** ⭐ Simple - Single API call, minimal logic
**Independence Potential:** ✅ High - Can be fully self-contained

---

### UC-002: AlphaFold Structure Lookup (`examples/use_case_2_alphafold_structure_lookup.py`)

**Standard Library Imports (Keep):**
- Same as UC-001

**External Dependencies:**
- `requests` - HTTP requests to AlphaFold and UniProt APIs

**Patch Functions Used:**
- `get_alphafold_info_by_uniprot_id()` - AlphaFold API wrapper
- `get_alphafold_info_by_protein_symbol()` - Combines UniProt + AlphaFold

**Complexity:** ⭐⭐ Moderate - Two API calls, data chaining
**Independence Potential:** ✅ High - Can be fully self-contained

---

### UC-003: KEGG Pathways Analysis (`examples/use_case_3_kegg_pathways_analysis.py`)

**Standard Library Imports (Keep):**
- Same as UC-001

**External Dependencies:**
- `requests` - HTTP requests to KEGG API

**Patch Functions Used:**
- `get_kegg_id_by_gene_symbol()` - Gene to KEGG ID conversion
- `query_kegg()` - Generic KEGG API wrapper
- `KeggOperation`, `KeggDatabase`, `KeggQueryOption` - Enum classes

**Complexity:** ⭐⭐⭐ Complex - Multiple enum classes, specialized API
**Independence Potential:** ⚠️ Medium - Needs enum classes inlined

---

### UC-004: Clinical Trials Search (`examples/use_case_4_clinical_trials_search.py`)

**Standard Library Imports (Keep):**
- Same as UC-001

**External Dependencies:**
- `requests` - HTTP requests to ClinicalTrials.gov API

**Patch Functions Used:**
- `search_studies()` - Main search function
- `get_studies_by_condition()` - Condition-specific search
- `get_studies_by_intervention()` - Intervention-specific search
- `get_recruiting_studies_by_location()` - Location-specific search

**Complexity:** ⭐⭐ Moderate - Multiple similar API wrappers
**Independence Potential:** ✅ High - Can be fully self-contained

---

### UC-005: Gene Ontology Search (`examples/use_case_5_gene_ontology_search.py`)

**Standard Library Imports (Keep):**
- Same as UC-001

**External Dependencies:**
- `requests` - HTTP requests to QuickGO and OLS APIs

**Patch Functions Used:**
- `get_go_terms_by_gene()` - Gene to GO terms
- `search_ontology_terms()` - Generic ontology search
- `get_available_ontologies()` - List available ontologies
- `get_term_details()` - Term details
- `get_term_hierarchical_children()` - Term hierarchy
- `get_efo_id_by_disease_name()` - Disease name mapping
- `get_cell_ontology_terms()` - Cell type terms

**Complexity:** ⭐⭐⭐ Complex - Multiple APIs, fallback logic
**Independence Potential:** ⚠️ Medium - Complex multi-API logic

---

### UC-006: Ensembl Gene Lookup (`examples/use_case_6_ensembl_gene_lookup.py`)

**Standard Library Imports (Keep):**
- Same as UC-001

**External Dependencies:**
- `requests` - HTTP requests to Ensembl API

**Patch Functions Used:**
- `get_ensembl_id_from_gene_symbol()` - Gene symbol to Ensembl ID

**Complexity:** ⭐ Simple - Single API call
**Independence Potential:** ✅ High - Can be fully self-contained

---

### UC-007: Comprehensive Gene Analysis (`examples/use_case_7_comprehensive_gene_analysis.py`)

**Standard Library Imports (Keep):**
- Same as UC-001 + `time` for rate limiting

**External Dependencies:**
- `requests` - HTTP requests to multiple APIs

**Patch Functions Used:**
- `get_uniprot_protein_info()` - UniProt lookup
- `get_ensembl_id_from_gene_symbol()` - Ensembl lookup
- `get_alphafold_info_by_protein_symbol()` - AlphaFold lookup
- `get_go_terms_by_gene()` - GO terms
- `get_studies_by_condition()` - Clinical trials
- `get_kegg_id_by_gene_symbol()` - KEGG lookup
- `query_kegg()` - KEGG API
- `KeggOperation`, `KeggDatabase` - KEGG enums

**Complexity:** ⭐⭐⭐⭐ Very Complex - Combines all other use cases
**Independence Potential:** ⚠️ Medium - Needs careful dependency management

---

## Summary

### Dependencies to Inline/Extract

| Dependency Type | Source | Target | Notes |
|----------------|--------|--------|-------|
| **Essential** | `requests` | Keep | Required for all APIs |
| **Standard** | `argparse`, `json`, `sys`, `os`, `datetime`, `time` | Keep | Standard library |
| **Patch Functions** | `patches/fix_use_case_functions.py` | Inline | 16 functions to inline |
| **KEGG Enums** | `patches/fix_use_case_functions.py` | Inline | 3 enum classes |

### Function Categorization

**Simple Functions (can inline directly):**
1. `get_uniprot_protein_info()` - 56 lines
2. `get_alphafold_info_by_uniprot_id()` - 10 lines  
3. `get_alphafold_info_by_protein_symbol()` - 14 lines
4. `get_ensembl_id_from_gene_symbol()` - 13 lines
5. `get_available_ontologies()` - 12 lines
6. `get_term_details()` - 16 lines
7. `get_term_hierarchical_children()` - 19 lines
8. `get_efo_id_by_disease_name()` - 5 lines
9. `get_cell_ontology_terms()` - 5 lines

**Complex Functions (need careful extraction):**
1. `search_studies()` - 55 lines with complex parameter handling
2. `get_studies_by_condition()` - 19 lines
3. `get_studies_by_intervention()` - 20 lines  
4. `get_recruiting_studies_by_location()` - 5 lines
5. `get_go_terms_by_gene()` - 32 lines with fallback logic
6. `search_ontology_terms()` - 44 lines with error handling
7. `get_kegg_id_by_gene_symbol()` - 12 lines
8. `query_kegg()` - 22 lines

**Enum Classes (need inlining):**
1. `KeggOperation` - 7 constants
2. `KeggDatabase` - 11 constants  
3. `KeggQueryOption` - 5 constants

### Independence Assessment

**Fully Independent (can work without repo):**
- UC-001: UniProt Protein Lookup ✅
- UC-002: AlphaFold Structure Lookup ✅  
- UC-004: Clinical Trials Search ✅
- UC-006: Ensembl Gene Lookup ✅

**Requires Inlined Dependencies:**
- UC-003: KEGG Pathways Analysis (KEGG enums)
- UC-005: Gene Ontology Search (complex multi-API logic)
- UC-007: Comprehensive Analysis (combines all)

### Extraction Strategy

**Phase 1: Simple Scripts** (UC-001, UC-002, UC-006)
- Direct function inlining
- Standard configuration externalization

**Phase 2: Moderate Scripts** (UC-004)
- Multiple function inlining
- Parameter validation logic

**Phase 3: Complex Scripts** (UC-003, UC-005, UC-007)
- Enum class inlining
- Multi-API coordination
- Error handling and fallbacks

**Phase 4: Shared Library**
- Extract common patterns if duplication emerges
- HTTP utility functions
- Configuration loading