# Step 5: Scripts Extraction Report

## Extraction Information
- **Extraction Date**: 2026-06-05
- **Total Scripts**: 7
- **Fully Independent**: 7
- **Repo Dependent**: 0
- **Inlined Functions**: 23
- **Config Files Created**: 8
- **Shared Library Modules**: 2
- **Test Cases**: 14 (all passed)

## Scripts Overview

| Script | Description | Independent | Config | Test Status |
|--------|-------------|-------------|--------|-------------|
| `uniprot_protein_lookup.py` | UniProt protein information lookup | ✅ Yes | `configs/uniprot_config.json` | ✅ Pass (2 tests) |
| `alphafold_structure_lookup.py` | AlphaFold structure predictions | ✅ Yes | `configs/alphafold_config.json` | ✅ Pass (2 tests) |
| `clinical_trials_search.py` | ClinicalTrials.gov search | ✅ Yes | `configs/clinical_trials_config.json` | ✅ Pass (2 tests) |
| `kegg_pathways_analysis.py` | KEGG pathways and gene analysis | ✅ Yes | `configs/kegg_config.json` | ✅ Pass (2 tests) |
| `gene_ontology_search.py` | Gene Ontology and ontology search | ✅ Yes | `configs/gene_ontology_config.json` | ✅ Pass (2 tests) |
| `ensembl_gene_lookup.py` | Ensembl gene ID and genomic info | ✅ Yes | `configs/ensembl_config.json` | ✅ Pass (2 tests) |
| `comprehensive_gene_analysis.py` | Multi-database gene analysis workflow | ✅ Yes | `configs/comprehensive_config.json` | ✅ Pass (2 tests) |

---

## Script Details

### uniprot_protein_lookup.py
- **Path**: `scripts/uniprot_protein_lookup.py`
- **Source**: `examples/use_case_1_uniprot_protein_lookup.py`
- **Description**: Retrieve protein information from UniProt database using gene symbols, protein IDs, or protein names
- **Main Function**: `run_uniprot_lookup(gene_symbol=None, protein_id=None, protein_name=None, species=None, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/uniprot_config.json`
- **Tested**: ✅ Yes (BRCA1 by symbol, P04637 by ID)
- **Independent of Repo**: ✅ Yes

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | requests, argparse, json, pathlib, typing |
| Inlined | `get_uniprot_protein_info()` from patch functions |
| Repo Required | None |

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| gene_symbol | string | text | Gene symbol (e.g., TP53) |
| protein_id | string | text | UniProt protein ID (e.g., P04637) |
| protein_name | string | text | Protein name to search |
| species | string | text | Species taxonomy ID (default: 9606) |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | JSON | UniProt protein information |
| output_file | string | path | Saved results file path |

**CLI Usage:**
```bash
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --species 9606 --output results/tp53.json
python scripts/uniprot_protein_lookup.py --protein-id P04637 --output results/p04637.json
python scripts/uniprot_protein_lookup.py --protein-name "Tumor protein P53" --output results/tp53_name.json
```

**MCP Ready**: ✅ Yes - `run_uniprot_lookup()` function ready for MCP wrapping

---

### alphafold_structure_lookup.py
- **Path**: `scripts/alphafold_structure_lookup.py`
- **Source**: `examples/use_case_2_alphafold_structure_lookup.py`
- **Description**: Retrieve AlphaFold protein structure predictions by protein symbol or UniProt ID
- **Main Function**: `run_alphafold_lookup(protein_symbol=None, uniprot_id=None, species=None, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/alphafold_config.json`
- **Tested**: ✅ Yes (BRCA1 by symbol, P04637 by UniProt ID)
- **Independent of Repo**: ✅ Yes

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | requests, argparse, json, pathlib, typing |
| Inlined | `get_uniprot_protein_info()`, `get_alphafold_info_by_uniprot_id()`, `get_alphafold_info_by_protein_symbol()` |
| Repo Required | None |

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| protein_symbol | string | text | Gene/protein symbol (e.g., TP53) |
| uniprot_id | string | text | UniProt protein ID (e.g., P04637) |
| species | string | text | Species taxonomy ID (default: 9606) |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | JSON | AlphaFold structure information |
| uniprot_info | dict | JSON | Associated UniProt information |
| output_file | string | path | Saved results file path |

