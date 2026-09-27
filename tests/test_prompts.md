# MCP Integration Test Prompts

This file contains test prompts for validating the biocontext-mcp server integration with Claude Code and Gemini CLI.

## Tool Discovery Tests

### Prompt 1: List All Tools
"What MCP tools are available from biocontext-mcp? Give me a brief description of each."

**Expected Response**: Should list all 14 tools with descriptions:
- 5 Job management tools (get_job_status, get_job_result, get_job_log, cancel_job, list_jobs)
- 6 Synchronous tools (uniprot_protein_lookup, alphafold_structure_lookup, clinical_trials_search, kegg_pathways_analysis, gene_ontology_search, ensembl_gene_lookup)
- 3 Submit tools (submit_comprehensive_analysis, submit_batch_uniprot_lookup, submit_batch_clinical_trials_search)

### Prompt 2: Tool Details
"Explain how to use the uniprot_protein_lookup tool, including all parameters."

**Expected Response**: Should detail all parameters for uniprot_protein_lookup including gene_symbol, protein_id, protein_name, species, output_file.

## Sync Tool Tests

### Prompt 3: Basic UniProt Lookup
"Use uniprot_protein_lookup with gene_symbol='TP53' and species='9606'"

**Expected Response**: Should return protein information for human TP53 (P53_HUMAN/P04637)

### Prompt 4: AlphaFold Structure Lookup
"Look up AlphaFold structure for protein_symbol='BRCA1'"

**Expected Response**: Should return AlphaFold structure information for BRCA1

### Prompt 5: Clinical Trials Search
"Search clinical trials for condition='breast cancer' with status='Recruiting'"

**Expected Response**: Should return list of recruiting breast cancer trials

### Prompt 6: KEGG Pathways Analysis
"Analyze KEGG pathways for gene_symbol='EGFR' with include_pathways=true"

**Expected Response**: Should return EGFR gene information and associated pathways

### Prompt 7: Gene Ontology Search
"Search Gene Ontology for gene_name='MYC' with ontology='go' and search_type='gene'"

**Expected Response**: Should return GO annotations for MYC

### Prompt 8: Ensembl Gene Lookup
"Look up Ensembl information for gene_symbol='KRAS'"

**Expected Response**: Should return Ensembl gene ID and genomic information for KRAS

### Prompt 9: Error Handling - Invalid Gene
"Try uniprot_protein_lookup with gene_symbol='INVALIDGENE123'"

**Expected Response**: Should return error message about gene not found

### Prompt 10: Error Handling - Invalid Parameters
"Use clinical_trials_search with invalid_param='test'"

**Expected Response**: Should return error about invalid parameter

## Submit API Tests (Long-Running Tasks)

### Prompt 11: Submit Comprehensive Analysis
"Submit a comprehensive analysis for gene_symbol='TP53' with include_structure=true and include_trials=true"

**Expected Response**: 
```json
{
  "status": "submitted",
  "job_id": "<8-char-id>",
  "message": "Job submitted. Use get_job_status('<job_id>') to check progress."
}
```

### Prompt 12: Check Job Status
"Check the status of job '<job_id_from_prompt_11>'"

**Expected Response**: Job status with submitted_at, started_at, and current status

### Prompt 13: Get Job Logs
"Show me the last 20 lines of logs for job '<job_id>'"

**Expected Response**: Recent log entries from job execution

### Prompt 14: Get Job Results (when completed)
"Get the results for job '<job_id>' once it's completed"

**Expected Response**: Complete analysis results in JSON format

### Prompt 15: List All Jobs
"List all submitted jobs with their current status"

**Expected Response**: List of all jobs with job_id, job_name, status, submitted_at

### Prompt 16: Submit Batch UniProt Lookup
"Submit batch UniProt lookup for gene_symbols=['TP53', 'BRCA1', 'EGFR']"

**Expected Response**: Batch job submission confirmation

### Prompt 17: Submit Batch Clinical Trials
"Submit batch clinical trials search for conditions=['breast cancer', 'lung cancer', 'diabetes']"

**Expected Response**: Batch job submission confirmation

