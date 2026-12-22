"""Reprice a policy portfolio from the synthetic P&C workbook assumptions.

Usage:
    python reprice.py
    python reprice.py --input synthetic.xlsx
    python reprice.py --explain SYN-001
    python reprice.py --explain
    python reprice.py --critical-percent 35 --critical-dollars 30000

Default materiality thresholds are 30%/$25,000 (Critical), 20%/$15,000 (High),
and 10%/$5,000 (Medium). A policy qualifies when either absolute threshold is met.
The run writes detailed, segment, materiality, top-increase, and top-decrease CSVs.
"""
from __future__ import annotations

import argparse, math
from decimal import Decimal
import hashlib
import json
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd


FACTORS = ["Coverage", "Deductible", "Territory", "Tier"]
MATERIALITY_LEVELS = ("Critical", "High", "Medium", "Low")


def classify_materiality(
    change_dollars: float,
    change_pct: float,
    thresholds: list[tuple[str, float, float]],
) -> str:
    """Classify by absolute dollar OR percentage change, highest level first."""
    absolute_dollars = abs(change_dollars)
    absolute_percent = round(abs(change_pct) * 100, 10)
    for level, percent_threshold, dollar_threshold in thresholds:
        if absolute_percent >= percent_threshold or absolute_dollars >= dollar_threshold:
            return level
    return "Low"


def export_csv(
    frame: pd.DataFrame,
    path: Path,
    percentage_columns: tuple[str, ...] = (),
) -> None:
    """Write a report CSV with human-readable percentage values."""
    path.parent.mkdir(parents=True, exist_ok=True)
    output = frame.copy()
    for column in set(percentage_columns) | {c for c in output if c.endswith("%")}:
        output[column] = output[column].map(
            lambda value: f"{value:.2%}" if pd.notna(value) else ""
        )
    output.to_csv(path, index=False, float_format="%.2f")