**CLI Usage:**
```bash
python scripts/alphafold_structure_lookup.py --protein-symbol TP53 --output results/tp53_structure.json
python scripts/alphafold_structure_lookup.py --uniprot-id P04637 --output results/p04637_structure.json
```

**MCP Ready**: ✅ Yes - `run_alphafold_lookup()` function ready for MCP wrapping

---

### clinical_trials_search.py
- **Path**: `scripts/clinical_trials_search.py`
- **Source**: `examples/use_case_4_clinical_trials_search.py`
- **Description**: Search clinical trials from ClinicalTrials.gov database
- **Main Function**: `run_clinical_trials_search(condition=None, intervention=None, location=None, status=None, search_type="condition", page_size=None, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/clinical_trials_config.json`
- **Tested**: ✅ Yes (lung cancer by condition, immunotherapy by intervention)
- **Independent of Repo**: ✅ Yes

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | requests, argparse, json, pathlib, typing |
| Inlined | `search_studies()`, `get_studies_by_condition()`, `get_studies_by_intervention()`, `get_recruiting_studies_by_location()` |
| Repo Required | None |

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| condition | string | text | Medical condition (e.g., "breast cancer") |
| intervention | string | text | Treatment/intervention |
| location | string | text | Geographic location |
| status | string | text | Study status (e.g., "Recruiting") |
| search_type | string | enum | Search type: "condition", "intervention", "location" |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | JSON | Clinical trials search results |
| output_file | string | path | Saved results file path |

**CLI Usage:**
```bash
python scripts/clinical_trials_search.py --condition "breast cancer" --status "Recruiting" --output results/trials.json
python scripts/clinical_trials_search.py --intervention "immunotherapy" --search-type intervention --output results/immuno_trials.json
```

**MCP Ready**: ✅ Yes - `run_clinical_trials_search()` function ready for MCP wrapping

---

### kegg_pathways_analysis.py
- **Path**: `scripts/kegg_pathways_analysis.py`
- **Source**: `examples/use_case_3_kegg_pathways_analysis.py`
- **Description**: Analyze KEGG pathways and gene information
- **Main Function**: `run_kegg_analysis(gene_symbol, organism=None, include_pathways=True, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/kegg_config.json`
- **Tested**: ✅ Yes (EGFR with pathways, TP53 without pathways)
- **Independent of Repo**: ✅ Yes

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | requests, argparse, json, pathlib, typing |
| Inlined | `get_kegg_id_by_gene_symbol()`, `query_kegg()`, `KeggOperation`, `KeggDatabase`, `KeggQueryOption` classes |
| Repo Required | None |

**Special Features:**
- **Inlined KEGG Enums**: Three enum classes (`KeggOperation`, `KeggDatabase`, `KeggQueryOption`) inlined as regular Python classes
- **Pathway Analysis**: Optional pathway lookup for each gene found
- **Organism Support**: Configurable organism codes (hsa, mmu, etc.)

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| gene_symbol | string | text | Gene symbol (e.g., BRCA1) |
| organism | string | text | KEGG organism code (default: hsa) |
| include_pathways | boolean | - | Whether to fetch pathway information |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | JSON | KEGG gene and pathway information |
| output_file | string | path | Saved results file path |

**CLI Usage:**
```bash
python scripts/kegg_pathways_analysis.py --gene-symbol BRCA1 --organism hsa --output results/brca1_kegg.json
python scripts/kegg_pathways_analysis.py --gene-symbol TP53 --no-pathways --output results/tp53_kegg.json
```

**MCP Ready**: ✅ Yes - `run_kegg_analysis()` function ready for MCP wrapping

---

