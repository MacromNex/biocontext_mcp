#!/usr/bin/env python3
"""
Script: clinical_trials_search.py
Description: Search clinical trials from ClinicalTrials.gov database

Original Use Case: examples/use_case_4_clinical_trials_search.py
Dependencies Removed: Inlined clinical trials functions from patches/fix_use_case_functions.py

Usage:
    python scripts/clinical_trials_search.py --condition <condition> --output <output_file>

Example:
    python scripts/clinical_trials_search.py --condition "breast cancer" --status "Recruiting" --output results/breast_cancer_trials.json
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


DEFAULT_CONFIG = {
    "base_url": "https://clinicaltrials.gov/api/v2/studies",
    "format": "json",
    "default_page_size": 20,
    "timeout": 30
}

# ==============================================================================
# Core Functions (inlined from patches/fix_use_case_functions.py)
# ==============================================================================
def search_studies(
    condition: str,
    intervention: Optional[str] = None,
    location: Optional[str] = None,
    status: Optional[str] = None,
    page_size: Optional[int] = None,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Search clinical trials using ClinicalTrials.gov REST API.

    Inlined from patches/fix_use_case_functions.py to minimize dependencies.

    Args:
        condition: Medical condition to search for
        intervention: Intervention/treatment to search for
        location: Geographic location to search for
        status: Study status (e.g., 'Recruiting', 'Completed')
        page_size: Number of results per page
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)

    Returns:
        Dict containing studies list, total count, and pagination info
    """
    config = {**DEFAULT_CONFIG, **(config or {})}
    base_url = config["base_url"]

    # Build query parameters
    query_params = []
    if condition and condition.strip():
        query_params.append(f"AREA[ConditionSearch]{condition}")
    if intervention and intervention.strip():
        query_params.append(f"AREA[InterventionSearch]{intervention}")
    if location and location.strip():
        query_params.append(f"AREA[LocationSearch]{location}")
    if status and status.strip():
        query_params.append(f"AREA[OverallStatus]{status}")

    params = {
        "query.cond": " AND ".join(query_params) if query_params else condition,
        "countTotal": "true",
        "pageSize": page_size or config["default_page_size"],
        "format": config["format"]
    }

    try:
        response = _get_with_retry(base_url, params=params, timeout=config["timeout"])
        response.raise_for_status()
        result = response.json()

        # Transform to expected format
        studies = []
        if "studies" in result:
            for study in result["studies"]:
                protocol_section = study.get("protocolSection", {})
                identification_module = protocol_section.get("identificationModule", {})
                status_module = protocol_section.get("statusModule", {})
                design_module = protocol_section.get("designModule", {})

                studies.append({
                    "nctId": identification_module.get("nctId", ""),
                    "briefTitle": identification_module.get("briefTitle", ""),
                    "condition": protocol_section.get("conditionsModule", {}).get("conditions", []),
                    "overallStatus": status_module.get("overallStatus", ""),
                    "phase": design_module.get("phases", []),
                    "studyType": design_module.get("studyType", ""),
                    "briefSummary": identification_module.get("briefSummary", "")
                })

        return {
            "studies": studies,
            "totalCount": result.get("totalCount", len(studies)),
            "nextPageToken": result.get("nextPageToken")
        }
    except Exception as e:
        return {"error": f"Exception occurred: {e!s}"}


