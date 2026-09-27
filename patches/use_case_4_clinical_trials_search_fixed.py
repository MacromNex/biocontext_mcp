#!/usr/bin/env python3
"""
Use Case 4: Clinical Trials Search (Fixed Version)
=================================================

Description:
Search and analyze clinical trials from ClinicalTrials.gov database using various
criteria including medical conditions, interventions, geographic locations, and study phases.

Usage:
    python patches/use_case_4_clinical_trials_search_fixed.py --condition "breast cancer"
    python patches/use_case_4_clinical_trials_search_fixed.py --intervention "immunotherapy" --phase "Phase 3"
    python patches/use_case_4_clinical_trials_search_fixed.py --location-country "United States" --condition "diabetes"

Example searches:
    python patches/use_case_4_clinical_trials_search_fixed.py --condition "Alzheimer" --status "Recruiting" --output results/alzheimer_trials.json
"""

import argparse
import json
import sys
import os
from typing import Optional, Union, Dict, Any
from urllib.parse import quote
import requests
from datetime import datetime


def search_studies(
    condition: Optional[str] = None,
    intervention: Optional[str] = None,
    sponsor: Optional[str] = None,
    status: Optional[str] = None,
    phase: Optional[str] = None,
    study_type: Optional[str] = None,
    location_country: Optional[str] = None,
    min_age: Optional[int] = None,
    max_age: Optional[int] = None,
    sex: Optional[str] = None,
    page_size: int = 25,
    sort: str = "LastUpdatePostDate:desc",
) -> Union[Dict[str, Any], dict]:
    """Advanced search for trials with flexible multi-field filtering."""

    # Ensure at least one search parameter was provided
    if not any([condition, intervention, sponsor, status, phase, study_type, location_country, min_age, max_age, sex]):
        return {"error": "At least one search parameter must be provided"}

    # Build query components
    query_parts = []

    if condition:
        query_parts.append(f"AREA[ConditionSearch]{condition}")

    if intervention:
        query_parts.append(f"AREA[InterventionName]{intervention}")

    if sponsor:
        query_parts.append(f"AREA[LeadSponsorName]{sponsor}")

    if status:
        query_parts.append(f"AREA[OverallStatus]{status}")

    if phase:
        query_parts.append(f"AREA[Phase]{phase}")

    if study_type:
        query_parts.append(f"AREA[StudyType]{study_type}")

    if location_country:
        query_parts.append(f"AREA[LocationCountry]{location_country}")

    if sex:
        query_parts.append(f"AREA[Sex]{sex}")

    # Handle age range
    if min_age is not None and max_age is not None:
        query_parts.append(f"AREA[MinimumAge]RANGE[{min_age}, {max_age}]")
    elif min_age is not None:
        query_parts.append(f"AREA[MinimumAge]RANGE[{min_age}, MAX]")
    elif max_age is not None:
        query_parts.append(f"AREA[MaximumAge]RANGE[MIN, {max_age}]")

    # Join query parts with AND
    query = " AND ".join(query_parts)

    # URL encode the query
    encoded_query = quote(query)

    url = f"https://clinicaltrials.gov/api/v2/studies?query.term={encoded_query}&pageSize={page_size}&sort={sort}&format=json"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"Failed to fetch clinical trials: {e!s}"}


def get_studies_by_condition(condition: str, status: Optional[str] = None) -> dict:
    """Simple search by condition only."""
    return search_studies(condition=condition, status=status)


def get_studies_by_intervention(intervention: str, status: Optional[str] = None) -> dict:
    """Simple search by intervention only."""
    return search_studies(intervention=intervention, status=status)


def get_recruiting_studies_by_location(country: str, condition: Optional[str] = None) -> dict:
    """Get recruiting studies by location."""
    return search_studies(location_country=country, status="RECRUITING", condition=condition)


