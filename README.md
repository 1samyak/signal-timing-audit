# signal-timing-audit

Detect feature-time leakage and impossible signal-to-execution sequencing in strategy logs.

## Quick start

Python 3.10+; no third-party dependencies.

```bash
python tool.py example.json
python -m unittest discover -v
```

This repository includes a complete synthetic input fixture, so neither a broker
account nor market data access is needed. Decimal results are JSON strings to
retain their precision; counts and flags are ordinary JSON numbers/booleans.
The command exits 2 on malformed input. Import `analyze(payload)` to use it in
your own scripts.

## Input and interpretation

Each event provides unique id, decision_at, signal_at, optional order_at and fill_at, and a features list. Each feature records name, observed_at (time the observation happened) and available_at (time it could be known). Every time requires an explicit timezone. Validate observation <= availability <= decision, decision <= signal <= order <= fill, and optional minimum delay from signal to fill. Unfilled orders remain legitimate. Empty features are explicitly unverifiable.

The tool audits metadata you supply. It cannot prove a dataset has no revision bias, that a live feed matches historical availability, or that equal timestamp events really happened in the recorded order. It does not reconstruct cross-sectional signal generation. For daily bars, distinguish close timestamps from bar start timestamps rather than assigning all values midnight.

## Example output highlights

The suspect signal has both FEATURE_LOOKAHEAD and EXECUTION_DELAY_TOO_SHORT; the first event is clean.

All data is synthetic. This is an engineering/diagnostic utility rather than
a trading recommendation, execution system, or a promise of results. Check
your source data, timestamps, units, and fee assumptions before relying on it.

## License

MIT.

## Offline evidence timeline

Download and open [the generated HTML example](example-report.html) in your
browser. Each event has a normalized timeline with a decision-time cutoff,
exact UTC timestamp and relative offset table, issue explanations, and explicit
missing order/fill markers. Filter by clean, flagged, or unverifiable; expand or
collapse evidence groups; no server, CDN, or external scripts. The original
JSON example remains unchanged; `scenario.json` adds missing metadata,
impossible sequencing and a legitimate unfilled order.

```bash
python tool.py scenario.json --html timing-evidence.html
python tool.py scenario.json --detailed
# CI-friendly: flag questionable events AND missing feature provenance
python tool.py scenario.json --fail-on-issue
```

The report's timeline uses a separate relative scale for each event; compare
exact timestamps rather than marker positions across events. A dashed line is
the decision timestamp. Flags take precedence over unverifiable for filtering,
so totals can overlap. Exit codes: 0 audit completed or clean gate; 1 flagged
or unverifiable events only when requested; 2 malformed input. On a failed
gate, JSON output and requested HTML are still written. Reports contain source
metadata, so store them locally if sensitive.