def get_studies_by_condition(
    condition: str,
    status: Optional[str] = None,
    study_type: Optional[str] = None,
    location_country: Optional[str] = None,
    location_state: Optional[str] = None,
    page_size: Optional[int] = None,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get studies by condition. Inlined from patch functions."""
    location = None
    if location_country and location_state:
        location = f"{location_state}, {location_country}"
    elif location_country:
        location = location_country
    elif location_state:
        location = location_state

    # Build search expression
    expr = condition
    if study_type:
        expr += f" AND {study_type}"

    return search_studies(
        condition=expr,
        status=status,
        location=location,
        page_size=page_size,
        config=config
    )


def get_studies_by_intervention(
    intervention: str,
    condition: Optional[str] = None,
    status: Optional[str] = None,
    study_type: Optional[str] = None,
    location_country: Optional[str] = None,
    location_state: Optional[str] = None,
    page_size: Optional[int] = None,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get studies by intervention. Inlined from patch functions."""
    location = None
    if location_country and location_state:
        location = f"{location_state}, {location_country}"
    elif location_country:
        location = location_country
    elif location_state:
        location = location_state

    # Build search expression
    search_condition = condition or ""
    if study_type:
        search_condition += f" AND {study_type}" if search_condition else study_type

    return search_studies(
        condition=search_condition,
        intervention=intervention,
        status=status,
        location=location,
        page_size=page_size,
        config=config
    )


def get_recruiting_studies_by_location(
    location: str,
    page_size: Optional[int] = None,
    config: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Get recruiting studies by location. Inlined from patch functions."""
    return search_studies(
        condition="",
        location=location,
        status="Recruiting",
        page_size=page_size,
        config=config
    )


# ==============================================================================
# Main Function (main logic extracted from use case)
# ==============================================================================
def run_clinical_trials_search(
    condition: Optional[str] = None,
    intervention: Optional[str] = None,
    location: Optional[str] = None,
    status: Optional[str] = None,
    search_type: str = "condition",
    page_size: Optional[int] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for clinical trials search.

    Args:
        condition: Medical condition to search for
        intervention: Intervention/treatment to search for
        location: Geographic location to search for
        status: Study status (e.g., 'Recruiting', 'Completed')
        search_type: Type of search ('condition', 'intervention', 'location')
        page_size: Number of results per page
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Clinical trials search results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata

    Example:
        >>> result = run_clinical_trials_search(condition="breast cancer", status="Recruiting")
        >>> print(len(result['result']['studies']))
    """
    # Setup
    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}

    # Validate inputs based on search type
    if search_type == "condition" and not condition:
        raise ValueError("Condition must be provided for condition search")
    elif search_type == "intervention" and not intervention:
        raise ValueError("Intervention must be provided for intervention search")
    elif search_type == "location" and not location:
        raise ValueError("Location must be provided for location search")

    # Perform search based on type
    if search_type == "intervention":
        result = get_studies_by_intervention(
            intervention=intervention,
            condition=condition,
            status=status,
            page_size=page_size,
            config=config
        )
    elif search_type == "location":
        result = get_recruiting_studies_by_location(
            location=location,
            page_size=page_size,
            config=config
        )
    else:  # Default to condition search
        result = get_studies_by_condition(
            condition=condition,
            status=status,
            page_size=page_size,
            config=config
        )

    if "error" in result:
        raise RuntimeError(f"Clinical trials search failed: {result['error']}")

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "result": result,
            "metadata": {
                "condition": condition,
                "intervention": intervention,
                "location": location,
                "status": status,
                "search_type": search_type,
                "page_size": page_size or config["default_page_size"],
                "timestamp": __import__('datetime').datetime.now().isoformat(),
                "config": config
            }
        }

        with open(output_path, 'w') as f:
            json.dump(output_data, f, indent=2)

    return {
        "result": result,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "condition": condition,
            "intervention": intervention,
            "location": location,
            "status": status,
            "search_type": search_type,
            "total_studies": result.get("totalCount", 0),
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

    # Search parameters
    parser.add_argument(
        "--condition",
        help="Medical condition to search for (e.g., 'breast cancer')"
    )
    parser.add_argument(
        "--condition-file",
        help="File with one medical condition per line (batch mode)"
    )
    parser.add_argument(
        "--intervention",
        help="Intervention/treatment to search for"
    )
    parser.add_argument(
        "--location",
        help="Geographic location to search for"
    )
    parser.add_argument(
        "--status",
        help="Study status (e.g., 'Recruiting', 'Completed', 'Active')"
    )
    parser.add_argument(
        "--search-type",
        choices=["condition", "intervention", "location"],
        default="condition",
        help="Type of search to perform (default: condition)"
    )
    parser.add_argument(
        "--page-size",
        type=int,
        help="Number of results per page"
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
        "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30)"
    )

    args = parser.parse_args()

    # Validate required parameters based on search type
    if args.condition_file and args.search_type != "condition":
        parser.error("--condition-file requires --search-type condition")
    if args.search_type == "condition" and not args.condition and not args.condition_file:
        parser.error("--condition is required for condition search")
    elif args.search_type == "intervention" and not args.intervention:
        parser.error("--intervention is required for intervention search")
    elif args.search_type == "location" and not args.location:
        parser.error("--location is required for location search")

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
        "timeout": args.timeout
    }
    if args.page_size:
        cli_config["default_page_size"] = args.page_size

    # Batch mode: process one condition per line from --condition-file
    if args.condition_file:
        try:
            conditions = [
                line.strip()
                for line in Path(args.condition_file).read_text().splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
        except OSError as e:
            print(f"❌ Error: cannot read --condition-file: {e}", file=sys.stderr)
            sys.exit(1)

        if not conditions:
            print(f"❌ Error: --condition-file {args.condition_file} contains no conditions", file=sys.stderr)
            sys.exit(1)

        results = {}
        for cond in conditions:
            try:
                r = run_clinical_trials_search(
                    condition=cond,
                    status=args.status,
                    search_type="condition",
                    page_size=args.page_size,
                    output_file=None,
                    config=config,
                    **cli_config
                )
                results[cond] = r["result"]
            except Exception as e:
                results[cond] = {"error": str(e)}

        output_data = {
            "results": results,
            "metadata": {
                "condition_file": args.condition_file,
                "condition_count": len(conditions),
                "status": args.status,
                "timestamp": __import__('datetime').datetime.now().isoformat(),
                "config": config
            }
        }

        output_path = None
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(output_data, f, indent=2)

        succeeded = sum(1 for v in results.values() if "error" not in v)
        print(f"✅ Success: Clinical trials batch search completed ({succeeded}/{len(conditions)} succeeded)")
        if output_path:
            print(f"📄 Output saved: {output_path}")
        if succeeded == 0:
            print("❌ Error: every condition search failed", file=sys.stderr)
            sys.exit(1)
        return output_data

    try:
        # Run
        result = run_clinical_trials_search(
            condition=args.condition,
            intervention=args.intervention,
            location=args.location,
            status=args.status,
            search_type=args.search_type,
            page_size=args.page_size,
            output_file=args.output,
            config=config,
            **cli_config
        )

        print(f"✅ Success: Clinical trials search completed")
        if result.get('output_file'):
            print(f"📄 Output saved: {result['output_file']}")

        # Print key result info
        search_result = result['result']
        total_count = search_result.get('totalCount', 0)
        studies_count = len(search_result.get('studies', []))
        print(f"🔬 Found {studies_count} studies ({total_count} total)")

        # Show first few studies
        studies = search_result.get('studies', [])
        for i, study in enumerate(studies[:3]):
            nct_id = study.get('nctId', 'N/A')
            title = study.get('briefTitle', 'N/A')
            status = study.get('overallStatus', 'N/A')
            print(f"  {i+1}. {nct_id}: {title[:60]}... [{status}]")

        return result

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()