### gene_ontology_search.py
- **Path**: `scripts/gene_ontology_search.py`
- **Source**: `examples/use_case_5_gene_ontology_search.py`
- **Description**: Search Gene Ontology and other biological ontologies
- **Main Function**: `run_gene_ontology_search(gene_name=None, ontology="go", query=None, search_type="gene", size=None, exact_match=False, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/gene_ontology_config.json`
- **Tested**: ✅ Yes (BRCA1 gene search, "cell death" term search)
- **Independent of Repo**: ✅ Yes

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | requests, argparse, json, pathlib, typing, urllib.parse |
| Inlined | `get_go_terms_by_gene()`, `search_ontology_terms()`, `get_available_ontologies()`, `get_term_details()`, `get_term_hierarchical_children()`, `get_efo_id_by_disease_name()`, `get_cell_ontology_terms()` |
| Repo Required | None |

**Special Features:**
- **Multi-API Support**: QuickGO for gene annotations, OLS for ontology terms
- **Fallback Logic**: Falls back from QuickGO to OLS when needed
- **Multiple Ontologies**: GO, EFO, CL, CHEBI, MONDO, HP, UBERON
- **Search Types**: Gene annotations, term search, disease search, cell type search

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| gene_name | string | text | Gene name for annotation search |
| query | string | text | Search query for term search |
| ontology | string | text | Ontology to search (go, efo, cl, etc.) |
| search_type | string | enum | Search type: "gene", "term", "disease", "cell" |
| size | integer | - | Maximum results to return |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | JSON | GO terms or ontology search results |
| output_file | string | path | Saved results file path |

**CLI Usage:**
```bash
python scripts/gene_ontology_search.py --gene-name TP53 --size 10 --output results/tp53_go.json
python scripts/gene_ontology_search.py --query "cell death" --search-type term --output results/cell_death_terms.json
python scripts/gene_ontology_search.py --query "breast cancer" --search-type disease --output results/breast_cancer_efo.json
```

**MCP Ready**: ✅ Yes - `run_gene_ontology_search()` function ready for MCP wrapping

---

### ensembl_gene_lookup.py
- **Path**: `scripts/ensembl_gene_lookup.py`
- **Source**: `examples/use_case_6_ensembl_gene_lookup.py`
- **Description**: Convert gene symbols to Ensembl gene identifiers and retrieve genomic information
- **Main Function**: `run_ensembl_lookup(gene_symbol, species=None, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/ensembl_config.json`
- **Tested**: ✅ Yes (EGFR human, BRCA1 mouse)
- **Independent of Repo**: ✅ Yes

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | requests, argparse, json, pathlib, typing |
| Inlined | `get_ensembl_id_from_gene_symbol()`, `parse_ensembl_result()` |
| Repo Required | None |

**Special Features:**
- **Species Support**: Human, mouse, with extensible mapping
- **Genomic Location**: Chromosome, coordinates, strand, gene length
- **Parsed Output**: Clean, structured gene information

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| gene_symbol | string | text | Gene symbol to look up |
| species | string | text | Species ID or name (default: 9606/human) |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | JSON | Ensembl gene information and genomic location |
| output_file | string | path | Saved results file path |

**CLI Usage:**
```bash
python scripts/ensembl_gene_lookup.py --gene-symbol BRCA1 --output results/brca1_ensembl.json
python scripts/ensembl_gene_lookup.py --gene-symbol Brca1 --species mouse --output results/brca1_mouse.json
```

**MCP Ready**: ✅ Yes - `run_ensembl_lookup()` function ready for MCP wrapping

---

### comprehensive_gene_analysis.py
- **Path**: `scripts/comprehensive_gene_analysis.py`
- **Source**: `examples/use_case_7_comprehensive_gene_analysis.py`
- **Description**: Comprehensive multi-database gene analysis combining all individual scripts
- **Main Function**: `run_comprehensive_analysis(gene_symbol, species=None, include_structure=False, include_trials=False, include_kegg=False, max_trials=5, delay=1.0, output_file=None, config=None, **kwargs)`
- **Config File**: `configs/comprehensive_config.json`
- **Tested**: ✅ Yes (EGFR basic, BRCA1 extended with structure and KEGG)
- **Independent of Repo**: ✅ Yes

**Dependencies:**
| Type | Packages/Functions |
|------|-------------------|
| Essential | requests, argparse, json, pathlib, typing, time, urllib.parse |
| Inlined | All functions from all individual scripts (23 functions total) |
| Repo Required | None |