def calculate_premium(
    base_rate: float,
    exposure: float,
    level: float,
    factors: list[float],
) -> float:
    """Calculate premium for a selected exposure, rate level, and factor set."""
    values = [base_rate, exposure, level, *factors]
    if any(not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError("Rates, exposure and factors must be positive and finite")
    return float(round(math.prod(Decimal(str(v)) for v in values), 2))


def sha256_file(path: Path) -> str:
    """Return a stable content hash for the input workbook."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("synthetic.xlsx"))
    parser.add_argument("--output", type=Path, default=Path("data/pnc_repricing_results.csv"))
    parser.add_argument("--critical-percent", type=float, default=30.0, help="Critical threshold in percent")
    parser.add_argument("--critical-dollars", type=float, default=25000.0, help="Critical threshold in dollars")
    parser.add_argument("--high-percent", type=float, default=20.0, help="High threshold in percent")
    parser.add_argument("--high-dollars", type=float, default=15000.0, help="High threshold in dollars")
    parser.add_argument("--medium-percent", type=float, default=10.0, help="Medium threshold in percent")
    parser.add_argument("--medium-dollars", type=float, default=5000.0, help="Medium threshold in dollars")
    parser.add_argument("--segment-output", type=Path, help="CSV path for segment analysis")
    parser.add_argument("--materiality-output", type=Path, help="CSV path for materiality summary")
    parser.add_argument("--top-increases-output", type=Path, help="CSV path for top increases")
    parser.add_argument("--top-decreases-output", type=Path, help="CSV path for top decreases")
    parser.add_argument("--scenario-output", type=Path, help="CSV path for portfolio scenario comparison")
    parser.add_argument("--scenario-segment-output", type=Path, help="CSV path for segment scenario comparison")
    parser.add_argument("--audit-output", type=Path, help="JSON path for run and governance metadata")
    parser.add_argument("--model-version", default="synthetic-rating-v1.0", help="rating model/ruleset version")
    parser.add_argument("--effective-date", default=date.today().isoformat(), help="effective date (YYYY-MM-DD)")
    parser.add_argument(
        "--explain", nargs="?", const="all", metavar="POLICY_ID",
        help="print a factor-based explanation for one policy, or all policies if omitted",
    )
    parser.add_argument(
        "--exposure-mode",
        choices=("hold-constant", "observed", "auto"),
        default="auto",
        help="hold-constant uses a like-for-like benchmark; observed requires Exposure (old) and Exposure (new)",
    )
    args = parser.parse_args()

    thresholds = [
        ("Critical", args.critical_percent, args.critical_dollars),
        ("High", args.high_percent, args.high_dollars),
        ("Medium", args.medium_percent, args.medium_dollars),
    ]
    if any(not math.isfinite(percent+dollars) or percent < 0 or dollars < 0 for _, percent, dollars in thresholds):
        parser.error("Materiality thresholds must be non-negative")
    if any(
        thresholds[index][1] < thresholds[index + 1][1]
        or thresholds[index][2] < thresholds[index + 1][2]
        for index in range(len(thresholds) - 1)
    ):
        parser.error("Thresholds must descend from Critical to High to Medium")

    try:
        date.fromisoformat(args.effective_date)
    except ValueError:
        parser.error("--effective-date must use YYYY-MM-DD format")

    assumptions = pd.read_excel(args.input, sheet_name="Assumptions", header=None)
    base_rate = float(assumptions.iloc[1, 1])
    scenario_a_level = float(assumptions.iloc[2, 1])
    scenario_b_level = float(assumptions.iloc[3, 1])
    factor_rows = assumptions.iloc[6:22, :5]
    factor_map = {}
    for _, row in factor_rows.iterrows():
        if pd.notna(row.iloc[0]):
            if str(row.iloc[0]) in factor_map: raise ValueError("Duplicate factor")
            factor_map[str(row.iloc[0])] = {
                "old": float(row.iloc[1]), "new": float(row.iloc[2]),
                "scenario_a": float(row.iloc[3]), "scenario_b": float(row.iloc[4]),
            }

    policies = pd.read_excel(args.input, sheet_name="Portfolio")
    results = []
    portfolio_columns = set(policies.columns)
    old_exposure_column = next(
        (column for column in ("Exposure (old)", "Old exposure", "Exposure old") if column in portfolio_columns),
        None,
    )
    new_exposure_column = next(
        (column for column in ("Exposure (new)", "New exposure", "Exposure new") if column in portfolio_columns),
        None,
    )
    exposure_comparison_available = old_exposure_column is not None and new_exposure_column is not None
    if args.exposure_mode == "observed" and not exposure_comparison_available:
        parser.error(
            "--exposure-mode observed requires both Exposure (old) and Exposure (new) columns "
            "in the portfolio sheet"
        )

    if policies.empty or policies[["Policy ID","Segment"]].isna().any().any() or policies["Policy ID"].duplicated().any():
        raise ValueError("Require unique policy IDs and complete segments")
    if bool(old_exposure_column) != bool(new_exposure_column):
        raise ValueError("Incomplete exposure pair")
    held = args.exposure_mode == "hold-constant"
    if held: exposure_comparison_available = False
    for _, p in policies.iterrows():
        if not all(float(p[f"Deductible ({side})"]).is_integer() for side in ("old","new")):
            raise ValueError("Deductibles must be whole dollars")
        old_keys = [f"Coverage: {p['Coverage (old)']}", f"Deductible: {int(p['Deductible (old)'])}",
                    f"Territory: {p['Territory (old)']}", f"Tier: {p['Risk tier (old)']}"]
        new_keys = [f"Coverage: {p['Coverage (new)']}", f"Deductible: {int(p['Deductible (new)'])}",
                    f"Territory: {p['Territory (new)']}", f"Tier: {p['Risk tier (new)']}"]
        try:
            old_f = [factor_map[k]["old"] for k in old_keys]
            new_f = [factor_map[k]["new"] for k in new_keys]
            new_rate_old_keys = [factor_map[k]["new"] for k in old_keys]
            a_f = [factor_map[k]["scenario_a"] for k in new_keys]
            b_f = [factor_map[k]["scenario_b"] for k in new_keys]
        except KeyError as exc:
            raise ValueError(f"Missing factor assumption: {exc.args[0]}") from exc

        if exposure_comparison_available:
            old_exposure = float(p[old_exposure_column])
            new_exposure = float(p[new_exposure_column])
        else:
            # The workbook provides one exposure field; do not infer an exposure change.
            old_exposure = new_exposure = float(p[old_exposure_column or "Exposure"])

        old_prem = calculate_premium(base_rate, old_exposure, 1.0, old_f)
        new_prem = calculate_premium(base_rate, new_exposure, 1.0, new_f)

        # Ordered, exactly telescoping bridge: exposure -> rate assumptions on old
        # characteristics -> policy characteristic selections under new assumptions.
        exposure_impact = calculate_premium(base_rate, new_exposure, 1.0, old_f) - old_prem
        after_rate_update = calculate_premium(base_rate, new_exposure, 1.0, new_rate_old_keys)
        rating_assumption_impact = after_rate_update - calculate_premium(
            base_rate, new_exposure, 1.0, old_f
        )
        current_selection_factors = new_rate_old_keys.copy()
        selection_impacts = {}
        for index, factor in enumerate(FACTORS):
            before = calculate_premium(base_rate, new_exposure, 1.0, current_selection_factors)
            current_selection_factors[index] = new_f[index]
            after = calculate_premium(base_rate, new_exposure, 1.0, current_selection_factors)
            selection_impacts[f"{factor} selection impact $"] = after - before

        rate_steps = {}
        current = old_f.copy()
        for i, name in enumerate(FACTORS):
            before = calculate_premium(base_rate,new_exposure,1,current)
            current[i] = new_rate_old_keys[i]
            rate_steps[name+" rate $"] = round(calculate_premium(base_rate,new_exposure,1,current)-before,2)
        bridge = {"Exposure impact $": exposure_impact, **rate_steps, **selection_impacts}
        if abs(sum(bridge.values())-(new_prem-old_prem)) > .001:
            raise ValueError("Bridge failed")
        checked = []
        for side, price in [("Old",old_prem),("New",new_prem)]:
            key = side+" premium $"
            if key in p and not (side=="New" and held):
                if not abs(float(p[key])-price)<.005:
                    raise ValueError(f"{p['Policy ID']} {side} premium mismatch")
                checked.append(side)
        # Preserve the original combined old-to-new factor bridge for existing analyses.
        current_factor_set = old_f.copy()
        impacts = {}
        for index, factor in enumerate(FACTORS):
            before = calculate_premium(base_rate, new_exposure, 1.0, current_factor_set)
            current_factor_set[index] = new_f[index]
            after = calculate_premium(base_rate, new_exposure, 1.0, current_factor_set)
            impacts[f"{factor} impact $"] = after - before

        scenario_a = round(calculate_premium(base_rate, new_exposure, scenario_a_level, a_f), 2)
        scenario_b = round(calculate_premium(base_rate, new_exposure, scenario_b_level, b_f), 2)
        change = round(new_prem - old_prem,2)
        change_pct = change / old_prem
        premium_status = "Increased" if change > 0 else "Decreased" if change < 0 else "Unchanged"
        materiality = classify_materiality(change, change_pct, thresholds)
        current_rounded = round(new_prem, 2)
        scenario_a_change = round(scenario_a - current_rounded,2)
        scenario_b_change = round(scenario_b - current_rounded,2)
        scenario_a_pct = scenario_a_change / current_rounded if current_rounded else 0.0
        scenario_b_pct = scenario_b_change / current_rounded if current_rounded else 0.0
        selection_text = "; ".join(
            f"{factor}: ${selection_impacts[f'{factor} selection impact $']:+,.2f}"
            for factor in FACTORS
        )
        attribution_explanation = (
            f"Ordered decomposition: exposure ${exposure_impact:+,.2f}; "
            f"rating-assumption update ${rating_assumption_impact:+,.2f}; "
            f"policy selection changes ({selection_text}). "
            + (
                "Old/new exposure values were supplied."
                if exposure_comparison_available else
                "Exposure was held constant by benchmark or single-field input; "
                "an exposure change cannot be assessed."
            )
        )
        out = {
            "Policy ID": p["Policy ID"], "Segment": p["Segment"],
            "Exposure (old)": old_exposure, "Exposure (new)": new_exposure,
            "Exposure comparison available": exposure_comparison_available,
            "Old premium $": old_prem, "New premium $": new_prem,
            "Change $": change, "Change %": change_pct,
            "Exposure impact $": exposure_impact,
            "Rating assumption impact $": rating_assumption_impact,
            "Rate only %": rating_assumption_impact / (old_prem + exposure_impact),
            "Rate only materiality": classify_materiality(rating_assumption_impact, rating_assumption_impact / (old_prem + exposure_impact), thresholds),
            **selection_impacts,
            "Premium status": premium_status,
            "Materiality": materiality,
            **rate_steps,
            "Reference checks": ", ".join(checked) or "Unavailable",
            "Largest driver": max(bridge,key=lambda k: abs(bridge[k])) if any(bridge.values()) else "None",
            "Largest driver impact $": max(bridge.values(), key=abs),
            "Explanation": f"{old_prem:,.2f} → {new_prem:,.2f} ({change:+,.2f}, {change_pct:+.2%}). " + attribution_explanation + " Rate breakdown: " + ", ".join(f"{k} {v:+,.2f}" for k,v in rate_steps.items()),
            **impacts,
            "Scenario A premium $": scenario_a,
            "Scenario A change vs current $": scenario_a_change,
            "Scenario A change vs current %": scenario_a_pct,
            "Scenario A materiality": classify_materiality(
                scenario_a_change, scenario_a_pct, thresholds
            ),
            "Scenario B premium $": scenario_b,
            "Scenario B change vs current $": scenario_b_change,
            "Scenario B change vs current %": scenario_b_pct,
            "Scenario B materiality": classify_materiality(
                scenario_b_change, scenario_b_pct, thresholds
            ),
            "Notes": p.get("Notes", ""),
        }
        results.append(out)

    result = pd.DataFrame(results)
    segment_analysis = (
        result.groupby("Segment", dropna=False, as_index=False)
        .agg(
            **{
                "Policy count": ("Policy ID", "count"),
                "Old premium $": ("Old premium $", "sum"),
                "New premium $": ("New premium $", "sum"),
                "Net change $": ("Change $", "sum"),
                "Critical policy count": (
                    "Materiality", lambda values: (values == "Critical").sum()
                ),
            }
        )
    )
    segment_analysis["Percentage change"] = segment_analysis.apply(
        lambda row: row["Net change $"] / row["Old premium $"]
        if row["Old premium $"] else 0.0,
        axis=1,
    )

    materiality_summary = (
        result.groupby("Materiality", as_index=False)
        .agg(
            **{
                "Policy count": ("Policy ID", "count"),
                "Old premium $": ("Old premium $", "sum"),
                "New premium $": ("New premium $", "sum"),
                "Net change $": ("Change $", "sum"),
            }
        )
    )
    materiality_summary = pd.DataFrame({"Materiality": MATERIALITY_LEVELS}).merge(
        materiality_summary, on="Materiality", how="left"
    )
    materiality_summary[["Policy count", "Old premium $", "New premium $", "Net change $"]] = (
        materiality_summary[["Policy count", "Old premium $", "New premium $", "Net change $"]]
        .fillna(0)
    )
    materiality_summary["Policy count"] = materiality_summary["Policy count"].astype(int)
    materiality_summary["Percentage change"] = materiality_summary.apply(
        lambda row: row["Net change $"] / row["Old premium $"]
        if row["Old premium $"] else 0.0,
        axis=1,
    )

    top_increases = result.loc[result["Change $"] > 0].nlargest(5, "Change $")
    top_decreases = result.loc[result["Change $"] < 0].nsmallest(5, "Change $")

    scenario_specs = [
        ("Scenario A", "Scenario A premium $", "Scenario A change vs current $",
         "Scenario A change vs current %", "Scenario A materiality"),
        ("Scenario B", "Scenario B premium $", "Scenario B change vs current $",
         "Scenario B change vs current %", "Scenario B materiality"),
    ]
    scenario_summary_rows = []
    scenario_segment_frames = []
    for scenario_name, premium_column, change_column, pct_column, materiality_column in scenario_specs:
        scenario_data = result.copy()
        scenario_data["Current premium rounded $"] = scenario_data["New premium $"].round(2)
        scenario_data["Scenario premium rounded $"] = scenario_data[premium_column].round(2)
        total_current = float(scenario_data["Current premium rounded $"].sum())
        total_scenario = float(scenario_data["Scenario premium rounded $"].sum())
        total_change = total_scenario - total_current
        scenario_summary_rows.append({
            "Scenario": scenario_name,
            "Current premium $": total_current,
            "Scenario premium $": total_scenario,
            "Change vs current $": total_change,
            "Change vs current %": total_change / total_current if total_current else 0.0,
            "Policies increased vs current": int((result[change_column] > 0.005).sum()),
            "Policies decreased vs current": int((result[change_column] < -0.005).sum()),
            "Critical scenario changes": int((result[materiality_column] == "Critical").sum()),
            "High scenario changes": int((result[materiality_column] == "High").sum()),
            "Medium scenario changes": int((result[materiality_column] == "Medium").sum()),
            "Low scenario changes": int((result[materiality_column] == "Low").sum()),
        })
        segment_scenario = (
            scenario_data.groupby("Segment", dropna=False, as_index=False)
            .agg(
                **{
                    "Policy count": ("Policy ID", "count"),
                    "Current premium $": ("Current premium rounded $", "sum"),
                    "Scenario premium $": ("Scenario premium rounded $", "sum"),
                    "Change vs current $": (change_column, "sum"),
                    "Policies increased vs current": (change_column, lambda values: (values > 0.005).sum()),
                    "Policies decreased vs current": (change_column, lambda values: (values < -0.005).sum()),
                    "Critical scenario changes": (materiality_column, lambda values: (values == "Critical").sum()),
                }
            )
        )
        segment_scenario["Scenario"] = scenario_name
        segment_scenario["Change vs current %"] = segment_scenario.apply(
            lambda row: row["Change vs current $"] / row["Current premium $"]
            if row["Current premium $"] else 0.0,
            axis=1,
        )
        scenario_segment_frames.append(segment_scenario)
    scenario_summary = pd.DataFrame(scenario_summary_rows)
    scenario_segment_analysis = pd.concat(scenario_segment_frames, ignore_index=True)

    report_dir = args.output.parent
    segment_output = args.segment_output or report_dir / "segment_analysis.csv"
    materiality_output = args.materiality_output or report_dir / "materiality_summary.csv"
    top_increases_output = args.top_increases_output or report_dir / "top_5_increases.csv"
    top_decreases_output = args.top_decreases_output or report_dir / "top_5_decreases.csv"
    scenario_output = args.scenario_output or report_dir / "scenario_summary.csv"
    scenario_segment_output = args.scenario_segment_output or report_dir / "scenario_segment_analysis.csv"
    audit_output = args.audit_output or report_dir / "run_metadata.json"

    run_id = str(uuid.uuid4())
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    metadata = {
        "run_id": run_id,
        "generated_at_utc": generated_at,
        "model_version": args.model_version,
        "effective_date": args.effective_date,
        "input_file": str(args.input),
        "input_sha256": sha256_file(args.input),
        "policy_count": int(len(result)),
        "exposure_mode": args.exposure_mode,
        "exposure_comparison_available": exposure_comparison_available,
        "exposure_note": (
            "Old and new exposure columns were found and used."
            if exposure_comparison_available else
            "The analysis uses a like-for-like benchmark that holds the supplied Exposure value constant; exposure change is not inferred or claimed."
        ),
        "bridge_method": (
            "Ordered sequential bridge: exposure, rating assumptions on old policy attributes, "
            "then policy attribute selections under new assumptions in Coverage -> Deductible -> Territory -> Tier order."
        ),
        "materiality_thresholds": [
            {"level": level, "percent": percent, "dollars": dollars}
            for level, percent, dollars in thresholds
        ],
        "scenario_definitions": {
            "Scenario A": {"rate_level": scenario_a_level, "description": "Workbook-defined alternative rating scenario."},
            "Scenario B": {"rate_level": scenario_b_level, "description": "Workbook-defined alternative rating scenario."},
        },
        "hypothetical_only": True,
        "approved_for_binding_or_quoting": False,
        "human_review_required": True,
        "synthetic_data_notice": "Illustrative synthetic portfolio; not production underwriting data.",
    }
    result["Run ID"] = run_id
    result["Model version"] = args.model_version
    result["Effective date"] = args.effective_date
    result["Hypothetical only"] = True
    result["Human review required"] = True

    export_csv(result, args.output, (
        "Change %", "Scenario A change vs current %", "Scenario B change vs current %",
    ))
    export_csv(segment_analysis, segment_output, ("Percentage change",))
    export_csv(materiality_summary, materiality_output, ("Percentage change",))
    export_csv(top_increases, top_increases_output, ("Change %",))
    export_csv(top_decreases, top_decreases_output, ("Change %",))
    export_csv(scenario_summary, scenario_output, ("Change vs current %",))
    export_csv(scenario_segment_analysis, scenario_segment_output, ("Change vs current %",))
    audit_output.parent.mkdir(parents=True, exist_ok=True)
    audit_output.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    total_old, total_new = result["Old premium $"].sum(), result["New premium $"].sum()
    print(f"Policies repriced: {len(result)}")
    print(f"Portfolio premium: ${total_old:,.2f} -> ${total_new:,.2f} ({total_new/total_old-1:+.1%})")
    print(f"Policy increases/decreases: {(result['Change $'] > 0).sum()} / {(result['Change $'] < 0).sum()}")
    for status in ("Increased", "Decreased", "Unchanged"):
        policies = result.loc[result["Premium status"] == status, "Policy ID"].astype(str)
        print(f"Policies with {status.lower()} premiums: {', '.join(policies) or 'None'}")
    for level in MATERIALITY_LEVELS:
        policy_ids = result.loc[result["Materiality"] == level, "Policy ID"].astype(str)
        print(
            f"{level} materiality policies ({len(policy_ids)}): "
            f"{', '.join(policy_ids) or 'None'}"
        )
    print(f"Largest increase: {result.loc[result['Change $'].idxmax(), 'Policy ID']} ${result['Change $'].max():,.2f}")
    print(f"Largest decrease: {result.loc[result['Change $'].idxmin(), 'Policy ID']} ${result['Change $'].min():,.2f}")
    print(f"Results saved: {args.output}")
    print(f"Segment analysis saved: {segment_output}")
    print(f"Materiality summary saved: {materiality_output}")
    print(f"Top 5 increases saved: {top_increases_output}")
    print(f"Top 5 decreases saved: {top_decreases_output}")
    print(f"Scenario summary saved: {scenario_output}")
    print(f"Scenario segment comparison saved: {scenario_segment_output}")
    print(f"Run metadata saved: {audit_output} (run {run_id})")
    print("Governance: hypothetical only; not approved for binding or quoting; human review required.")
    if exposure_comparison_available:
        print("Exposure attribution: observed old and new exposure values used.")
    else:
        print("Exposure benchmark: held constant at the supplied Exposure value; actual exposure change was not inferred.")

    if args.explain:
        if args.explain.casefold() == "all":
            policies_to_explain = result
        else:
            selected = result["Policy ID"].astype(str).str.casefold() == args.explain.casefold()
            if not selected.any():
                parser.error(f"Policy ID not found: {args.explain}")
            policies_to_explain = result.loc[selected]

        for _, policy in policies_to_explain.iterrows():
            print(f"\n{policy['Policy ID']} — {policy['Premium status']}")
            print(policy["Explanation"])


if __name__ == "__main__":
    main()