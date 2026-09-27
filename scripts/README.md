# MCP Scripts

Clean, self-contained scripts extracted from use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential packages imported (`requests` + standard library)
2. **Self-Contained**: All functions inlined from patch dependencies
3. **Configurable**: Parameters externalized to config files
4. **MCP-Ready**: Each script exports a main function ready for MCP wrapping
5. **Error Handling**: Graceful error handling with structured return values
6. **Type Annotations**: Full type hints for MCP schema generation

## Scripts

| Script | Description | MCP Function | Config |
|--------|-------------|--------------|--------|
| `uniprot_protein_lookup.py` | UniProt protein information | `run_uniprot_lookup()` | `configs/uniprot_config.json` |
| `alphafold_structure_lookup.py` | AlphaFold structure predictions | `run_alphafold_lookup()` | `configs/alphafold_config.json` |
| `clinical_trials_search.py` | Clinical trials search | `run_clinical_trials_search()` | `configs/clinical_trials_config.json` |
| `kegg_pathways_analysis.py` | KEGG pathways analysis | `run_kegg_analysis()` | `configs/kegg_config.json` |
| `gene_ontology_search.py` | Gene Ontology search | `run_gene_ontology_search()` | `configs/gene_ontology_config.json` |
| `ensembl_gene_lookup.py` | Ensembl gene lookup | `run_ensembl_lookup()` | `configs/ensembl_config.json` |
| `comprehensive_gene_analysis.py` | Multi-database workflow | `run_comprehensive_analysis()` | `configs/comprehensive_config.json` |

## Usage

### Command Line Interface

```bash
# Activate environment (prefer mamba over conda)
mamba activate ./env  # or: conda activate ./env

# Basic usage
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --output results/tp53.json

# With custom config
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --config configs/uniprot_config.json --output results/tp53.json

# Different input types
python scripts/uniprot_protein_lookup.py --protein-id P04637 --output results/p04637.json
python scripts/alphafold_structure_lookup.py --uniprot-id P04637 --output results/p04637_structure.json
python scripts/clinical_trials_search.py --condition "breast cancer" --status "Recruiting" --output results/trials.json

# Comprehensive analysis
python scripts/comprehensive_gene_analysis.py --gene-symbol EGFR --include-structure --include-trials --output results/egfr_full.json
```

### Getting Help

Each script has comprehensive help:

```bash
python scripts/uniprot_protein_lookup.py --help
python scripts/alphafold_structure_lookup.py --help
python scripts/clinical_trials_search.py --help
```

### Python API

Each script exports a main function that can be imported:

```python
from scripts.uniprot_protein_lookup import run_uniprot_lookup

# Direct function call
result = run_uniprot_lookup(
    gene_symbol="TP53",
    species="9606",
    output_file="results/tp53.json"
)

print(f"UniProt ID: {result['result']['primaryAccession']}")
```

## For MCP Tool Wrapping (Step 6)

Each script exports a main function ready for MCP wrapping:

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

### MCP Function Signatures

```python
# UniProt
run_uniprot_lookup(gene_symbol=None, protein_id=None, protein_name=None, species=None, output_file=None, config=None, **kwargs) -> Dict[str, Any]

# AlphaFold
run_alphafold_lookup(protein_symbol=None, uniprot_id=None, species=None, output_file=None, config=None, **kwargs) -> Dict[str, Any]

# Clinical Trials
run_clinical_trials_search(condition=None, intervention=None, location=None, status=None, search_type="condition", page_size=None, output_file=None, config=None, **kwargs) -> Dict[str, Any]

# KEGG
run_kegg_analysis(gene_symbol, organism=None, include_pathways=True, output_file=None, config=None, **kwargs) -> Dict[str, Any]

# Gene Ontology
run_gene_ontology_search(gene_name=None, ontology="go", query=None, search_type="gene", size=None, exact_match=False, output_file=None, config=None, **kwargs) -> Dict[str, Any]

# Ensembl
run_ensembl_lookup(gene_symbol, species=None, output_file=None, config=None, **kwargs) -> Dict[str, Any]

# Comprehensive
run_comprehensive_analysis(gene_symbol, species=None, include_structure=False, include_trials=False, include_kegg=False, max_trials=5, delay=1.0, output_file=None, config=None, **kwargs) -> Dict[str, Any]
```

## Return Value Format

All functions return a consistent structure:

```python
{
    "result": {
        # Main data from the API/analysis
    },
    "output_file": "path/to/saved/file.json",  # if output_file provided
    "metadata": {
        "input_parameters": {...},
        "execution_info": {...},
        "timestamp": "2026-06-05T13:30:00",
        "config": {...}
    }
}
```

## Error Handling

Functions return error information rather than raising exceptions:

```python
# Successful result
{
    "result": {"primaryAccession": "P04637", ...},
    "output_file": "results/tp53.json",
    "metadata": {...}
}

# Error result
{
    "result": None,
    "error": "Gene symbol not found in UniProt",
    "output_file": None,
    "metadata": {...}
}
```

For MCP tools, check for errors:

```python
@mcp.tool()
def uniprot_lookup(gene_symbol: str) -> dict:
    result = run_uniprot_lookup(gene_symbol=gene_symbol)
    
    if "error" in result:
        raise ValueError(result["error"])
    
    return result["result"]
```

## Dependencies