### Prompt 18: Cancel Job
"Cancel the running job '<job_id>'"

**Expected Response**: Job cancellation confirmation

## Batch Processing Tests

### Prompt 19: Multiple Gene Analysis
"Submit comprehensive analysis for multiple genes: TP53, BRCA1, EGFR"

**Expected Response**: Should handle multiple gene symbols in batch

### Prompt 20: Batch Results Retrieval
"Get all results from the batch job '<batch_job_id>'"

**Expected Response**: Results for all processed items

## End-to-End Scenarios

### Prompt 21: Full Protein Analysis Workflow
"I want to analyze the protein TP53. First, get its UniProt information, then look up its AlphaFold structure, and finally search for related clinical trials."

**Expected Flow**:
1. Execute uniprot_protein_lookup for TP53
2. Execute alphafold_structure_lookup for TP53
3. Execute clinical_trials_search for conditions related to TP53/p53

### Prompt 22: Gene Pathway Analysis
"Analyze the gene BRCA1: get its Ensembl information, KEGG pathways, and Gene Ontology annotations."

**Expected Flow**:
1. Execute ensembl_gene_lookup for BRCA1
2. Execute kegg_pathways_analysis for BRCA1
3. Execute gene_ontology_search for BRCA1

### Prompt 23: Comparative Analysis
"Compare TP53 and BRCA1: get UniProt information for both and summarize the key differences."

**Expected Flow**:
1. Execute uniprot_protein_lookup for TP53
2. Execute uniprot_protein_lookup for BRCA1
3. Provide comparison summary

### Prompt 24: Long-Running with Progress Tracking
"Submit a comprehensive analysis for EGFR including structure and trials. Check the progress every 30 seconds until it completes, then show me the final results."

**Expected Flow**:
1. Submit comprehensive analysis job
2. Periodically check job status
3. Retrieve final results when completed

### Prompt 25: Error Recovery Scenario
"Submit a structure prediction analysis. If it fails, show me the error log and suggest what might be wrong."

**Expected Flow**:
1. Submit job that might fail
2. Check job status and detect failure
3. Retrieve error logs and provide analysis

## Performance Tests

### Prompt 26: Rapid Sequential Calls
"Quickly look up UniProt information for these genes one by one: TP53, BRCA1, EGFR, MYC"

**Expected Result**: All calls should complete within reasonable time (<2 min total)

### Prompt 27: Concurrent Batch Processing
"Submit these three batch jobs simultaneously:
1. Batch UniProt lookup for ['TP53', 'BRCA1']
2. Batch clinical trials for ['breast cancer', 'lung cancer'] 
3. Comprehensive analysis for 'EGFR'"

**Expected Result**: All jobs should be accepted and run concurrently

## Edge Cases and Stress Tests

### Prompt 28: Empty Parameters
"Run uniprot_protein_lookup with no parameters"

**Expected Response**: Should return error about missing required parameters

### Prompt 29: Very Long Gene List
"Submit batch UniProt lookup for a list of 20 gene symbols"

**Expected Response**: Should handle large batch appropriately

### Prompt 30: Non-existent Job ID
"Check status of job 'nonexistent123'"

**Expected Response**: Should return error about job not found

## Success Criteria

For each test category:

**Tool Discovery**: ✅ All tools listed correctly, parameters explained
**Sync Tools**: ✅ All 6 sync tools execute and return valid data
**Submit API**: ✅ Full workflow (submit → status → log → result → cancel) works
**Batch Processing**: ✅ Multiple inputs processed correctly
**End-to-End**: ✅ Complex workflows execute successfully
**Performance**: ✅ Response times reasonable (<30s sync, proper async handling)
**Error Handling**: ✅ Invalid inputs return helpful error messages
**Edge Cases**: ✅ Boundary conditions handled gracefully

## Notes for Testing

- Use actual gene symbols from examples/data/sample_proteins.txt
- Use real UniProt IDs from examples/data/sample_uniprot_ids.txt  
- Use valid conditions from examples/data/sample_conditions.txt
- Save all test outputs to results/ directory for analysis
- Document any failures or unexpected behavior
- Test both success and failure scenarios