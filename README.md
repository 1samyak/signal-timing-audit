# Signal Timing Audit

A dataset's observation time isn't necessarily the time it became usable. A strategy that relies on a closing bar, filing or revised value before it was actually available may look better in a backtest than its timestamp trail justifies. This tool checks that trail from observation and availability through decision, signal, order and fill.

## Inspect the evidence

Python 3.10+ and the standard library are sufficient.

```sh
python tool.py example.json
python tool.py scenario.json --html timing-evidence.html
```

The small example has one clean signal and one with `FEATURE_LOOKAHEAD` and `EXECUTION_DELAY_TOO_SHORT`. The extended [scenario](scenario.json) also includes missing feature metadata, impossible sequencing, and an unfilled order.

Open [the generated HTML example](example-report.html) locally after downloading it. Each event has its own relative UTC time scale, a dashed decision-time cutoff, exact timestamps and offsets, issue explanations, and explicit missing-order/fill markers. Filter to clean, flagged or unverifiable events and expand or collapse each evidence group. Flags take precedence in the filter, so totals can overlap. Compare exact timestamps across events rather than marker placements. No server or external scripts are required.

## Which timestamps matter?

Every record has a unique ID, `decision_at`, `signal_at`, optional `order_at` and `fill_at`, and a features list. A feature has a name, `observed_at` (when the value happened) and `available_at` (when it could actually be used). All timestamps require an explicit timezone.

The audit expects observation ≤ availability ≤ decision, followed by decision ≤ signal ≤ order ≤ fill for present stages. Set `min_execution_delay_seconds` to impose a minimum signal-to-fill delay. A fill without an order timestamp is flagged; an unfilled order is legitimate. An empty feature list cannot substantiate availability.

```sh
python tool.py scenario.json --detailed
python tool.py scenario.json --html timing-evidence.html --fail-on-issue
```

`--detailed` adds timeline metadata to the JSON; it is also available via `analyze(payload, detailed=True)`. The optional CI gate exits 1 on flagged **or** unverifiable events while still writing JSON and any requested HTML. Normal successful reports exit 0; malformed input exits 2. Decimal results are strings.

This audits supplied metadata, not the source of that metadata. It cannot establish that historical revisions were handled correctly, that a live feed matched the recorded availability or that events sharing a timestamp occurred in the given order. Daily observation, market close and data publication times should not be conflated. All fixtures are synthetic. Keep sensitive reports local.

## Tests

```sh
python -m unittest discover -v
```

[MIT license](LICENSE).
