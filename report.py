"""Offline audit timeline with per-event normalized time axis and detailed tables."""
from html import escape
from datetime import datetime


def h(value):
    return escape("—" if value is None else str(value), quote=True)


def display_time(ts):
    return h(ts)


def render(result, min_delay):
    summary = result["events"]
    sections=[]
    for e in summary:
        entries = [("Decision", e["decision_at"], "checkpoint"),
                   ("Signal", e["signal_at"], "checkpoint"),
                   ("Order", e["order_at"], "execution"),
                   ("Fill", e["fill_at"], "execution")]
        for f in e["features"]:
            entries.extend((("Observed — "+f["name"],f["observed_at"],"feature"),
                            ("Available — "+f["name"],f["available_at"],"available")))
        dates=[datetime.fromisoformat(t) for _,t,_ in entries if t is not None]
        start=min(dates);end=max(dates);duration=(end-start).total_seconds()
        decision=(datetime.fromisoformat(e["decision_at"])-start).total_seconds()
        rows=[]
        for label,time,kind in entries:
            if time:
                elapsed=(datetime.fromisoformat(time)-start).total_seconds()
                pos=0 if not duration else round(100*elapsed/duration,5)
                barrier=0 if not duration else round(100*decision/duration,5)
                plot=f'<div class="track" aria-hidden="true"><span class="cutoff" style="left:{barrier}%"></span><span class="point {kind}" style="left:{pos}%"></span></div>'
            else:
                elapsed=None; plot='<em>Not recorded</em>'
            rows.append(f'<tr><th scope="row">{h(label)}</th><td>{display_time(time)}</td><td>{h(elapsed)}</td><td>{plot}</td></tr>')
        reasons=[]
        for issue in e["issues"]:
            plain = issue["issue"].replace("_"," ").title()
            feature = f" — {h(issue['feature'])}" if "feature" in issue else ""
            reasons.append(f"<li><code>{h(issue['issue'])}</code>{feature}<br><small>{h(explain(issue['issue']))}</small></li>")
        if not e["verifiable"]:
            reasons.append("<li><strong>Feature metadata absent</strong><br><small>Cannot validate whether inputs were known at decision time.</small></li>")
        if not reasons:
            reasons.append("<li>No sequencing or delay issues detected in supplied timestamps.</li>")
        state="FLAGGED" if e["issues"] else "UNVERIFIABLE" if not e["verifiable"] else "CLEAN"
        sections.append(f"""<details open data-state="{state}"><summary><span class="pill {state}">{state}</span> <strong>{h(e['id'])}</strong> <span class="sub">{len(e["features"])} features · {len(e["issues"])} issues</span></summary>
        <div class="content"><h3>Why this event was classified</h3><ul>{''.join(reasons)}</ul>
        <h3>Time evidence</h3><p>Each event has its own UTC time scale ({h(start.isoformat())} to {h(end.isoformat())}); the dashed line is decision time. Markers display timestamps, not execution certainty.</p>
        <div class="tablebox"><table><thead><tr><th scope="col">Event / feature</th><th scope="col">Timestamp UTC</th><th scope="col">Seconds after earliest</th><th scope="col">Relative timeline</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
        <p>Signal → fill delay: {h(e['signal_to_fill_seconds'])} seconds.</p></div></details>""")
    body=f"""<header><p class="eyebrow">BACKTEST RELIABILITY • TIMESTAMP EVIDENCE</p><h1>Signal timing audit</h1><p>Trace what information existed at each decision, whether signal/order/fill timestamps follow, and what the metadata cannot prove.</p></header>
    <section class="cards" aria-label="Key metrics"><div><b>Signal events</b><strong>{len(summary)}</strong><small>All supplied rows</small></div><div><b>Flagged events</b><strong>{result["flagged"]}</strong><small>One or more issues</small></div><div><b>Unverifiable events</b><strong>{result["unverifiable"]}</strong><small>Missing feature list details</small></div><div><b>Minimum delay</b><strong>{h(min_delay)} s</strong><small>Signal to fill policy</small></div></section>
    <section class="controls"><label>Filter <select id="status"><option value="">All events</option><option>FLAGGED</option><option>UNVERIFIABLE</option><option>CLEAN</option></select></label><button type="button" id="expand">Expand all</button><button type="button" id="collapse">Collapse all</button><span role="status" id="count" aria-live="polite">{len(summary)} events shown</span></section>
    <p><b>Markers:</b> navy = decision/signal, blue = order/fill, neutral = observed, green = available. Exact timestamps are shown in the table. Categories can overlap; flagged wins for filtering. No network connection required.</p><div id="events">{''.join(sections)}</div>
    <footer>Evidence audit only. Input timestamps do not prove that live data, first publication times, equal-timestamp order or revisions were modeled correctly. Not trading advice or an execution system.</footer>"""
    return document(body)