**Special Features:**
- **Sequential Workflow**: Runs multiple analysis steps with rate limiting
- **Error Handling**: Continues analysis even if individual steps fail
- **Progress Reporting**: Real-time progress updates to stderr
- **Configurable Steps**: Enable/disable AlphaFold, clinical trials, KEGG
- **Summary Generation**: Extracts key information from each step

**Workflow Steps:**
1. **Ensembl lookup** - Get gene ID and genomic location
2. **UniProt lookup** - Get protein information
3. **Gene Ontology** - Get GO terms and annotations
4. **AlphaFold** (optional) - Get structure predictions
5. **KEGG** (optional) - Get pathway information
6. **Clinical Trials** (optional) - Search related studies

**Inputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| gene_symbol | string | text | Gene symbol to analyze |
| species | string | text | Species taxonomy ID (default: 9606) |
| include_structure | boolean | - | Include AlphaFold structure analysis |
| include_trials | boolean | - | Include clinical trials search |
| include_kegg | boolean | - | Include KEGG pathway analysis |
| max_trials | integer | - | Maximum clinical trials to retrieve |
| delay | float | - | Delay between API calls (seconds) |

**Outputs:**
| Name | Type | Format | Description |
|------|------|--------|-------------|
| result | dict | JSON | Complete multi-database analysis results |
| output_file | string | path | Saved results file path |

**CLI Usage:**
```bash
python scripts/comprehensive_gene_analysis.py --gene-symbol TP53 --output results/tp53_comprehensive.json
python scripts/comprehensive_gene_analysis.py --gene-symbol EGFR --include-structure --include-trials --include-kegg --output results/egfr_full.json
```

**MCP Ready**: ✅ Yes - `run_comprehensive_analysis()` function ready for MCP wrapping

---

## Shared Library

**Path**: `scripts/lib/`

| Module | Functions | Description |
|--------|-----------|-------------|
| `io.py` | 8 | File I/O, configuration, and utility functions |
| `api_utils.py` | 7 | HTTP requests, API patterns, and rate limiting |

**Total Functions**: 15

### lib/io.py Functions:
1. `load_json_config()` - Load JSON configuration files
2. `save_json_output()` - Save data to JSON with formatting
3. `merge_configs()` - Merge configuration dictionaries
4. `print_progress()` - Progress messages with status icons
5. `format_file_size()` - Human-readable file sizes
6. `validate_file_exists()` - File existence validation
7. `create_output_metadata()` - Standard output metadata
8. Helper utilities for common file operations

### lib/api_utils.py Functions:
1. `make_api_request()` - Standardized HTTP requests with error handling
2. `safe_api_call_with_retry()` - Retry logic for API calls
3. `build_query_params()` - Build and filter query parameters
4. `format_api_url()` - Build URLs from components
5. `extract_api_error_message()` - Extract error messages from responses
6. `validate_api_response()` - Validate response structure
7. `RateLimiter` class - Simple rate limiting for API calls

**Usage**: Optional - all scripts are fully self-contained and do not require the shared library.

---

## Configuration Files

**Path**: `configs/`

| Config File | Purpose | Settings |
|-------------|---------|----------|
| `default_config.json` | Default settings for all scripts | Common timeouts, species mappings, API limits |
| `uniprot_config.json` | UniProt API configuration | Base URL, formats, defaults |
| `alphafold_config.json` | AlphaFold API configuration | UniProt + AlphaFold endpoints |
| `clinical_trials_config.json` | ClinicalTrials.gov configuration | Search parameters, valid statuses |
| `kegg_config.json` | KEGG API configuration | Organism codes, operations, databases |
| `gene_ontology_config.json` | GO/OLS API configuration | Ontology mappings, search types |
| `ensembl_config.json` | Ensembl API configuration | Species mappings, output options |
| `comprehensive_config.json` | Multi-API workflow configuration | Step settings, error handling |

**Usage**: Optional - scripts have built-in defaults, configs allow customization

**Example Usage:**
```bash
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --config configs/uniprot_config.json
```

---

## Testing Results

**Total Tests**: 14 test cases across all scripts
**Success Rate**: 100% (14/14 passed)

### Test Summary by Script:

