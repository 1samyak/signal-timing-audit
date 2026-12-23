"""Detect feature-time leakage and impossible signal-to-execution sequencing in strategy logs."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone


def dec(value, field, *, minimum=None, strict=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"{field}: expected decimal")
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field}: expected finite decimal") from None
    if not n.is_finite():
        raise ValueError(f"{field}: expected finite decimal")
    if minimum is not None and (n <= minimum if strict else n < minimum):
        raise ValueError(f"{field}: out of range")
    return n


def ts(value):
    try:
        d = datetime.fromisoformat(value[:-1] + "+00:00" if isinstance(value, str) and value.endswith("Z") else value)
        if d.tzinfo is None or d.utcoffset() is None:
            raise ValueError
        return d.astimezone(timezone.utc)
    except (TypeError, ValueError):
        raise ValueError("timestamp must be ISO-8601 with explicit timezone") from None


def side(value):
    if value not in ("BUY", "SELL"):
        raise ValueError("side must be BUY or SELL")
    return 1 if value == "BUY" else -1


def nonempty(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}: expected nonempty string")
    return value

def analyze(payload, *, detailed=False):
    minimum_delay=dec(payload.get("min_execution_delay_seconds",0),"min_execution_delay_seconds",minimum=0)
    rows=[];seen=set()
    for e in payload["events"]:
        eid=nonempty(e["id"],"id")
        if eid in seen:raise ValueError("duplicate signal id")
        seen.add(eid)
        decision=ts(e["decision_at"])
        signal=ts(e["signal_at"])
        order_raw=e.get("order_at"); fill_raw=e.get("fill_at")
        order=ts(order_raw) if order_raw is not None else None
        fill=ts(fill_raw) if fill_raw is not None else None
        issues=[]; feature_names=set(); feature_metadata=[]
        for f in e["features"]:
            name=nonempty(f["name"],"feature name")
            if name in feature_names:raise ValueError("duplicate feature")
            feature_names.add(name)
            observed=ts(f["observed_at"])
            available=ts(f["available_at"])
            feature_metadata.append({"name":name, "observed_at":observed.isoformat(), "available_at":available.isoformat()})
            if available<observed: issues.append({"issue":"AVAILABILITY_BEFORE_OBSERVATION","feature":name})
            if available>decision or observed>decision: issues.append({"issue":"FEATURE_LOOKAHEAD","feature":name})
        if signal<decision:issues.append({"issue":"SIGNAL_BEFORE_DECISION"})
        if order is not None and order<signal:issues.append({"issue":"ORDER_BEFORE_SIGNAL"})
        if fill is not None and order is None:issues.append({"issue":"FILL_WITHOUT_ORDER"})
        if fill is not None:
            if order is not None and fill<order:issues.append({"issue":"FILL_BEFORE_ORDER"})
            if dec((fill-signal).total_seconds(),"delay")<minimum_delay:
                issues.append({"issue":"EXECUTION_DELAY_TOO_SHORT"})
        rows.append({"id":eid,"issues":issues,"verifiable":bool(e["features"]),
                     "signal_to_fill_seconds":None if fill is None else dec((fill-signal).total_seconds(),"delay"),
                     **({"decision_at": decision.isoformat(), "signal_at":signal.isoformat(),
                         "order_at":order.isoformat() if order else None, "fill_at":fill.isoformat() if fill else None,
                         "features":feature_metadata} if detailed else {})})
    return {"events":rows,"flagged":sum(bool(r["issues"]) for r in rows),
            "unverifiable":sum(not r["verifiable"] for r in rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to a JSON input file")
    parser.add_argument("--detailed", action="store_true", help="Include timeline metadata in JSON output")
    parser.add_argument("--html", help="Write standalone timeline report to this path")
    parser.add_argument("--fail-on-issue", action="store_true", help="Exit 1 on flagged OR unverifiable events")
    args = parser.parse_args()
    try:
        with open(args.input, encoding="utf-8") as f:
            payload = json.load(f, parse_float=Decimal)
        result = analyze(payload, detailed=args.detailed)
        if args.html:
            from report import render
            from pathlib import Path
            Path(args.html).write_text(render(analyze(payload, detailed=True),
                                             payload.get("min_execution_delay_seconds",0)), encoding="utf-8")
        print(json.dumps(result, indent=2, default=str, allow_nan=False))
        if args.fail_on_issue and (result["flagged"] or result["unverifiable"]):
            return 1
        return 0
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
