#!/usr/bin/env python3
"""
Use Case 4: Clinical Trials Search (ClinicalTrials.gov)
======================================================

Description:
Search and analyze clinical trials from ClinicalTrials.gov database using various
criteria including medical conditions, interventions, geographic locations, and study phases.

Usage:
    python examples/use_case_4_clinical_trials_search.py --condition "breast cancer"
    python examples/use_case_4_clinical_trials_search.py --intervention "immunotherapy" --phase "Phase 3"
    python examples/use_case_4_clinical_trials_search.py --location-country "United States" --condition "diabetes"

Example searches:
    python examples/use_case_4_clinical_trials_search.py --condition "Alzheimer" --status "Recruiting" --output examples/data/alzheimer_trials.json
"""

import argparse
import json
import sys
import os
from datetime import datetime

# Add the patch functions to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'patches'))

try:
    from fix_use_case_functions import search_studies, get_studies_by_condition, get_studies_by_intervention, get_recruiting_studies_by_location
except ImportError as e:
    print(f"Import error: {e}")
    print("This script requires the patch functions to be available.")
    print("Please ensure the patches directory is accessible.")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Search clinical trials from ClinicalTrials.gov",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    # Search criteria
    parser.add_argument(
        "--condition",
        help="Medical condition or disease (e.g., 'breast cancer', 'diabetes')"
    )
    parser.add_argument(
        "--intervention",
        help="Treatment or intervention (e.g., 'immunotherapy', 'metformin')"
    )
    parser.add_argument(
        "--nct-id",
        help="Specific NCT identifier for detailed study info"
    )

    # Study filters
    parser.add_argument(
        "--status",
        choices=["Recruiting", "Active, not recruiting", "Completed", "Terminated", "Withdrawn"],
        help="Study recruitment status"
    )
    parser.add_argument(
        "--study-type",
        choices=["Interventional", "Observational", "Expanded Access"],
        help="Type of clinical study"
    )
    parser.add_argument(
        "--phase",
        choices=["Phase 1", "Phase 2", "Phase 3", "Phase 4", "Not Applicable"],
        help="Clinical trial phase (for interventional studies)"
    )

    # Geographic filters
    parser.add_argument(
        "--location-country",
        help="Country name (e.g., 'United States', 'Canada')"
    )
    parser.add_argument(
        "--location-state",
        help="State/province (e.g., 'California', 'New York')"
    )

    # Search parameters
    parser.add_argument(
        "--search-type",
        choices=["condition", "intervention", "location", "comprehensive"],
        default="comprehensive",
        help="Type of search to perform (default: comprehensive)"
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=10,
        help="Number of results per page (default: 10, max: 1000)"
    )

    # Output parameters
    parser.add_argument(
        "--output", "-o",
        help="Output file path (JSON format). If not provided, prints to stdout"
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Return only summary statistics, not full study details"
    )

    args = parser.parse_args()

    if not any([args.condition, args.intervention, args.nct_id, args.location_country]):
        parser.error("At least one search criterion must be provided (condition, intervention, nct-id, or location-country)")

    try:
        results = {}

        # Determine search strategy
        if args.search_type == "comprehensive" or not args.search_type:
            # Run multiple searches based on provided parameters
            searches_performed = []

            # Condition-based search
            if args.condition:
                print(f"Searching studies by condition: {args.condition}", file=sys.stderr)
                condition_results = get_studies_by_condition(
                    condition=args.condition,
                    status=args.status,
                    study_type=args.study_type,
                    location_country=args.location_country,
                    location_state=args.location_state
                )
                results['condition_search'] = condition_results
                searches_performed.append("condition")

            # Intervention-based search
            if args.intervention:
                print(f"Searching studies by intervention: {args.intervention}", file=sys.stderr)
                intervention_results = get_studies_by_intervention(
                    intervention=args.intervention,
                    condition=args.condition,
                    phase=args.phase,
                    status=args.status
                )
                results['intervention_search'] = intervention_results
                searches_performed.append("intervention")

            # Location-based search
            if args.location_country:
                print(f"Searching recruiting studies by location: {args.location_country}", file=sys.stderr)
                location_results = get_recruiting_studies_by_location(
                    location_country=args.location_country,
                    location_state=args.location_state,
                    condition=args.condition
                )
                results['location_search'] = location_results
                searches_performed.append("location")

            # Generic search as fallback
            if not searches_performed:
                print("Performing generic search...", file=sys.stderr)
                search_results = search_studies(
                    condition=args.condition,
                    intervention=args.intervention,
                    status=args.status,
                    study_type=args.study_type,
                    page_size=args.page_size
                )
                results['generic_search'] = search_results
                searches_performed.append("generic")

            search_strategy = f"comprehensive ({', '.join(searches_performed)})"

        else:
            # Single specific search type
            if args.search_type == "condition" and args.condition:
                results['search_results'] = get_studies_by_condition(
                    condition=args.condition,
                    status=args.status,
                    study_type=args.study_type,
                    location_country=args.location_country,
                    location_state=args.location_state
                )
            elif args.search_type == "intervention" and args.intervention:
                results['search_results'] = get_studies_by_intervention(
                    intervention=args.intervention,
                    condition=args.condition,
                    phase=args.phase,
                    status=args.status
                )
            elif args.search_type == "location" and args.location_country:
                results['search_results'] = get_recruiting_studies_by_location(
                    location_country=args.location_country,
                    location_state=args.location_state,
                    condition=args.condition
                )
            else:
                parser.error(f"Search type '{args.search_type}' requires appropriate parameters")

            search_strategy = args.search_type

        # Check for errors
        for key, result in results.items():
            if isinstance(result, dict) and "error" in result:
                print(f"Error in {key}: {result['error']}", file=sys.stderr)

        # Add metadata
        metadata = {
            "search_strategy": search_strategy,
            "condition": args.condition,
            "intervention": args.intervention,
            "nct_id": args.nct_id,
            "status": args.status,
            "study_type": args.study_type,
            "phase": args.phase,
            "location_country": args.location_country,
            "location_state": args.location_state,
            "page_size": args.page_size,
            "summary_only": args.summary_only,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        # Process results for summary if requested
        if args.summary_only:
            summary_results = {}
            for search_key, search_result in results.items():
                if isinstance(search_result, dict):
                    summary_results[search_key] = {
                        "total_studies": len(search_result.get('studies', [])),
                        "summary": search_result.get('summary', {}),
                        "has_error": "error" in search_result
                    }
            results = summary_results

        output_data = {
            "metadata": metadata,
            "results": results
        }

        # Output results
        if args.output:
            os.makedirs(os.path.dirname(args.output), exist_ok=True)
            with open(args.output, 'w') as f:
                json.dump(output_data, f, indent=2)
            print(f"Results saved to: {args.output}", file=sys.stderr)
        else:
            print(json.dumps(output_data, indent=2))

        # Print summary to stderr
        total_studies = 0
        for search_key, search_result in results.items():
            if isinstance(search_result, dict) and 'studies' in search_result:
                study_count = len(search_result['studies'])
                total_studies += study_count
                print(f"{search_key}: {study_count} studies found", file=sys.stderr)

                # Print summary if available
                if 'summary' in search_result:
                    summary = search_result['summary']
                    if 'status_breakdown' in summary:
                        print(f"  Status breakdown: {summary['status_breakdown']}", file=sys.stderr)
                    if 'phase_breakdown' in summary:
                        print(f"  Phase breakdown: {summary['phase_breakdown']}", file=sys.stderr)

        print(f"Total unique studies found: {total_studies}", file=sys.stderr)

    except Exception as e:
        print(f"Error executing clinical trials search: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()