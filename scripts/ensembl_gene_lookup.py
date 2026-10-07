#!/usr/bin/env python3
"""
Script: ensembl_gene_lookup.py
Description: Convert gene symbols to Ensembl gene identifiers and retrieve genomic information

Original Use Case: examples/use_case_6_ensembl_gene_lookup.py
Dependencies Removed: Inlined get_ensembl_id_from_gene_symbol from patches/fix_use_case_functions.py

Usage:
    python scripts/ensembl_gene_lookup.py --gene-symbol <gene> --output <output_file>

Example:
    python scripts/ensembl_gene_lookup.py --gene-symbol BRCA1 --output results/brca1_ensembl.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any
import requests
import time

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
def _get_with_retry(url, *, max_retries: int = 2, backoff: float = 1.5, **kwargs):
    """GET with retries on transient failures (connection errors, 429, 5xx).

    Drop-in replacement for requests.get(): a non-retryable response is
    returned unchanged, so the caller's own raise_for_status() logic still
    applies.
    """
    delay = 1.0
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            response = requests.get(url, **kwargs)
            status = response.status_code
            if status < 500 and status != 429:
                return response
            last_error = requests.HTTPError(
                f"{status} {response.reason} for url: {response.url}"
            )
        except requests.RequestException as exc:
            last_error = exc
        if attempt < max_retries:
            time.sleep(delay)
            delay *= backoff
    raise last_error


# ---------------------------------------------------------------------------
# Ensembl result cache
#
# Ensembl's REST service intermittently returns 5xx. The retry helper absorbs
# short blips; this cache lets a previously fetched result be reused while it
# is fresh and, when the live lookup fails outright, be served explicitly as
# a stale fallback (marked ``_cache`` = hit | miss | stale). Failures are
# never cached.
# ---------------------------------------------------------------------------
DEFAULT_CACHE_TTL_SECONDS = 86400
DEFAULT_CACHE_PATH = Path(__file__).resolve().parent.parent / ".cache" / "ensembl_lookup.json"


def _cache_load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return {}


def _cache_store(path, cache):
    try:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(cache, indent=2))
        tmp.replace(target)
    except OSError:
        pass


def cached_ensembl_lookup(cache_key, fetch, config=None):
    """Call ``fetch()`` through a TTL cache, with stale fallback on failure."""
    config = config or {}
    use_cache = config.get("use_cache", True)
    ttl = config.get("cache_ttl_seconds", DEFAULT_CACHE_TTL_SECONDS)
    cache_path = config.get("cache_path", DEFAULT_CACHE_PATH)

    cache = _cache_load(cache_path) if use_cache else {}
    entry = cache.get(cache_key) if use_cache else None

    if entry and (time.time() - entry.get("stored_at", 0)) <= ttl:
        data = dict(entry["data"])
        data["_cache"] = "hit"
        return data

    failure = None
    try:
        data = fetch()
        if isinstance(data, dict) and "error" in data:
            failure = str(data["error"])
        else:
            if use_cache:
                cache[cache_key] = {"stored_at": time.time(), "data": data}
                _cache_store(cache_path, cache)
            result = dict(data) if isinstance(data, dict) else {"data": data}
            result["_cache"] = "miss"
            return result
    except Exception as exc:
        failure = str(exc)

    if entry:
        stale = dict(entry["data"])
        stale["_cache"] = "stale"
        stale["_warning"] = f"live lookup failed ({failure}); served cached result"
        return stale
    return {"error": f"Exception occurred: {failure}"}


DEFAULT_CONFIG = {
    "base_url": "https://rest.ensembl.org/lookup/symbol",
    "default_species_id": "9606",  # Human taxonomy ID
    "default_species_name": "human",
    "timeout": 30,
    "headers": {"Content-Type": "application/json"}
}

# Species mapping
SPECIES_MAP = {
    "9606": "human",
    "10090": "mouse",
    "human": "human",
    "mouse": "mouse"
}

# ==============================================================================
# Core Function (inlined from patches/fix_use_case_functions.py)
# ==============================================================================
def get_ensembl_id_from_gene_symbol(
    gene_symbol: str,
    species: str = "9606",
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Get Ensembl ID from gene symbol.

    Inlined from patches/fix_use_case_functions.py to minimize dependencies.

    Args:
        gene_symbol: Gene symbol to look up (e.g., BRCA1)
        species: Species taxonomy ID or name (default: 9606 for human)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)

    Returns:
        Dict containing Ensembl information or error details
    """
    config = {**DEFAULT_CONFIG, **(config or {})}

    # Convert species ID to species name
    species_name = SPECIES_MAP.get(species, config["default_species_name"])
    base_url = f"{config['base_url']}/{species_name}/{gene_symbol}"

    def _fetch():
        response = _get_with_retry(
            base_url,
            headers=config["headers"],
            timeout=config["timeout"]
        )
        response.raise_for_status()
        return response.json()

    return cached_ensembl_lookup(f"{species_name}:{gene_symbol}", _fetch, config)