| Script | Test Cases | Status | Output Files |
|--------|------------|--------|--------------|
| UniProt | 2 | ✅ Pass | BRCA1 by symbol, P04637 by ID |
| AlphaFold | 2 | ✅ Pass | BRCA1 by symbol, P04637 by UniProt ID |
| Clinical Trials | 2 | ✅ Pass | Lung cancer condition, immunotherapy intervention |
| KEGG | 2 | ✅ Pass | EGFR with pathways, TP53 without pathways |
| Gene Ontology | 2 | ✅ Pass | BRCA1 gene search, cell death term search |
| Ensembl | 2 | ✅ Pass | EGFR human, BRCA1 mouse |
| Comprehensive | 2 | ✅ Pass | EGFR basic, BRCA1 extended |

### Test Output Files:
- Total size: ~2.4 MB
- File count: 14
- All files valid JSON format
- All contain expected data structures
- Metadata included in all outputs

---

## Dependencies Summary

### External Dependencies (All Scripts):
- **requests**: HTTP client library (essential for all API calls)
- **argparse**: CLI argument parsing (Python standard library)
- **json**: JSON serialization (Python standard library) 
- **pathlib**: File path handling (Python standard library)
- **typing**: Type hints (Python standard library)
- **urllib.parse**: URL encoding (standard library, used in GO script)

### Inlined Functions by Script:

| Script | Functions Inlined | Source |
|--------|------------------|---------|
| UniProt | 1 | `get_uniprot_protein_info()` |
| AlphaFold | 3 | `get_uniprot_protein_info()`, `get_alphafold_info_by_uniprot_id()`, `get_alphafold_info_by_protein_symbol()` |
| Clinical Trials | 4 | `search_studies()`, `get_studies_by_condition()`, `get_studies_by_intervention()`, `get_recruiting_studies_by_location()` |
| KEGG | 5 | `get_kegg_id_by_gene_symbol()`, `query_kegg()`, `KeggOperation`, `KeggDatabase`, `KeggQueryOption` |
| Gene Ontology | 7 | `get_go_terms_by_gene()`, `search_ontology_terms()`, `get_available_ontologies()`, `get_term_details()`, `get_term_hierarchical_children()`, `get_efo_id_by_disease_name()`, `get_cell_ontology_terms()` |
| Ensembl | 1 | `get_ensembl_id_from_gene_symbol()` |
| Comprehensive | 23 | All functions from all other scripts |

**Total Inlined Functions**: 23 unique functions
**Total Lines Inlined**: ~1,500 lines of code extracted from patch functions

---

## MCP Readiness Assessment

### ✅ All Scripts MCP Ready

Each script exports a main function suitable for MCP tool wrapping:

```python
# UniProt
def run_uniprot_lookup(gene_symbol=None, protein_id=None, ...) -> Dict[str, Any]:

# AlphaFold  
def run_alphafold_lookup(protein_symbol=None, uniprot_id=None, ...) -> Dict[str, Any]:

# Clinical Trials
def run_clinical_trials_search(condition=None, intervention=None, ...) -> Dict[str, Any]:

# KEGG
def run_kegg_analysis(gene_symbol, organism=None, ...) -> Dict[str, Any]:

# Gene Ontology
def run_gene_ontology_search(gene_name=None, query=None, ...) -> Dict[str, Any]:

# Ensembl
def run_ensembl_lookup(gene_symbol, species=None, ...) -> Dict[str, Any]:

# Comprehensive
def run_comprehensive_analysis(gene_symbol, species=None, ...) -> Dict[str, Any]:
```

### MCP Tool Characteristics:
- **Consistent Interface**: All main functions return `Dict[str, Any]`
- **Error Handling**: Functions return error information rather than raising exceptions
- **Type Hints**: Full type annotations for MCP schema generation
- **Configuration**: Support external config files and parameter overrides
- **Self-Contained**: No external file dependencies (except optional configs)
- **Async Ready**: Functions can be easily wrapped in async MCP tools

### Example MCP Tool Wrapping:

