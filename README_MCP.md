# biocontext-mcp MCP Server

MCP server providing comprehensive biological data analysis tools for gene and protein research.

## Overview

This MCP server integrates multiple biological databases and analysis tools into a unified interface for LLMs:
- **UniProt** protein information lookup
- **AlphaFold** structure predictions
- **ClinicalTrials.gov** clinical trials search
- **KEGG** pathways and gene analysis
- **Gene Ontology** and ontology search
- **Ensembl** gene identifiers and genomic data
- **Comprehensive Analysis** multi-database workflows

## Installation

### Prerequisites
- Python 3.12+
- `fastmcp` and `loguru` packages

```bash
# Install dependencies
pip install fastmcp loguru requests

# Clone/setup the project (if needed)
# Project structure should include scripts/ and src/ directories
```

### Setup
```bash
# Test the server starts
fastmcp dev inspector src/server.py

# The server should start and show available tools
```

## Usage

### With Claude Desktop

Add to your Claude Desktop configuration:

```json
{
  "mcpServers": {
    "biocontext-mcp": {
      "command": "python3",
      "args": ["src/server.py"],
      "cwd": "/path/to/your/biocontext_mcp/directory"
    }
  }
}
```

### With Claude Code (fastmcp CLI)

```bash
# Install for Claude Code
fastmcp install claude-code src/server.py

# Or run development server
fastmcp dev inspector src/server.py
```

## Available Tools

### Quick Operations (Immediate Results)

| Tool | Purpose | Example Usage |
|------|---------|---------------|
| `uniprot_protein_lookup` | Get protein information | Gene symbol "TP53" or protein ID "P04637" |
| `alphafold_structure_lookup` | Get structure predictions | Protein symbol "BRCA1" |
| `clinical_trials_search` | Find clinical trials | Condition "breast cancer", status "Recruiting" |
| `kegg_pathways_analysis` | Analyze gene pathways | Gene symbol "EGFR" |
| `gene_ontology_search` | Search GO terms | Gene name "BRCA1" or query "cell death" |
| `ensembl_gene_lookup` | Get genomic information | Gene symbol "TP53" |

### Long-Running Operations (Background Jobs)

| Tool | Purpose | Estimated Time |
|------|---------|----------------|
| `submit_comprehensive_analysis` | Multi-database gene analysis | 3-10 minutes |
| `submit_batch_uniprot_lookup` | Batch protein lookups | 2-5 minutes |
| `submit_batch_clinical_trials_search` | Batch clinical trials search | 3-8 minutes |

### Job Management

| Tool | Purpose |
|------|---------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get completed results |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

## Example Workflows

### Single Gene Analysis
```
1. "Use uniprot_protein_lookup with gene_symbol 'TP53'"
   → Get basic protein information (~5 seconds)

2. "Use alphafold_structure_lookup with protein_symbol 'TP53'"
   → Get structure prediction data (~10 seconds)

3. "Use ensembl_gene_lookup with gene_symbol 'TP53'" 
   → Get genomic location and details (~5 seconds)
```

### Comprehensive Research
```
1. "Use submit_comprehensive_analysis with gene_symbol 'BRCA1', include_structure True, include_trials True"
   → Returns: job_id for tracking

2. "Use get_job_status with the job_id from step 1"
   → Monitor progress: pending → running → completed

3. "Use get_job_result with the job_id"
   → Get complete multi-database analysis results
```

### Batch Processing
```
1. "Use submit_batch_uniprot_lookup with gene_symbols ['TP53', 'BRCA1', 'EGFR', 'MYC']"
   → Process multiple genes in background

2. "Use get_job_status to monitor the batch job"
   → Track progress of all lookups

3. "Use get_job_result to get all protein information"
   → Retrieve results for all genes when completed
```

### Clinical Research
```
1. "Use clinical_trials_search with condition 'lung cancer' and status 'Recruiting'"
   → Find current recruiting trials (~10 seconds)

2. "Use submit_batch_clinical_trials_search with conditions ['lung cancer', 'breast cancer', 'prostate cancer']"
   → Comprehensive multi-condition search in background
```