### External Dependencies
- **requests**: HTTP client library (only external dependency)
- Standard library: `argparse`, `json`, `pathlib`, `typing`, `urllib.parse`

### No Repo Dependencies
All scripts are fully self-contained with functions inlined from:
- `patches/fix_use_case_functions.py` - 23 functions extracted and inlined
- Zero remaining dependencies on the original repo structure

## Configuration

### Config Files
Each script has an optional configuration file in `configs/`:

```bash
configs/
├── uniprot_config.json
├── alphafold_config.json  
├── clinical_trials_config.json
├── kegg_config.json
├── gene_ontology_config.json
├── ensembl_config.json
├── comprehensive_config.json
└── default_config.json
```

### Config Usage
```bash
# Use specific config
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --config configs/uniprot_config.json

# Config precedence: CLI args > config file > script defaults
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --config configs/uniprot_config.json --timeout 60
```

## Testing

All scripts have been tested and verified:

```bash
# Test basic functionality
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --output results/test.json

# Test different input types
python scripts/alphafold_structure_lookup.py --protein-symbol BRCA1 --output results/test.json
python scripts/alphafold_structure_lookup.py --uniprot-id P04637 --output results/test.json

# Test comprehensive workflow
python scripts/comprehensive_gene_analysis.py --gene-symbol EGFR --include-structure --output results/test.json
```

## Shared Library

Optional shared utilities are available in `scripts/lib/`:

- `lib/io.py`: File I/O and configuration utilities
- `lib/api_utils.py`: HTTP request and API utilities

**Note**: Scripts do not require the shared library - they are fully self-contained.

## Examples

### Quick Start Examples

```bash
# Look up protein information
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --output results/tp53_protein.json

# Get structure prediction
python scripts/alphafold_structure_lookup.py --protein-symbol TP53 --output results/tp53_structure.json

# Search clinical trials
python scripts/clinical_trials_search.py --condition "lung cancer" --status "Recruiting" --output results/lung_trials.json

# Analyze pathways
python scripts/kegg_pathways_analysis.py --gene-symbol BRCA1 --output results/brca1_kegg.json

# Search gene ontology
python scripts/gene_ontology_search.py --gene-name BRCA1 --output results/brca1_go.json

# Get genomic information
python scripts/ensembl_gene_lookup.py --gene-symbol EGFR --output results/egfr_genomic.json

# Comprehensive analysis
python scripts/comprehensive_gene_analysis.py --gene-symbol EGFR --include-structure --include-trials --include-kegg --output results/egfr_complete.json
```

### Python Integration Examples

```python
# Direct function calls
from scripts.uniprot_protein_lookup import run_uniprot_lookup
from scripts.comprehensive_gene_analysis import run_comprehensive_analysis

# Simple lookup
result = run_uniprot_lookup(gene_symbol="TP53")
protein_id = result["result"]["primaryAccession"]  # P04637

# Full analysis
analysis = run_comprehensive_analysis(
    gene_symbol="BRCA1",
    include_structure=True,
    include_trials=True
)
print(f"Ensembl ID: {analysis['result']['workflow_steps']['ensembl']['data']['id']}")
```

## Performance

### Rate Limiting
Scripts implement rate limiting to respect API limits:
- UniProt: 10 requests/second
- AlphaFold: 5 requests/second
- Clinical Trials: 3 requests/second
- KEGG: 2 requests/second
- Ensembl: 15 requests/second
- Gene Ontology: 10 requests/second

### Execution Times
Typical execution times:
- Individual lookups: 1-5 seconds
- KEGG analysis: 5-15 seconds
- Comprehensive analysis: 30-60 seconds (depending on options)

### Output Sizes
Typical output file sizes:
- UniProt: 50-300 KB
- AlphaFold: 3-300 KB  
- Clinical Trials: 2-10 KB
- KEGG: 5-15 KB
- Gene Ontology: 2-5 KB
- Ensembl: 1-2 KB
- Comprehensive: 300-500 KB

## Troubleshooting

### Common Issues

1. **Import Error**: Make sure you're in the project root directory
2. **Network Timeout**: Increase timeout in config files or CLI `--timeout`
3. **API Rate Limiting**: Increase delay between calls `--delay` 
4. **Species Not Found**: Check species ID (9606=human, 10090=mouse)
5. **Gene Not Found**: Verify gene symbol spelling and species

### Debug Mode
Add verbose output for debugging:

```bash
python scripts/uniprot_protein_lookup.py --gene-symbol INVALID_GENE 2>&1 | tee debug.log
```

### Check Dependencies
```bash
python -c "import requests; print('✓ requests available')"
python -c "from scripts.uniprot_protein_lookup import run_uniprot_lookup; print('✓ Script imports work')"
```

---

## Ready for Step 6: MCP Tool Wrapping

These scripts are designed to be easily wrapped as MCP tools. Each script provides:

✅ **Clean Function Interface**: Main functions with clear parameters and return values  
✅ **Type Annotations**: Full type hints for MCP schema generation  
✅ **Error Handling**: Structured error returns instead of exceptions  
✅ **Configuration Support**: External config file support  
✅ **No External Dependencies**: Only `requests` + standard library  
✅ **Self-Contained**: No repo dependencies  
✅ **Tested**: All functionality verified to work  

The next step is to wrap these functions as MCP tools using the `@mcp.tool()` decorator and create a proper MCP server that exposes all the biomedical database functionality.