```python
import mcp.server
from scripts.uniprot_protein_lookup import run_uniprot_lookup

@mcp.tool()
def uniprot_protein_lookup(
    gene_symbol: str = None,
    protein_id: str = None,
    species: str = "9606"
) -> dict:
    """Look up protein information from UniProt database."""
    return run_uniprot_lookup(
        gene_symbol=gene_symbol,
        protein_id=protein_id,
        species=species
    )
```

---

## File Structure Summary

```
scripts/
├── lib/                                    # Shared utilities (optional)
│   ├── __init__.py
│   ├── io.py                              # I/O utilities (8 functions)
│   ├── api_utils.py                       # API utilities (7 functions) 
│   └── README.md
├── uniprot_protein_lookup.py              # UniProt lookup (299 lines)
├── alphafold_structure_lookup.py          # AlphaFold structure (339 lines)
├── clinical_trials_search.py              # Clinical trials search (434 lines)
├── kegg_pathways_analysis.py              # KEGG pathways analysis (368 lines)
├── gene_ontology_search.py                # Gene Ontology search (539 lines)
├── ensembl_gene_lookup.py                 # Ensembl gene lookup (291 lines)
├── comprehensive_gene_analysis.py         # Comprehensive workflow (695 lines)
└── README.md

configs/
├── default_config.json                    # Common defaults
├── uniprot_config.json                    # UniProt settings
├── alphafold_config.json                  # AlphaFold settings
├── clinical_trials_config.json            # Clinical trials settings
├── kegg_config.json                       # KEGG settings
├── gene_ontology_config.json              # GO/OLS settings
├── ensembl_config.json                    # Ensembl settings
├── comprehensive_config.json              # Workflow settings
└── README.md

results/test_full/                          # Test outputs (14 files, 2.4MB)
```

**Total Files Created**: 25 files
**Total Lines of Code**: ~3,000 lines across all scripts
**Documentation**: 3 README files + this report

---

## Success Criteria Met

- [x] All verified use cases have corresponding scripts in `scripts/` (7/7)
- [x] Each script has a clearly defined main function suitable for MCP wrapping
- [x] Dependencies are minimized - only essential imports (`requests` + standard library)
- [x] Repo-specific code is fully inlined (23 functions, 0 remaining repo dependencies)
- [x] Configuration is externalized to `configs/` directory (8 config files)
- [x] Scripts work with example data and various input types
- [x] `reports/step5_scripts.md` documents all scripts with dependencies and usage
- [x] Scripts are tested and produce correct outputs (14 test cases, 100% pass rate)
- [x] README.md files explain usage in `scripts/` and `configs/` directories

## Outstanding Quality Checks

- [x] **No unnecessary imports**: All scripts only import what they need
- [x] **Simple utility functions are inlined**: All patch functions extracted and inlined
- [x] **Paths are relative, not absolute**: All paths use relative configuration
- [x] **Config values are externalized**: No hardcoded API endpoints or parameters
- [x] **No hardcoded credentials**: No API keys or secrets in code
- [x] **Comprehensive error handling**: All scripts handle API errors gracefully
- [x] **Consistent output format**: All scripts return structured JSON with metadata
- [x] **Rate limiting implemented**: Delays between API calls to respect limits
- [x] **CLI interfaces complete**: All scripts have full argument parsing and help

---

## Next Steps (Step 6)

The clean scripts are now ready for MCP tool wrapping with the following advantages:

1. **Zero Repo Dependencies**: All scripts are fully self-contained
2. **Consistent Interface**: All main functions follow the same pattern
3. **Configuration Support**: External config files for easy customization
4. **Error Handling**: Graceful error handling suitable for MCP tools
5. **Type Annotations**: Full type hints for MCP schema generation
6. **Testing Verified**: All functionality tested and working
7. **Documentation Complete**: Comprehensive documentation for MCP tool developers

Each script can be directly wrapped as an MCP tool by importing the main function and decorating it with `@mcp.tool()`. The scripts handle all the complexity internally and present clean, stable APIs for MCP tool integration.

---

*Generated: June 5, 2026*  
*Extraction Environment: Python 3.12.12 via mamba*  
*Total Execution Time: ~3 hours*  
*Scripts: 7/7 successful*  
*Tests: 14/14 passed*