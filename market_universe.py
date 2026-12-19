"""Display the reviewed SURVIVOR market universe offline."""
import argparse
import json
import sys
from pathlib import Path


REGISTRY = Path(__file__).with_suffix(".json")
MARKET_FIELDS = ("data", "liquidity", "cost", "risk", "operations", "bias", "local")
STRATEGY_FIELDS = (
    ("Mechanism", "mechanism"), ("Market and horizon", "market"),
    ("Causal definition", "definition"), ("Historical inputs", "history"),
    ("Prospective inputs", "prospective"), ("Execution costs", "cost"),
    ("Spot-long scope", "spot"), ("FORTRESS", "fortress"),
    ("Local evidence", "local"), ("Limitations", "limits"),
    ("New research", "opportunity"), ("Research merit", "merit"),
    ("Predictive validation", "validation"), ("Deployment", "deployment"),
)


def show_opportunities(registry, details):
    print("\nResearch opportunities, in priority order")
    print(registry["opportunityRanking"])
    for row in registry["opportunities"]:
        print(f"\n{row['rank']}. {row['name']} | {row['status']}")
        print(f"   {row['gap']}")
        if details:
            print(f"   Rationale: {row['why']}")
            print(f"   Existing evidence: {row['evidence']}")
            print(f"   {row['source']}")
    next_work = registry["nextResearch"]
    print(f"\n{next_work['status']} {next_work['audit']}")
    if details:
        print(f"   {next_work['conditionalExperiment']}")
        print(f"   {next_work['stop']}")


def show_strategies(registry):
    print(registry["qualification"])
    for row in registry["strategyFamilies"]:
        print(f"\n{row['name']}")
        for label, field in STRATEGY_FIELDS:
            print(f"   {label}: {row[field]}")
        for label, field in (("Supporting", "support"), ("Counterevidence or caveat", "caution")):
            for source in row[field]:
                print(f"   {label} ({source['year']}): {source['title']}. {source['finding']}")
                print(f"   {source['url']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    view = parser.add_mutually_exclusive_group()
    view.add_argument("--details", action="store_true", help="Include assessment, citations and evidence gaps")
    view.add_argument("--json", action="store_true", help="Emit the full ranked registry as JSON")
    view.add_argument("--strategies", action="store_true", help="Display all seven strategy-family records")
    args = parser.parse_args()

    registry = json.loads(REGISTRY.read_text(encoding="utf-8-sig"))
    markets = registry["markets"]
    markets.sort(key=lambda row: (-row["suitability"], -row["evidence"], row["id"]))
    if args.json:
        print(json.dumps(registry, indent=2))
        return
    sys.stdout.reconfigure(errors="backslashreplace")
    print(f"SURVIVOR market universe | reviewed {registry['reviewed']} IST")
    print(f"Development boundary (exclusive): {registry['developmentBefore']}")
    if args.strategies:
        show_strategies(registry)
        show_opportunities(registry, True)
        return
    print(registry["scoring"])
    for rank, row in enumerate(markets, start=1):
        print(f"\n{rank}. {row['id']} | suitability {row['suitability']}/5 | evidence {row['evidence']}/5")
        print(f"   {row['instruments']}")
        if args.details:
            for field in MARKET_FIELDS:
                print(f"   {field.capitalize()}: {row[field]}")
            for source in row["sources"]:
                print(f"   {source}")

    show_opportunities(registry, args.details)
    if args.details:
        print(f"\n{registry['session']}\n{registry['costMethod']}")
        for source in registry["sessionSources"]:
            print(source)
    print(f"\n{registry['policy']}\n{registry['freshness']}")


if __name__ == "__main__":
    main()
