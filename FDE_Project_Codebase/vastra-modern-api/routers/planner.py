"""/v1/planner — the daily P2 risk list in the Week 1 service, with the planner in charge (Week 2, section 7.4).

  GET  /v1/planner/risk-list?date=YYYY-MM-DD   the list in force (model or rule) with each row's latest decision
  POST /v1/planner/risk-list/{row_id}/decision approve | edit (qty + reason) | reject (reason required)
  GET  /v1/planner/override-review?days=7      weekly review: many overrides mean the model needs attention
  GET  /v1/planner/mode   PUT /v1/admin/p2-mode the kill switch: one setting returns planners to the rule list
  GET  /v1/planner/page                        one simple HTML page for the demo

The P2 job writes both lists every day; this service only reads them. Every decision is a named, audited action.
"""
import csv
import datetime as dt
import json
import os
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, model_validator

from vastra_api import config, db
from vastra_api.audit import record
from vastra_api.security import Principal, require

router = APIRouter(prefix="/v1", tags=["planner (Week 2)"])

REASONS = ("local_knowledge", "supplier_issue", "promotion_change", "model_wrong")


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _mode(con) -> dict:
    r = con.execute("SELECT * FROM settings WHERE key='p2_mode'").fetchone()
    return dict(r) if r else {"key": "p2_mode", "value": "model", "updated_by": "default", "updated_at": None}


def _latest_date() -> Optional[str]:
    d = config.settings.p2_risk_dir
    if not os.path.isdir(d):
        return None
    days = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json"))
    return days[-1] if days else None


def _load_list(day: str, con) -> dict:
    path = os.path.join(config.settings.p2_risk_dir, f"{day}.json")
    if not os.path.exists(path):
        raise HTTPException(404, f"no P2 risk list for {day}: run `python -m vastra_p2 daily-list` first")
    with open(path) as f:
        manifest = json.load(f)
    mode = _mode(con)
    in_force = "rule" if mode["value"] == "rule" else manifest["in_force"]
    why = "kill switch: P2 mode set to rule" if mode["value"] == "rule" else manifest["why"]
    file = os.path.join(config.settings.p2_risk_dir, f"{day}_{in_force}.csv")
    with open(file, newline="") as f:
        rows = list(csv.DictReader(f))
    return {"manifest": manifest, "in_force": in_force, "why": why, "rows": rows}


def _decisions(con, day: str) -> dict:
    out = {}
    for r in con.execute("SELECT * FROM planner_decisions WHERE list_date=? ORDER BY decision_id", (day,)):
        out[r["row_id"]] = dict(r)           # latest decision wins
    return out


@router.get("/planner/risk-list")
def risk_list(date: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
              _: Principal = Depends(require("planner"))):
    day = date or _latest_date()
    if not day:
        raise HTTPException(404, "no P2 risk lists yet")
    con = db.connect()
    try:
        lst = _load_list(day, con)
        dec = _decisions(con, day)
    finally:
        con.close()
    rows = [{**r, "decision": dec.get(r["row_id"])} for r in lst["rows"]]
    pending = sum(1 for r in rows if r["decision"] is None)
    return {"list_date": day, "method_in_force": lst["in_force"], "why": lst["why"], "k": lst["manifest"]["k"],
            "already_sold_out": lst["manifest"].get("already_sold_out"), "pending": pending, "rows": rows}


class DecisionIn(BaseModel):
    action: Literal["approve", "edit", "reject"]
    reason_code: Optional[Literal["local_knowledge", "supplier_issue", "promotion_change", "model_wrong"]] = None
    note: Optional[str] = Field(None, max_length=300)
    qty: Optional[int] = Field(None, ge=0, le=10000)

    @model_validator(mode="after")
    def _rules(self):
        if self.action in ("reject", "edit") and not self.reason_code:
            raise ValueError(f"a {self.action} needs a reason_code: one of {', '.join(REASONS)}")
        if self.action == "edit" and self.qty is None:
            raise ValueError("an edit needs the new qty")
        return self


@router.post("/planner/risk-list/{row_id}/decision", status_code=201)
def decide(row_id: str, d: DecisionIn, request: Request, who: Principal = Depends(require("planner"))):
    if not who.user:
        raise HTTPException(403, "decisions need a named planner key, not a shared service key")
    day = row_id.split(":")[0]
    con = db.connect()
    try:
        lst = _load_list(day, con)
    finally:
        con.close()
    row = next((r for r in lst["rows"] if r["row_id"] == row_id), None)
    if row is None:
        raise HTTPException(404, f"{row_id} is not on the {lst['in_force']} list for {day}")
    qty = d.qty if d.action == "edit" else (int(row["suggested_order_qty"]) if d.action == "approve" else 0)
    with db.tx() as con:
        cur = con.execute("INSERT INTO planner_decisions (row_id, list_date, method, action, reason_code, note, qty, "
                          "decided_by, decided_at) VALUES (?,?,?,?,?,?,?,?,?)",
                          (row_id, day, lst["in_force"], d.action, d.reason_code, d.note, qty, who.actor, _now()))
        record(con, who, f"p2.{d.action}", row_id,
               {"method": lst["in_force"], "reason_code": d.reason_code, "note": d.note, "qty": qty,
                "suggested_qty": int(row["suggested_order_qty"]),
                "reasons": [row["reason_1"], row["reason_2"], row["reason_3"]]}, request.state.request_id)
    return {"decision_id": cur.lastrowid, "row_id": row_id, "action": d.action, "qty": qty,
            "reason_code": d.reason_code, "decided_by": who.actor}