# ==============================================================================
# Helper Functions
# ==============================================================================
def parse_ensembl_result(ensembl_data: Dict[str, Any]) -> Dict[str, Any]:
    """Parse and clean Ensembl response data."""
    if "error" in ensembl_data:
        return ensembl_data

    # Extract key information
    parsed = {
        "gene_id": ensembl_data.get("id", ""),
        "gene_symbol": ensembl_data.get("display_name", ""),
        "gene_description": ensembl_data.get("description", ""),
        "biotype": ensembl_data.get("biotype", ""),
        "species": ensembl_data.get("species", ""),
        "assembly_name": ensembl_data.get("assembly_name", ""),
        "genomic_location": {
            "chromosome": ensembl_data.get("seq_region_name", ""),
            "start": ensembl_data.get("start", 0),
            "end": ensembl_data.get("end", 0),
            "strand": ensembl_data.get("strand", 0)
        },
        "canonical_transcript": ensembl_data.get("canonical_transcript", ""),
        "source": ensembl_data.get("source", ""),
        "version": ensembl_data.get("version", 0)
    }

    # Calculate gene length
    if parsed["genomic_location"]["start"] and parsed["genomic_location"]["end"]:
        length = abs(parsed["genomic_location"]["end"] - parsed["genomic_location"]["start"]) + 1
        parsed["genomic_location"]["length"] = length

    return parsed


# ==============================================================================
# Main Function (main logic extracted from use case)
# ==============================================================================
def run_ensembl_lookup(
    gene_symbol: str,
    species: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for Ensembl gene ID lookup.

    Args:
        gene_symbol: Gene symbol to look up (e.g., BRCA1)
        species: Species taxonomy ID or name (default: 9606 for human)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Ensembl gene information
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_ensembl_lookup(gene_symbol="BRCA1")
        >>> print(result['result']['gene_id'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    if species is None:
        species = config["default_species_id"]

    # Validate inputs
    if not gene_symbol:
        raise ValueError("Gene symbol must be provided")

    # Get Ensembl information
    ensembl_result = get_ensembl_id_from_gene_symbol(
        gene_symbol=gene_symbol,
        species=species,
        config=config
    )

    if "error" in ensembl_result:
        raise RuntimeError(f"Ensembl lookup failed: {ensembl_result['error']}")

    # Parse and clean the result
    parsed_result = parse_ensembl_result(ensembl_result)

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "result": parsed_result,
            "raw_ensembl_data": ensembl_result,
            "metadata": {
                "gene_symbol": gene_symbol,
                "species": species,
                "timestamp": __import__('datetime').datetime.now().isoformat(),
                "config": config
            }
        }

        with open(output_path, 'w') as f:
            json.dump(output_data, f, indent=2)

    return {
        "result": parsed_result,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "gene_symbol": gene_symbol,
            "species": species,
            "ensembl_id": parsed_result.get("gene_id", ""),
            "config": config
        }
    }


# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--gene-symbol",
        required=True,
        help="Gene symbol to look up (e.g., BRCA1, TP53)"
    )
    parser.add_argument(
        "--species",
        default="9606",
        help="Species taxonomy ID or name (default: 9606 for human)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format)"
    )
    parser.add_argument(
        "--config", "-c",
        help="Config file (JSON)"
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Bypass the local Ensembl result cache (forces a live lookup)"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30)"
    )
    parser.add_argument(
        "--include-raw",
        action="store_true",
        help="Include raw Ensembl response in output"
    )

    args = parser.parse_args()

    # Load config if provided
    config = None
    if args.config:
        try:
            with open(args.config) as f:
                config = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"❌ Error: cannot read --config {args.config}: {e}", file=sys.stderr)
            sys.exit(1)

    # Override config with CLI arguments
    cli_config = {
        "timeout": args.timeout,
        "use_cache": not args.no_cache
    }

    try:
        # Run
        result = run_ensembl_lookup(
            gene_symbol=args.gene_symbol,
            species=args.species,
            output_file=args.output,
            config=config,
            **cli_config
        )

        print(f"✅ Success: Ensembl lookup completed")
        if result.get('output_file'):
            print(f"📄 Output saved: {result['output_file']}")

        # Print key result info
        gene_info = result['result']
        print(f"🧬 Gene Symbol: {gene_info.get('gene_symbol', 'N/A')}")
        print(f"🆔 Ensembl ID: {gene_info.get('gene_id', 'N/A')}")
        print(f"📋 Description: {gene_info.get('gene_description', 'N/A')[:60]}...")

        # Genomic location
        location = gene_info.get('genomic_location', {})
        if location.get('chromosome'):
            chromosome = location['chromosome']
            start = location.get('start', 0)
            end = location.get('end', 0)
            length = location.get('length', 0)
            strand = "+" if location.get('strand', 1) == 1 else "-"
            print(f"📍 Location: chr{chromosome}:{start:,}-{end:,} ({strand}) [{length:,} bp]")

        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()