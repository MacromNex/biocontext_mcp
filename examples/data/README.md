# BioContext MCP Example Data

This directory contains sample data files for testing the BioContext MCP use cases.

## Data Files

### Gene and Protein Data
- **sample_proteins.txt** - Common gene symbols for testing (TP53, BRCA1, etc.)
- **sample_uniprot_ids.txt** - Corresponding UniProt protein IDs
- **sample_genomic_regions.txt** - Human genomic coordinates for Ensembl queries

### Clinical Data
- **sample_conditions.txt** - Medical conditions for ClinicalTrials.gov searches

### Reference Data
- **PanglaoDB_markers_27_Mar_2020.tsv** - Cell type marker genes from PanglaoDB

## Usage Examples

Use these data files with the example scripts:

```bash
# UniProt lookup for multiple genes
python examples/use_case_1_uniprot_protein_lookup.py --gene-file examples/data/sample_proteins.txt

# Batch Ensembl gene lookup
python examples/use_case_6_ensembl_gene_lookup.py --gene-file examples/data/sample_proteins.txt

# Clinical trials search
python examples/use_case_4_clinical_trials_search.py --condition-file examples/data/sample_conditions.txt
```

## Data Sources

- Gene symbols and UniProt IDs represent well-studied human genes
- Genomic regions correspond to major cancer genes (TP53, BRCA1, etc.)
- Medical conditions are common diseases with active clinical research
- PanglaoDB data is from the official database release