## Key Features

### Fast Interactive Tools
- **Immediate Results**: Most single-gene queries return results in 5-30 seconds
- **Structured Data**: All tools return consistent JSON format
- **Error Handling**: Clear error messages with actionable guidance

### Background Processing
- **Long-Running Jobs**: Submit complex analyses that run in background
- **Progress Monitoring**: Real-time job status and log monitoring
- **Batch Operations**: Process multiple genes/conditions efficiently

### Comprehensive Coverage
- **Multiple Databases**: UniProt, AlphaFold, KEGG, GO, Ensembl, ClinicalTrials.gov
- **Cross-Referenced Data**: Comprehensive analysis links data across sources
- **Rate Limiting**: Built-in delays respect API rate limits

### LLM Optimized
- **Rich Descriptions**: Each tool has detailed description for AI understanding
- **Example-Heavy**: Extensive examples for proper usage
- **Parameter Validation**: Clear parameter requirements and defaults

## Error Handling

All tools return structured error responses:
```json
{
  "status": "error", 
  "error": "Description of the problem",
  "details": "Additional context if available"
}
```

Common error types:
- **Invalid parameters**: Missing required fields or invalid values
- **API timeouts**: External service unavailable (retry later)
- **No results found**: Query returned no matches (try different terms)
- **Job not found**: Invalid job_id (check with list_jobs)

## Data Sources

This server queries the following external APIs:
- **UniProt REST API** - Protein sequences and annotations
- **AlphaFold Database API** - Protein structure predictions
- **ClinicalTrials.gov API** - Clinical studies and trials
- **KEGG REST API** - Metabolic pathways and gene information  
- **QuickGO API** - Gene Ontology annotations
- **Ontology Lookup Service (OLS)** - Biological ontologies
- **Ensembl REST API** - Genomic data and gene identifiers

## Development

### File Structure
```
biocontext_mcp/
├── src/
│   ├── server.py              # Main MCP server
│   └── jobs/
│       ├── __init__.py
│       └── manager.py         # Job queue management
├── scripts/                   # Standalone analysis scripts
│   ├── uniprot_protein_lookup.py
│   ├── alphafold_structure_lookup.py
│   ├── clinical_trials_search.py
│   ├── kegg_pathways_analysis.py
│   ├── gene_ontology_search.py
│   ├── ensembl_gene_lookup.py
│   ├── comprehensive_gene_analysis.py
│   └── lib/                   # Shared utilities
├── configs/                   # Configuration files
├── tests/                     # Test suites
├── examples/                  # Example data and usage
└── reports/                   # Documentation and reports
```

### Adding New Tools

1. **Create/modify script** in `scripts/` with `run_*` function
2. **Add MCP tool** in `src/server.py` (sync or submit)
3. **Update documentation** in `reports/step6_mcp_tools.md`
4. **Add tests** to verify functionality

### Running Tests

```bash
# Test direct tool functions
python3 tests/test_direct_tools.py

# Test server startup
fastmcp dev inspector src/server.py
```

## License

This project includes code and data from multiple sources. See individual script headers for specific licensing information.

## Contributing

1. All tools should return structured JSON responses
2. Use type hints for all function parameters
3. Include comprehensive docstrings for LLM understanding
4. Test with real biological data before submitting
5. Update documentation with examples and usage patterns

## Support

For issues or questions:
1. Check the error message and documentation
2. Verify external API availability (UniProt, Ensembl, etc.)
3. Test individual scripts in `scripts/` directory
4. Check job logs with `get_job_log` for background operations

---

**Last Updated**: June 5, 2026  
**MCP Server Version**: 1.0.0  
**Total Tools**: 11 (6 sync + 3 submit + 5 job management)  
**Python Version**: 3.12+  
**FastMCP Version**: 3.4.0+