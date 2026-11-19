# BioContext MCP - Biomedical Knowledge Integration

> A comprehensive Model Context Protocol (MCP) server providing unified access to major biomedical databases including UniProt, Ensembl, KEGG, AlphaFold, Gene Ontology, and ClinicalTrials.gov through both standalone scripts and MCP tools.

## Table of Contents
- [Overview](#overview)
- [Installation](#installation)
- [Local Usage (Scripts)](#local-usage-scripts)
- [MCP Server Installation](#mcp-server-installation)
- [Using with Claude Code](#using-with-claude-code)
- [Using with Gemini CLI](#using-with-gemini-cli)
- [Available Tools](#available-tools)
- [Examples](#examples)
- [Demo Data](#demo-data)
- [Configuration Files](#configuration-files)
- [Troubleshooting](#troubleshooting)
- [Development](#development)

## Overview

BioContext MCP provides access to 6 major biomedical databases through a unified interface, supporting both immediate processing and long-running batch operations. The system offers comprehensive coverage of protein information, genomic data, pathway analysis, structural predictions, functional annotations, and clinical trials data.

### Features
- **6 Major Databases**: UniProt, AlphaFold, KEGG, ClinicalTrials.gov, Gene Ontology, Ensembl
- **Dual Interface**: Standalone scripts + MCP server for Claude Code/Gemini CLI
- **Async Processing**: Submit long-running jobs with progress tracking
- **Batch Operations**: Process multiple genes/proteins efficiently
- **Comprehensive Workflow**: Multi-database analysis in a single operation
- **Rate Limiting**: Respectful API usage with built-in delays
- **Error Handling**: Robust error recovery and structured responses

### Directory Structure
```
biocontext_mcp/
├── README.md               # This file
├── env/                    # Conda environment
├── src/
│   └── server.py           # MCP server (14 tools)
├── scripts/
│   ├── uniprot_protein_lookup.py      # UniProt database lookup
│   ├── alphafold_structure_lookup.py  # AlphaFold structure predictions
│   ├── clinical_trials_search.py      # ClinicalTrials.gov search
│   ├── kegg_pathways_analysis.py      # KEGG pathway analysis
│   ├── gene_ontology_search.py        # Gene Ontology annotations
│   ├── ensembl_gene_lookup.py         # Ensembl genomic information
│   ├── comprehensive_gene_analysis.py # Multi-database workflow
│   └── lib/                # Shared utilities (optional)
├── examples/
│   └── data/               # Demo data files
├── configs/                # Configuration templates
└── jobs/                   # Background job storage
```

---

## Installation

### Prerequisites
- Conda or Mamba (mamba recommended for faster installation)
- Python 3.12+ (required for latest type hints)
- Internet connection (for biomedical API access)

### Quick Setup

The fastest way to get started:

```bash
# Navigate to the MCP directory
cd "$(git rev-parse --show-toplevel)"

# Use the provided quick setup script
bash quick_setup.sh
```

### Manual Installation

If you prefer step-by-step installation:

```bash
# Navigate to the project directory
cd "$(git rev-parse --show-toplevel)"

# Create conda environment (use mamba if available)
mamba create -p ./env python=3.12 -y
# or: conda create -p ./env python=3.12 -y

# Activate environment
mamba activate ./env
# or: conda activate ./env

# Install MCP dependencies (pinned, verified versions)
pip install -r requirements.txt

# Verify installation
./env/bin/python -c "from src.server import mcp; print('✓ Installation verified')"
```

---

## Local Usage (Scripts)

You can use the scripts directly without MCP for local processing. All scripts are fully independent and don't require the repository.

### Available Scripts

| Script | Description | Runtime | Example |
|--------|-------------|---------|---------|
| `uniprot_protein_lookup.py` | UniProt protein information | ~5-15 sec | Gene symbols, protein IDs |
| `alphafold_structure_lookup.py` | AlphaFold structure predictions | ~10-20 sec | Structure confidence scores |
| `clinical_trials_search.py` | ClinicalTrials.gov search | ~5-30 sec | Condition, intervention search |
| `kegg_pathways_analysis.py` | KEGG pathway analysis | ~10-30 sec | Gene-pathway mapping |
| `gene_ontology_search.py` | Gene Ontology annotations | ~5-20 sec | GO terms, ontology search |
| `ensembl_gene_lookup.py` | Ensembl gene information | ~5-15 sec | Gene ID conversion |
| `comprehensive_gene_analysis.py` | Multi-database workflow | 3-10 min | Complete gene analysis |

### Script Examples

#### UniProt Protein Lookup

```bash
# Activate environment
mamba activate ./env

# Single gene lookup
python scripts/uniprot_protein_lookup.py \
  --gene-symbol TP53 \
  --species 9606 \
  --output results/tp53.json

# Protein ID lookup
python scripts/uniprot_protein_lookup.py \
  --protein-id P04637 \
  --output results/p04637.json

# Batch processing
python scripts/uniprot_protein_lookup.py \
  --gene-file examples/data/sample_proteins.txt \
  --output results/batch_proteins.json
```

**Parameters:**
- `--gene-symbol`: Gene symbol (e.g., TP53, BRCA1)
- `--protein-id`: UniProt protein ID (e.g., P04637)
- `--protein-name`: Protein name search
- `--species`: Species taxonomy ID (default: 9606 for human)
- `--output, -o`: Output file path (JSON format)
- `--config, -c`: Configuration file (optional)
- `--gene-file`: File with one gene symbol per line (batch mode; mutually exclusive with the single-value inputs above)
- `--protein-id-file`: File with one UniProt protein ID per line (batch mode)

#### AlphaFold Structure Lookup

```bash
python scripts/alphafold_structure_lookup.py \
  --protein-symbol BRCA1 \
  --output results/brca1_structure.json

python scripts/alphafold_structure_lookup.py \
  --uniprot-id P38398 \
  --output results/brca1_by_id.json
```

**Parameters:**
- `--protein-symbol`: Gene/protein symbol
- `--uniprot-id`: UniProt protein ID
- `--species`: Species taxonomy ID (default: 9606)

#### Clinical Trials Search

```bash
python scripts/clinical_trials_search.py \
  --condition "breast cancer" \
  --status "Recruiting" \
  --page-size 20 \
  --output results/breast_cancer_trials.json

python scripts/clinical_trials_search.py \
  --intervention "immunotherapy" \
  --search-type intervention \
  --output results/immunotherapy_trials.json
```

**Parameters:**
- `--condition`: Medical condition (e.g., "breast cancer")
- `--condition-file`: File with one condition per line (batch mode)
- `--intervention`: Intervention/treatment to search for
- `--location`: Geographic location
- `--status`: Study status (e.g., "Recruiting")
- `--search-type`: `condition` | `intervention` | `location` (default: condition)
- `--page-size`: Number of results per page
- `--output, -o`: Output file path (JSON format)
- `--config, -c`: Configuration file (optional)

#### Comprehensive Gene Analysis

```bash
# Basic analysis
python scripts/comprehensive_gene_analysis.py \
  --gene-symbol EGFR \
  --output results/egfr_basic.json

# Extended analysis with all options
python scripts/comprehensive_gene_analysis.py \
  --gene-symbol BRCA1 \
  --include-structure \
  --include-trials \
  --include-kegg \
  --max-trials 10 \
  --output results/brca1_comprehensive.json
```

---

## MCP Server Installation

### Option 1: Using fastmcp (Recommended)

```bash
# Install MCP server for Claude Code (FastMCP 4.x syntax)
cd "$(git rev-parse --show-toplevel)"
mamba run -p ./env fastmcp install claude-code src/server.py --name biocontext-mcp
```

> **Note:** FastMCP 2.x took the server file as the first positional argument
> (`fastmcp install src/server.py --name X`). FastMCP 4.x requires a client
> sub-command (`fastmcp install claude-code src/server.py --name X`); with the
> old form, FastMCP 4.0.11 aborts with `Unknown command "src/server.py"`.
>
> `fastmcp install` also requires `uv` for its isolated client wrapper. If
> `uv` is unavailable, use Option 2 (`claude mcp add`) with the project
> environment; that path does not require `uv`.

### Option 2: Manual Installation for Claude Code

```bash
# Add MCP server to Claude Code
cd "$(git rev-parse --show-toplevel)"
claude mcp add biocontext-mcp -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Verify installation
claude mcp list
# Should show: biocontext-mcp: ... - ✔ Connected
# (the glyph varies by Claude Code version: ✓ in some, ✔ in others)
```

### Option 3: Configure via a JSON file

Create `.mcp.json` in the project root (Claude Code reads project-scoped MCP
servers from there; it prompts for approval the first time):

```json
{
  "mcpServers": {
    "biocontext-mcp": {
      "command": "/path/to/biocontext_mcp/env/bin/python",
      "args": ["/path/to/biocontext_mcp/src/server.py"]
    }
  }
}
```

> **Note:** do **not** put `mcpServers` in `~/.claude/settings.json` — Claude
> Code ignores it there (verified on 2.1.280: a server added to
> `settings.json` never appears in `claude mcp list`). Use `.mcp.json` for
> project scope, or `claude mcp add` (Option 2) which writes to
> `~/.claude.json`.

---

## Using with Claude Code

After installing the MCP server, you can use it directly in Claude Code conversations with natural language prompts and `@` file references.

### Quick Start

```bash
# Start Claude Code
claude
```

### Example Prompts

#### Tool Discovery
```
What tools are available from biocontext-mcp?
```

#### Basic Protein Analysis
```
Use uniprot_protein_lookup with gene_symbol "TP53" to get protein information
```

#### Structure Predictions
```
Look up AlphaFold structure predictions for BRCA1 using alphafold_structure_lookup
```

#### File-Based Input
```
Use uniprot_protein_lookup to process genes from @examples/data/sample_proteins.txt
```

#### Clinical Trials Search
```
Search for recruiting clinical trials for breast cancer using clinical_trials_search with status "Recruiting"
```

#### Long-Running Analysis (Submit API)
```
Submit comprehensive analysis for gene EGFR with structure and clinical trials included using submit_comprehensive_analysis with include_structure True and include_trials True
```

#### Job Management
```
Check the status of job abc12345 using get_job_status

Get the results of completed job abc12345 using get_job_result

Show me the execution logs for job abc12345 using get_job_log
```

#### Batch Processing
```
Submit batch UniProt lookup for genes TP53, BRCA1, and EGFR using submit_batch_uniprot_lookup

Process multiple clinical conditions from @examples/data/sample_conditions.txt using submit_batch_clinical_trials_search
```

### Using @ References

In Claude Code, use `@` to reference files and directories:

| Reference | Description |
|-----------|-------------|
| `@examples/data/sample_proteins.txt` | Reference gene list file |
| `@examples/data/sample_conditions.txt` | Reference conditions file |
| `@configs/uniprot_config.json` | Reference config file |
| `@results/` | Reference output directory |

---

## Using with Gemini CLI

### Configuration

Add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "biocontext-mcp": {
      "command": "/path/to/biocontext_mcp/env/bin/python",
      "args": ["/path/to/biocontext_mcp/src/server.py"]
    }
  }
}
```

### Example Usage

```bash
# Start Gemini CLI
gemini

# Use the same prompts as Claude Code
> What biocontext tools are available?
> Use uniprot_protein_lookup with gene_symbol "TP53"
> Submit comprehensive analysis for gene BRCA1 with all options
```

---

## Available Tools

### Quick Operations (Sync API)

These tools return results immediately (typically under 30 seconds):

| Tool | Description | Key Parameters | Runtime |
|------|-------------|----------------|---------|
| `uniprot_protein_lookup` | UniProt protein information | `gene_symbol`, `protein_id`, `species` | ~5-15 sec |
| `alphafold_structure_lookup` | AlphaFold structure predictions | `protein_symbol`, `uniprot_id` | ~10-20 sec |
| `clinical_trials_search` | ClinicalTrials.gov search | `condition`, `intervention`, `status` | ~5-30 sec |
| `kegg_pathways_analysis` | KEGG pathway analysis | `gene_symbol`, `organism`, `include_pathways` | ~10-30 sec |
| `gene_ontology_search` | Gene Ontology annotations | `gene_name`, `query`, `ontology` | ~5-20 sec |
| `ensembl_gene_lookup` | Ensembl gene information | `gene_symbol`, `species` | ~5-15 sec |

### Long-Running Tasks (Submit API)

These tools return a job_id for tracking (typically 2-10 minutes):

| Tool | Description | Key Parameters | Runtime |
|------|-------------|----------------|---------|
| `submit_comprehensive_analysis` | Multi-database gene analysis | `gene_symbol`, `include_structure`, `include_trials`, `include_kegg` | 3-10 min |
| `submit_batch_uniprot_lookup` | Batch protein lookups | `gene_symbols`, `protein_ids`, `species` | 2-5 min |
| `submit_batch_clinical_trials_search` | Batch clinical trials search | `conditions`, `status`, `max_per_condition` | 3-8 min |

### Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress and status |
| `get_job_result` | Get results when completed |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all submitted jobs |

---

## Examples

### Example 1: Single Gene Protein Analysis

**Goal:** Get comprehensive protein information for TP53

**Using Script:**
```bash
python scripts/uniprot_protein_lookup.py \
  --gene-symbol TP53 \
  --species 9606 \
  --output results/tp53.json
```

**Using MCP (in Claude Code):**
```
Use uniprot_protein_lookup to get information about the TP53 gene
```

**Expected Output:**
- UniProt ID: P04637
- Protein name: Cellular tumor antigen p53
- Function: Tumor suppressor
- Gene location and structure details

### Example 2: Structure Prediction Analysis

**Goal:** Get AlphaFold structure predictions for BRCA1

**Using Script:**
```bash
python scripts/alphafold_structure_lookup.py \
  --protein-symbol BRCA1 \
  --output results/brca1_structure.json
```

**Using MCP (in Claude Code):**
```
Look up AlphaFold structure predictions for BRCA1
```

**Expected Output:**
- AlphaFold database ID
- Confidence scores for different regions
- Structure file download links
- Associated UniProt information

### Example 3: Clinical Trials Search

**Goal:** Find recruiting breast cancer trials

**Using Script:**
```bash
python scripts/clinical_trials_search.py \
  --condition "breast cancer" \
  --status "Recruiting" \
  --page-size 20 \
  --output results/breast_cancer_trials.json
```

**Using MCP (in Claude Code):**
```
Search for recruiting breast cancer clinical trials using clinical_trials_search
```

### Example 4: Comprehensive Multi-Database Analysis

**Goal:** Complete analysis of EGFR including structure and clinical trials

**Using Script:**
```bash
python scripts/comprehensive_gene_analysis.py \
  --gene-symbol EGFR \
  --include-structure \
  --include-trials \
  --include-kegg \
  --output results/egfr_comprehensive.json
```

**Using MCP (in Claude Code):**
```
Submit comprehensive analysis for gene EGFR including structure predictions and clinical trials using submit_comprehensive_analysis with include_structure True and include_trials True
```

**Workflow:**
1. **Submit job**: Returns job_id immediately
2. **Monitor progress**: Use `get_job_status with job_id "abc123"`
3. **View logs**: Use `get_job_log with job_id "abc123"`
4. **Get results**: Use `get_job_result with job_id "abc123"` when completed

### Example 5: Batch Processing

**Goal:** Process multiple genes at once

**Using Script:**
```bash
# Create gene list file
echo -e "TP53\nBRCA1\nEGFR\nMYC" > genes.txt

# Process batch
for gene in $(cat genes.txt); do
  python scripts/uniprot_protein_lookup.py \
    --gene-symbol "$gene" \
    --output "results/${gene}.json"
done
```

**Using MCP (in Claude Code):**
```
Process genes from @examples/data/sample_proteins.txt using submit_batch_uniprot_lookup
```

### Example 6: Using Configuration Files

**Goal:** Customize API behavior with configuration

**Using Script:**
```bash
python scripts/uniprot_protein_lookup.py \
  --gene-symbol TP53 \
  --config configs/uniprot_config.json \
  --output results/tp53_custom.json
```

**Using MCP (in Claude Code):**
```
Use uniprot_protein_lookup with gene_symbol "TP53" and configuration from @configs/uniprot_config.json
```

---

## Demo Data

The `examples/data/` directory contains sample data for testing and learning:

| File | Description | Use With | Size |
|------|-------------|----------|------|
| `sample_proteins.txt` | Common gene symbols (TP53, BRCA1, EGFR, etc.) | Any protein lookup tool | 10 genes |
| `sample_uniprot_ids.txt` | Corresponding UniProt IDs | UniProt tools | 10 IDs |
| `sample_conditions.txt` | Medical conditions for clinical trials | Clinical trials tools | 10 conditions |
| `sample_genomic_regions.txt` | Human genomic coordinates | Genomic analysis | 5 regions |
| `PanglaoDB_markers_27_Mar_2020.tsv` | Cell type marker reference data | Research reference | 1.2 MB |

### Demo Data Usage

```bash
# Process sample genes
python scripts/uniprot_protein_lookup.py \
  --gene-file examples/data/sample_proteins.txt \
  --output results/sample_proteins_results.json

# Search clinical trials for sample conditions  
python scripts/clinical_trials_search.py \
  --condition-file examples/data/sample_conditions.txt \
  --status "Recruiting" \
  --output results/sample_conditions_trials.json

# Batch analysis with MCP
Use submit_batch_uniprot_lookup to process genes from @examples/data/sample_proteins.txt
```

---

## Configuration Files

The `configs/` directory contains configuration templates for customizing tool behavior:

| Config | Description | Key Settings |
|--------|-------------|--------------|
| `default_config.json` | Common settings for all tools | Timeouts, species mappings, API limits |
| `uniprot_config.json` | UniProt API configuration | Base URLs, formats, default parameters |
| `alphafold_config.json` | AlphaFold API configuration | Structure prediction settings |
| `clinical_trials_config.json` | ClinicalTrials.gov settings | Search parameters, valid statuses |
| `kegg_config.json` | KEGG API configuration | Organism codes, pathway options |
| `gene_ontology_config.json` | Gene Ontology settings | Ontology mappings, search types |
| `ensembl_config.json` | Ensembl API configuration | Species mappings, output formats |
| `comprehensive_config.json` | Multi-database workflow settings | Step configuration, error handling |

### Configuration Example

```json
{
  "default_species": "9606",
  "timeout": 30,
  "max_retries": 3,
  "delay_between_calls": 1.0
}
```

These are top-level keys read by the scripts. Do not wrap them in an
`api_settings` object; the current loaders merge the JSON object into the
script defaults directly.

### Using Configuration Files

```bash
# With scripts
python scripts/uniprot_protein_lookup.py \
  --gene-symbol TP53 \
  --config configs/uniprot_config.json

# With MCP (Claude Code)
Use uniprot_protein_lookup with gene_symbol "TP53" and config from @configs/uniprot_config.json
```

---

## Troubleshooting

### Environment Issues

**Problem:** Environment not found or activation fails
```bash
# Recreate environment
mamba create -p ./env python=3.12 -y
mamba activate ./env
pip install -r requirements.txt
```

**Problem:** Import errors
```bash
# Verify installation
./env/bin/python -c "from src.server import mcp; print('✓ Server imports OK')"

# Check script imports
./env/bin/python -c "
import sys; sys.path.append('scripts')
from uniprot_protein_lookup import run_uniprot_lookup
print('✓ Script imports OK')
"
```

### MCP Issues

**Problem:** Server not found in Claude Code
```bash
# Check MCP registration
claude mcp list | grep biocontext

# Re-add if needed
claude mcp remove biocontext-mcp
claude mcp add biocontext-mcp -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Test server startup
./env/bin/python src/server.py
# Should start without errors (use Ctrl+C to stop)
```

**Problem:** Tools not accessible
```bash
# List available tools
./env/bin/python -c "
import asyncio
from src.server import mcp
tools = asyncio.run(mcp.list_tools())
print(f'Found {len(tools)} tools:', [tool.name for tool in tools])
"
```

### API Issues

**Problem:** External API timeouts or failures
```bash
# Test UniProt API directly
curl -s "https://rest.uniprot.org/uniprotkb/search?query=gene:TP53+AND+organism_id:9606&format=json&size=1" | head

# Check network connectivity
ping rest.uniprot.org

# Use longer timeouts in configs
# Edit configs/default_config.json to increase timeout values
```

**Problem:** An upstream database returns 5xx / 429 intermittently

Every script retries transient failures automatically — connection errors,
HTTP 429 and HTTP 5xx are retried twice by default (1s, then 1.5s backoff)
by an inline `_get_with_retry()` helper. Other status codes, including 4xx,
are returned to the caller unchanged.

```bash
# Example: Ensembl's REST service occasionally returns
#   500 Server Error for https://rest.ensembl.org/lookup/symbol/...
# and recovers on the next attempt, so the run now succeeds instead of
# reporting "Ensembl: Failed".
python scripts/ensembl_gene_lookup.py --gene-symbol EGFR

# Multi-step analyses can tune the retry count through their config
# (comprehensive_gene_analysis.py reads DEFAULT_CONFIG["max_retries"]).
```

If the failure outlasts the retries, Ensembl lookups degrade instead of
failing outright: results are cached in `.cache/ensembl_lookup.json` (24h TTL,
gitignored) and a previously fetched record is served with
`"_cache": "stale"` plus a `_warning` when the live call keeps failing.

```bash
# Inspect or clear the cache
cat .cache/ensembl_lookup.json

# Force a live lookup (bypass the cache)
python scripts/ensembl_gene_lookup.py --gene-symbol EGFR --no-cache
```

Cache knobs (usable from any `--config` file): `cache_ttl_seconds`,
`cache_path`, `use_cache`.

**Problem:** KEGG access denied
```bash
# Enable DEVELOPMENT mode
export MCP_INCLUDE_KEGG=true

# Verify environment variable
echo $MCP_INCLUDE_KEGG

# Run KEGG script with development mode
python scripts/kegg_pathways_analysis.py --gene-symbol BRCA1
```

### Job Issues

**Problem:** Job stuck in pending status
```bash
# Check job directory
ls -la jobs/

# View job log for specific job
cat jobs/<job_id>/job.log

# Check job status with CLI
Use get_job_status with job_id "<job_id>" in Claude Code
```

**Problem:** Job failed with errors
```bash
# Get detailed error logs
Use get_job_log with job_id "<job_id>" and tail 100

# Cancel stuck job
Use cancel_job with job_id "<job_id>"

# List all jobs to see status
Use list_jobs to see all submitted jobs
```

### Script Issues

**Problem:** Script parameter errors
```bash
# Check script help
python scripts/uniprot_protein_lookup.py --help

# Verify required parameters
python scripts/comprehensive_gene_analysis.py --help

# Test with minimal parameters
python scripts/uniprot_protein_lookup.py --gene-symbol TP53
```

**Problem:** Output file errors
```bash
# Check output directory exists
mkdir -p results/

# Use absolute paths
python scripts/uniprot_protein_lookup.py \
  --gene-symbol TP53 \
  --output "$(pwd)/results/tp53.json"
```

---

## Development

### Running Tests

```bash
# Activate environment
mamba activate ./env

# Run integration tests
python tests/run_integration_tests.py

# Test individual scripts
python scripts/uniprot_protein_lookup.py --gene-symbol TP53 --output test.json
cat test.json | head
```

### Starting Development Server

```bash
# Run MCP server in development mode
fastmcp dev inspector src/server.py

# Or start directly
./env/bin/python src/server.py
# Use Ctrl+C to stop
```

### Adding New Tools

1. **Create or modify script** in `scripts/`
2. **Add MCP tool wrapper** in `src/server.py`
3. **Update configuration** in `configs/`
4. **Add tests** in `tests/`
5. **Update this README**

### Development Environment

- **Python Version**: 3.12+ (required for latest type hints)
- **Framework**: FastMCP 3.4.0+
- **Dependencies**: requests, loguru, pydantic
- **Code Style**: Follow PEP 8, use type annotations

---

## Production Notes

### Performance Considerations
- **Sync tools**: Use for interactive queries (< 30 seconds)
- **Submit tools**: Use for batch processing or long operations (> 1 minute)
- **Rate limiting**: All tools respect external API limits
- **Caching**: Results optionally saved to files for reuse
- **Job management**: Handles multiple background jobs safely

### API Dependencies
- **UniProt REST API**: Protein database queries
- **AlphaFold API**: Structure prediction data  
- **ClinicalTrials.gov API**: Clinical trials information
- **KEGG REST API**: Pathway and metabolic data (licensing restrictions)
- **QuickGO/OLS APIs**: Gene Ontology and biological ontologies
- **Ensembl REST API**: Genomic and transcript information

### Security & Compliance
- **No API Keys Required**: All APIs use public endpoints
- **Rate Limiting**: Respectful usage patterns implemented
- **Data Privacy**: No user data stored permanently
- **KEGG Licensing**: Academic/research use only (commercial use requires license)

---

## License

This project integrates with multiple biomedical databases and APIs. Please respect the terms of service and licensing requirements of each database:

- **UniProt**: CC BY (4.0)
- **AlphaFold**: CC BY (4.0) 
- **ClinicalTrials.gov**: Public domain
- **KEGG**: Academic use free, commercial use requires license
- **Gene Ontology**: CC BY (4.0)
- **Ensembl**: Apache License 2.0

## Credits

Based on [knowledgebase-mcp](https://github.com/coderabbitai/knowledgebase-mcp) by CodeRabbit AI, adapted and extended for comprehensive biomedical research applications.

---

*Generated: June 5, 2026 (generation-time environment)*  
*Generated with: Python 3.12.12, FastMCP 2.13.1*  
*Supported floor: Python 3.12+, FastMCP 3.4.0+ (see Development Environment)*  
*Tools: 14 MCP tools, 7 standalone scripts*  
*Coverage: 6 major biomedical databases*
