# BioContext MCP

**Biomedical knowledge lookup across UniProt, AlphaFold DB, KEGG, ClinicalTrials.gov, Gene Ontology, and Ensembl via Docker**

An MCP (Model Context Protocol) server that gives unified access to six public biomedical databases, with quick lookups plus background jobs for batch and multi-database analyses:
- Look up protein information from UniProt by gene symbol or accession
- Retrieve AlphaFold structure predictions
- Search clinical trials on ClinicalTrials.gov
- Analyze KEGG pathways, Gene Ontology annotations, and Ensembl gene records
- Run comprehensive multi-database gene analyses and batch lookups as background jobs

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/biocontext_mcp:latest
claude mcp add biocontext -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/biocontext_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/biocontext_mcp.git
cd biocontext_mcp
docker build -t biocontext_mcp:latest .
claude mcp add biocontext -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` biocontext_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.

The server only calls public web APIs (UniProt, AlphaFold DB, KEGG, ClinicalTrials.gov, QuickGO, Ensembl), so the container needs outbound network access.

**Requirements:**
- Docker
- Outbound network access from the container
- Claude Code installed
- Git (for Approach 2, to clone the repository)

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'biocontext' in the output
```

In Claude Code, you can now use all 14 BioContext tools:
- `uniprot_protein_lookup` — Look up protein information from UniProt database
- `alphafold_structure_lookup` — Look up AlphaFold protein structure predictions
- `clinical_trials_search` — Search clinical trials from ClinicalTrials.gov database
- `kegg_pathways_analysis` — Analyze KEGG pathways and gene information
- `gene_ontology_search` — Search Gene Ontology and other biological ontologies
- `ensembl_gene_lookup` — Look up Ensembl gene identifiers and genomic information
- `submit_comprehensive_analysis` — Submit comprehensive multi-database gene analysis for background processing
- `submit_batch_uniprot_lookup` — Submit batch UniProt protein lookup for multiple genes/proteins
- `submit_batch_clinical_trials_search` — Submit batch clinical trials search for multiple conditions
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts for each database
  - MCP server installation options and Gemini CLI configuration
  - Available tools with key parameters and runtimes
  - Example workflows, demo data, and configuration files
  - Troubleshooting, development, and production notes (API dependencies, rate limits)

---

## Usage Examples

Once registered, you can use the BioContext tools directly in Claude Code. Here are some common workflows:

### Example 1: Protein Lookup by Gene Symbol

```
Use uniprot_protein_lookup to get the UniProt entry for the human gene TP53 and summarize its function, length, and subcellular location.
```

### Example 2: Protein Lookup by Accession

```
Look up UniProt accession P04637 with uniprot_protein_lookup and tell me whether it is a reviewed Swiss-Prot entry and what its recommended protein name is.
```

### Example 3: Comprehensive Gene Analysis

```
Submit a comprehensive analysis for BRCA1 using submit_comprehensive_analysis with include_structure, include_trials, and include_kegg enabled, saving output to /path/to/results/. Track it with get_job_status and summarize the result from get_job_result when it completes.
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**Lookups fail or time out?**
- All tools call public web APIs; make sure the container has outbound network access. Remote services may rate-limit or be temporarily unavailable, so retry after a short wait.

**Output files missing after the job finishes?**
- Files written to default paths inside the container are lost when it exits. Pass an absolute `output_dir` under your mounted project directory.

---

## License

Based on [knowledgebase-mcp](https://github.com/biocontext-ai/knowledgebase-mcp) — Apache 2.0

Data retrieved from the underlying databases is subject to each provider's terms: UniProt, AlphaFold DB, and Gene Ontology (CC BY 4.0), ClinicalTrials.gov (public domain), KEGG (free for academic use; commercial use requires a license), Ensembl (Apache 2.0).