def main():
    parser = argparse.ArgumentParser(
        description="Search clinical trials from ClinicalTrials.gov database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Search parameters
    parser.add_argument(
        "--condition", "-c",
        help="Medical condition (e.g., 'breast cancer', 'diabetes')"
    )
    parser.add_argument(
        "--intervention", "-i",
        help="Drug/therapy name (e.g., 'immunotherapy', 'aspirin')"
    )
    parser.add_argument(
        "--sponsor",
        help="Sponsor organization (e.g., 'Pfizer', 'NIH')"
    )
    parser.add_argument(
        "--status", "-s",
        choices=["RECRUITING", "ACTIVE_NOT_RECRUITING", "COMPLETED", "TERMINATED", "SUSPENDED", "WITHDRAWN", "NOT_YET_RECRUITING"],
        help="Study status"
    )
    parser.add_argument(
        "--phase", "-p",
        choices=["PHASE1", "PHASE2", "PHASE3", "PHASE4", "EARLY_PHASE1", "NA"],
        help="Study phase"
    )
    parser.add_argument(
        "--study-type",
        choices=["INTERVENTIONAL", "OBSERVATIONAL", "EXPANDED_ACCESS"],
        help="Type of study"
    )
    parser.add_argument(
        "--location-country",
        help="Country (e.g., 'United States', 'Canada')"
    )
    parser.add_argument(
        "--min-age",
        type=int,
        help="Minimum participant age (years)"
    )
    parser.add_argument(
        "--max-age",
        type=int,
        help="Maximum participant age (years)"
    )
    parser.add_argument(
        "--sex",
        choices=["ALL", "FEMALE", "MALE"],
        help="Participant sex"
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=25,
        help="Results per page (1-1000, default: 25)"
    )
    parser.add_argument(
        "--sort",
        choices=["LastUpdatePostDate:desc", "StudyFirstPostDate:desc", "EnrollmentCount:desc"],
        default="LastUpdatePostDate:desc",
        help="Sort order"
    )

    # Search mode options
    parser.add_argument(
        "--search-mode",
        choices=["advanced", "by_condition", "by_intervention", "recruiting_by_location"],
        default="advanced",
        help="Search mode (default: advanced)"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=100,
        help="Maximum number of results to collect (default: 100)"
    )

    args = parser.parse_args()

    try:
        print(f"Searching clinical trials using {args.search_mode} mode...", file=sys.stderr)

        # Execute search based on mode
        if args.search_mode == "by_condition":
            if not args.condition:
                print("Error: --condition is required for by_condition mode", file=sys.stderr)
                sys.exit(1)
            print(f"Searching studies by condition: {args.condition}", file=sys.stderr)
            result = get_studies_by_condition(args.condition, args.status)

        elif args.search_mode == "by_intervention":
            if not args.intervention:
                print("Error: --intervention is required for by_intervention mode", file=sys.stderr)
                sys.exit(1)
            print(f"Searching studies by intervention: {args.intervention}", file=sys.stderr)
            result = get_studies_by_intervention(args.intervention, args.status)

        elif args.search_mode == "recruiting_by_location":
            if not args.location_country:
                print("Error: --location-country is required for recruiting_by_location mode", file=sys.stderr)
                sys.exit(1)
            print(f"Searching recruiting studies by location: {args.location_country}", file=sys.stderr)
            result = get_recruiting_studies_by_location(args.location_country, args.condition)

        else:  # advanced mode
            print("Performing advanced search with specified criteria...", file=sys.stderr)
            result = search_studies(
                condition=args.condition,
                intervention=args.intervention,
                sponsor=args.sponsor,
                status=args.status,
                phase=args.phase,
                study_type=args.study_type,
                location_country=args.location_country,
                min_age=args.min_age,
                max_age=args.max_age,
                sex=args.sex,
                page_size=min(args.page_size, args.max_results),
                sort=args.sort
            )

        # Check for errors
        if isinstance(result, dict) and "error" in result:
            print(f"Error: {result['error']}", file=sys.stderr)
            sys.exit(1)

        # Process results
        if isinstance(result, str):
            try:
                result = json.loads(result)
            except json.JSONDecodeError:
                print(f"Error: Invalid JSON response from ClinicalTrials.gov API", file=sys.stderr)
                sys.exit(1)

        # Extract study information
        studies = []
        total_count = 0

        if isinstance(result, dict):
            if "studies" in result:
                studies = result["studies"]
                total_count = result.get("totalCount", len(studies))
            elif "protocolSection" in result:
                # Single study result
                studies = [result]
                total_count = 1

        # Limit results if requested
        if args.max_results and len(studies) > args.max_results:
            studies = studies[:args.max_results]

        # Add metadata
        search_params = {k: v for k, v in vars(args).items()
                        if k not in ['output', 'max_results'] and v is not None}

        metadata = {
            "search_mode": args.search_mode,
            "search_parameters": search_params,
            "total_count": total_count,
            "returned_count": len(studies),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        output_data = {
            "metadata": metadata,
            "results": {
                "studies": studies,
                "totalCount": total_count,
                "returnedCount": len(studies)
            }
        }

        # Output results
        if args.output:
            os.makedirs(os.path.dirname(args.output), exist_ok=True)
            with open(args.output, 'w') as f:
                json.dump(output_data, f, indent=2)
            print(f"Results saved to: {args.output}", file=sys.stderr)
        else:
            print(json.dumps(output_data, indent=2))

        # Print summary
        print(f"Successfully found {total_count} studies, returned {len(studies)}", file=sys.stderr)
        if studies:
            print(f"First study: {studies[0].get('protocolSection', {}).get('identificationModule', {}).get('briefTitle', 'N/A')[:100]}...", file=sys.stderr)

    except Exception as e:
        print(f"Error executing clinical trials search: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()