def explain(code):
    return {
        "AVAILABILITY_BEFORE_OBSERVATION":"Availability precedes observation; upstream timestamps are inconsistent.",
        "FEATURE_LOOKAHEAD":"Observation or availability is later than the decision timestamp.",
        "SIGNAL_BEFORE_DECISION":"Signal was emitted before the recorded decision.",
        "ORDER_BEFORE_SIGNAL":"Order timestamp precedes the signal.",
        "FILL_WITHOUT_ORDER":"Fill exists without an order timestamp.",
        "FILL_BEFORE_ORDER":"Fill timestamp precedes the order.",
        "EXECUTION_DELAY_TOO_SHORT":"Signal-to-fill delay is shorter than the configured lower bound.",
    }[code]


def document(body):
    return """<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Signal timing evidence</title><style>
    *{box-sizing:border-box}body{background:#f3f6fa;color:#12263b;margin:0;font:15px/1.6 system-ui,sans-serif}main{max-width:1140px;padding:28px;margin:auto}header{background:#243b60;color:white;padding:34px 26px;border-radius:14px}h1{font-size:clamp(2rem,6vw,4rem);line-height:1.05;margin:3px 0 10px}.eyebrow{font-size:12px;letter-spacing:.14em;font-weight:700;color:#c9e2fb}header p{margin:4px 0;max-width:860px}.cards{margin:20px 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px}.cards>div,details,.controls{background:white;border:1px solid #d8e1e9;border-radius:12px}.cards>div{padding:17px}.cards strong{display:block;font-size:28px}.cards small,.sub,small{color:#47586f}.controls{display:flex;flex-wrap:wrap;gap:14px;align-items:center;padding:10px 16px}.controls button,select{padding:5px 10px;font:inherit;background:#fff;color:#183350;border:1px solid #61748b;border-radius:6px}.controls button{cursor:pointer}:focus-visible{outline:3px solid #185db4;outline-offset:3px}details{margin-bottom:12px}summary{padding:14px 18px;cursor:pointer}summary .sub{margin-left:7px}.content{padding:6px 18px 14px;border-top:1px solid #e2e8ee}h3{margin:9px 0;font-size:16px}.pill{font-size:12px;font-weight:800;padding:3px 6px;border-radius:9px}.FLAGGED{color:#8b1525;background:#ffdde1}.UNVERIFIABLE{color:#704000;background:#ffebcb}.CLEAN{color:#125042;background:#d8ede3}.tablebox{overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}td,th{border-bottom:1px solid #e1e8ee;text-align:left;padding:10px 8px;white-space:nowrap}thead{background:#edf3f8}th[scope=row]{max-width:300px;white-space:normal;overflow-wrap:anywhere}.track{height:18px;margin:0 10px;position:relative;width:180px;border-bottom:2px solid #b9c6d4}.point{position:absolute;bottom:-5px;width:9px;height:9px;border-radius:50%;transform:translateX(-50%);background:#28466f}.available{background:#0e7a59}.feature{background:#8996a5}.execution{background:#266db0}.cutoff{height:20px;position:absolute;bottom:-2px;border-left:2px dashed #9c2a3a}li{margin:4px 0}footer{color:#47586f;padding:12px}[hidden]{display:none!important}@media(max-width:650px){main{padding:10px}header{padding:22px 16px}}
    </style></head><body><main>""" + body + """</main><script>
    (()=>{const select=document.getElementById('status'),rows=[...document.querySelectorAll('#events details')],count=document.getElementById('count');function filter(){let n=0;for(const r of rows){r.hidden=!!select.value&&r.dataset.state!==select.value;if(!r.hidden)n++;}count.textContent=n+' of '+rows.length+' events shown';}
    select.addEventListener('change',filter);document.getElementById('expand').addEventListener('click',()=>{for(const r of rows)if(!r.hidden)r.open=true;});document.getElementById('collapse').addEventListener('click',()=>{for(const r of rows)if(!r.hidden)r.open=false;});})();
    </script></body></html>"""
