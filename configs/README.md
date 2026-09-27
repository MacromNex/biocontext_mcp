# Configuration Files

This directory contains configuration files for all the clean MCP scripts.

## Config Files

| Config File | Script | Description |
|-------------|--------|-------------|
| `default_config.json` | All scripts | Common default settings |
| `uniprot_config.json` | `uniprot_protein_lookup.py` | UniProt API settings |
| `alphafold_config.json` | `alphafold_structure_lookup.py` | AlphaFold API settings |
| `clinical_trials_config.json` | `clinical_trials_search.py` | ClinicalTrials.gov settings |
| `kegg_config.json` | `kegg_pathways_analysis.py` | KEGG API settings |
| `gene_ontology_config.json` | `gene_ontology_search.py` | GO/OLS API settings |
| `ensembl_config.json` | `ensembl_gene_lookup.py` | Ensembl API settings |
| `comprehensive_config.json` | `comprehensive_gene_analysis.py` | Multi-API workflow settings |

## Usage

### Using a Config File

Pass the config file to any script using the `--config` option:

```bash
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --config configs/uniprot_config.json
```

### Custom Configuration

You can create custom config files by copying and modifying existing ones:

```bash
cp configs/uniprot_config.json configs/my_uniprot_config.json
# Edit configs/my_uniprot_config.json
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --config configs/my_uniprot_config.json
```

### Config Structure

All config files follow this structure:

```json
{
  "_description": "Human-readable description",
  "_source": "Original script this was extracted from",
  
  "api": {
    "base_url": "API endpoint URL",
    "timeout": 30
  },
  
  "defaults": {
    "parameter": "default_value"
  },
  
  "output": {
    "format": "json",
    "include_metadata": true
  }
}
```

### Merging Configs

Scripts merge configurations in this order:
1. Built-in defaults from the script
2. Config file (if provided)
3. CLI arguments (override everything)

## Species Configuration

The `default_config.json` contains a comprehensive species mapping that can be used across all scripts:

```json
"species": {
  "mappings": {
    "9606": {"name": "human", "scientific": "Homo sapiens", "kegg": "hsa"},
    "10090": {"name": "mouse", "scientific": "Mus musculus", "kegg": "mmu"}
  }
}
```

## API Limits

Each config file contains appropriate rate limits and timeouts for the respective APIs:

- **UniProt**: 10 requests/second, 30s timeout
- **AlphaFold**: 5 requests/second, 30s timeout  
- **Ensembl**: 15 requests/second, 30s timeout
- **ClinicalTrials.gov**: 3 requests/second, 30s timeout
- **KEGG**: 2 requests/second, 30s timeout
- **QuickGO/OLS**: 10 requests/second, 30s timeout

## Environment-Specific Configs

For different environments (development, production), create environment-specific configs:

```bash
configs/
├── dev_comprehensive_config.json    # Development settings
├── prod_comprehensive_config.json   # Production settings
└── test_comprehensive_config.json   # Testing settings
```

Example development config with faster timeouts:

```json
{
  "api_endpoints": {
    "uniprot_base_url": "https://rest.uniprot.org/uniprotkb/search"
  },
  "defaults": {
    "timeout": 10,
    "delay_between_calls": 0.1
  }
}
```

## Validation

All config files are valid JSON and can be validated:

```bash
# Validate a config file
python -m json.tool configs/uniprot_config.json
```

## For MCP Tool Wrapping

These configurations are designed to be easily used when wrapping the scripts as MCP tools in Step 6. The MCP tool can:

1. Load the appropriate config file for each tool
2. Allow users to override settings via MCP parameters
3. Maintain consistent behavior across different MCP implementations