@router.get("/planner/override-review")
def override_review(days: int = Query(7, ge=1, le=90), _: Principal = Depends(require("planner"))):
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    con = db.connect()
    try:
        rows = [dict(r) for r in con.execute(
            "SELECT method, action, COALESCE(reason_code,'-') reason_code, COUNT(*) n FROM planner_decisions "
            "WHERE decided_at >= ? GROUP BY 1,2,3 ORDER BY n DESC", (since,))]
    finally:
        con.close()
    total = sum(r["n"] for r in rows)
    overrides = sum(r["n"] for r in rows if r["action"] != "approve")
    share = overrides / total if total else 0
    return {"since": since, "decisions": total, "overrides": overrides, "override_share": round(share, 3),
            "by_reason": rows,
            "attention": "many overrides: review the model" if total >= 20 and share > 0.3 else "ok"}


@router.get("/planner/mode")
def get_mode(_: Principal = Depends(require("planner"))):
    con = db.connect()
    try:
        return _mode(con)
    finally:
        con.close()


class ModeIn(BaseModel):
    mode: Literal["model", "rule"]
    reason: str = Field(..., min_length=5, max_length=200)


@router.put("/admin/p2-mode", tags=["admin"])
def set_mode(m: ModeIn, request: Request, who: Principal = Depends(require("p2:mode"))):
    """Kill switch. 'rule' returns every planner to the rule list immediately; 'model' follows the acceptance gate."""
    with db.tx() as con:
        old = _mode(con)["value"]
        con.execute("INSERT INTO settings VALUES ('p2_mode',?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, "
                    "updated_by=excluded.updated_by, updated_at=excluded.updated_at", (m.mode, who.actor, _now()))
        record(con, who, "p2.mode.set", "p2_mode", {"from": old, "to": m.mode, "reason": m.reason},
               request.state.request_id)
    return {"p2_mode": m.mode, "was": old, "set_by": who.actor}


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Vastra P2 daily risk list</title>
<style>body{font:14px system-ui,sans-serif;margin:24px;color:#222}table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top}th{background:#f4f4f4}
.r{color:#555;font-size:12px}button{margin:2px}#bar{margin-bottom:12px}.done{color:#2a7a2a}.rej{color:#a33}</style>
</head><body><h2>P2 daily risk list</h2>
<div id="bar">API key <input id="key" value="dev-anita-key" size="16"> date <input id="day" size="10">
<button onclick="load()">Load</button> <span id="info"></span></div>
<table><thead><tr><th>#</th><th>SKU</th><th>Store</th><th>Tier</th><th>Cover (days)</th><th>Suggested qty</th>
<th>Reasons</th><th>Decision</th></tr></thead><tbody id="rows"></tbody></table>
<script>
const H=()=>({"X-API-Key":document.getElementById("key").value,"Content-Type":"application/json"});
async function load(){const d=document.getElementById("day").value;
 const r=await fetch("/router-v2/v1/planner/risk-list"+(d?"?date="+d:""),{headers:H()});const j=await r.json();
 if(!r.ok){document.getElementById("info").textContent=j.detail;return}
 document.getElementById("day").value=j.list_date;
 document.getElementById("info").textContent=`list in force: ${j.method_in_force} (${j.why}) · pending ${j.pending}`;
 document.getElementById("rows").innerHTML=j.rows.map(x=>`<tr><td>${x.rank}</td><td>${x.sku_id}<div class=r>${x.product}</div></td>
 <td>${x.location_id}</td><td>${x.store_tier}</td><td>${x.days_of_cover}</td><td>${x.suggested_order_qty}</td>
 <td class=r>${x.reason_1}<br>${x.reason_2}<br>${x.reason_3}</td><td>${x.decision?`<span class=${x.decision.action=="reject"?"rej":"done"}>${x.decision.action}${x.decision.reason_code?" ("+x.decision.reason_code+")":""} by ${x.decision.decided_by}</span>`:
 `<button onclick="act('${x.row_id}','approve')">Approve</button><button onclick="act('${x.row_id}','edit')">Edit</button><button onclick="act('${x.row_id}','reject')">Reject</button>`}</td></tr>`).join("")}
async function act(id,action){const b={action};
 if(action!="approve"){b.reason_code=prompt("Reason: local_knowledge, supplier_issue, promotion_change, model_wrong","local_knowledge");if(!b.reason_code)return;b.note=prompt("Note (optional)")||null}
 if(action=="edit"){b.qty=parseInt(prompt("New quantity","0"))}
 const r=await fetch(`/router-v2/v1/planner/risk-list/${encodeURIComponent(id)}/decision`,{method:"POST",headers:H(),body:JSON.stringify(b)});
 if(!r.ok){alert(JSON.stringify((await r.json()).detail))}load()}
load();</script></body></html>"""


@router.get("/planner/page", response_class=HTMLResponse, include_in_schema=False)
def page():
    return PAGE
