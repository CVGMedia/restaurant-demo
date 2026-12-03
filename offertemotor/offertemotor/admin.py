"""Operator dashboard: http://127.0.0.1:8080/admin

Server-rendered HTML, no build step. Access:
  - ADMIN_PASSWORD set   -> browser asks for a password (any username). Use this on a server.
  - ADMIN_PASSWORD unset -> only reachable from this computer (localhost), no password.
Every form carries a CSRF token so other websites cannot trigger actions.
"""
from __future__ import annotations

import base64
import html
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, quote, urlencode, urlparse
from zoneinfo import ZoneInfo

from pydantic import ValidationError

from . import db, engine, report
from .models import ClientProfile

CSRF = secrets.token_urlsafe(32)
TZ = ZoneInfo("Europe/Brussels")


# ---------------------------------------------------------------- helpers

def e(v) -> str:
    return html.escape("" if v is None else str(v))


def local(ts: str | None, with_date: bool = True) -> str:
    if not ts:
        return "-"
    d = datetime.fromisoformat(ts).astimezone(TZ)
    return d.strftime("%d %b %H:%M" if with_date else "%H:%M")


def send_time(ts: str | None) -> str:
    """The moment a scheduled follow-up will really go out (sending hours applied)."""
    if not ts:
        return "-"
    return local(engine.actual_send_time(datetime.fromisoformat(ts)).isoformat())


def euro(v) -> str:
    return f"€ {float(v or 0):,.0f}".replace(",", ".")


STATUS = {"open": ("Running", "info"), "handoff": ("Needs owner", "warn"), "won": ("Won", "ok"),
          "lost": ("Lost", "muted"), "stopped": ("Stopped", "muted"),
          "unfit": ("Not a fit", "muted")}


def badge(status: str) -> str:
    label, kind = STATUS.get(status, (status, "muted"))
    return f'<span class="badge {kind}">{e(label)}</span>'


def csrf_field() -> str:
    return f'<input type="hidden" name="csrf" value="{CSRF}">'


def button_form(action: str, label: str, cls: str = "", confirm: str = "") -> str:
    onsubmit = f' onsubmit="return confirm(\'{e(confirm)}\')"' if confirm else ""
    return (f'<form method="post" action="{e(action)}" class="inline"{onsubmit}>{csrf_field()}'
            f'<button class="{cls}">{e(label)}</button></form>')


def authorised(handler) -> bool:
    password = os.environ.get("ADMIN_PASSWORD", "")
    if password:
        auth = handler.headers.get("Authorization", "")
        if auth.startswith("Basic "):
            try:
                _, _, given = base64.b64decode(auth[6:]).decode().partition(":")
            except (ValueError, UnicodeDecodeError):
                return False
            return secrets.compare_digest(given, password)
        return False
    # No password: only from this computer, and never through a proxy.
    return handler.client_address[0] in ("127.0.0.1", "::1") and not handler.headers.get("X-Forwarded-For")


# ---------------------------------------------------------------- layout

CSS = """
:root{--bg:#f6f5f1;--fg:#1c1e20;--muted:#61666b;--card:#fff;--line:#e2dfd7;--accent:#1f6f4a;--accent-fg:#fff;
--info-bg:#e6f0fa;--info:#1d4f86;--warn-bg:#fdf0d9;--warn:#8a5300;--ok-bg:#e3f3ea;--ok:#1f6f4a;--muted-bg:#eeede8;
--bubble-in:#fff;--bubble-out:#e3f3ea;--danger:#a3322a}
@media (prefers-color-scheme:dark){:root{--bg:#131516;--fg:#e9e8e3;--muted:#a1a5a9;--card:#1c1f21;--line:#2d3134;
--accent:#46ad7a;--accent-fg:#0c120f;--info-bg:#1a2a3b;--info:#9cc3ef;--warn-bg:#3a2c12;--warn:#f2c46d;--ok-bg:#16301f;
--ok:#7fd3a4;--muted-bg:#262a2d;--bubble-in:#22262a;--bubble-out:#173322;--danger:#f08a80}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:var(--accent)}header{background:var(--card);border-bottom:1px solid var(--line)}
.bar{max-width:1100px;margin:0 auto;padding:12px 16px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.brand{font-weight:700;margin-right:12px}nav{display:flex;gap:18px;flex-wrap:wrap}nav a{color:var(--muted);text-decoration:none;padding:6px 2px}
nav a.active{color:var(--fg);border-bottom:2px solid var(--accent)}
main{max-width:1100px;margin:0 auto;padding:20px 16px 60px}h1{font-size:24px;margin:0 0 16px}h2{font-size:17px;margin:0 0 12px}
.mode{max-width:1100px;margin:12px auto 0;padding:0 16px}.mode div{border-radius:10px;padding:10px 14px;font-size:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:16px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:16px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.tile .n{font-size:26px;font-weight:700}.tile .l{color:var(--muted);font-size:13px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;font-size:13px}tr.link{cursor:pointer}tr.link:hover{background:var(--muted-bg)}
.scroll{overflow-x:auto}.badge{display:inline-block;border-radius:99px;padding:1px 9px;font-size:12px;font-weight:600;white-space:nowrap}
.badge.info{background:var(--info-bg);color:var(--info)}.badge.warn{background:var(--warn-bg);color:var(--warn)}
.badge.ok{background:var(--ok-bg);color:var(--ok)}.badge.muted{background:var(--muted-bg);color:var(--muted)}
.muted{color:var(--muted)}.small{font-size:13px}.grid2{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:16px}
@media (max-width:820px){.grid2{grid-template-columns:1fr}}
.thread{display:flex;flex-direction:column;gap:10px}.msg{max-width:85%;border-radius:12px;padding:10px 12px;white-space:pre-wrap;border:1px solid var(--line)}
.msg.in{align-self:flex-start;background:var(--bubble-in)}.msg.out{align-self:flex-end;background:var(--bubble-out)}
.msg.note{align-self:center;background:transparent;border-style:dashed;color:var(--muted);font-size:13px;max-width:95%}
.msg .who{font-size:12px;color:var(--muted);margin-bottom:4px;font-weight:600}
label{display:block;font-weight:600;margin:10px 0 4px;font-size:14px}
input,select,textarea{width:100%;padding:9px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg);font:inherit}
textarea{min-height:80px}button,.btn{display:inline-block;background:var(--accent);color:var(--accent-fg);border:0;border-radius:8px;padding:9px 14px;
font:inherit;font-weight:600;cursor:pointer;text-decoration:none}button.secondary{background:var(--muted-bg);color:var(--fg)}
button.danger{background:transparent;color:var(--danger);border:1px solid var(--line)}form.inline{display:inline}
.actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.chips{display:flex;gap:6px;flex-wrap:wrap}
.chip{background:var(--muted-bg);border-radius:8px;padding:3px 9px;font-size:13px}.flash{background:var(--ok-bg);color:var(--ok);border-radius:10px;padding:10px 14px;margin-bottom:16px}
.error{background:var(--warn-bg);color:var(--warn)}code,.mono{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all}
pre{white-space:pre-wrap;margin:0}.filters{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end}.filters>div{min-width:150px}
.help{color:var(--muted);font-size:13px;margin-top:4px}details summary{cursor:pointer;color:var(--accent)}
"""

NAV = [("overview", "/admin", "Overview"), ("conversations", "/admin/conversations", "Conversations"),
       ("clients", "/admin/clients", "Clients"), ("test", "/admin/test", "Test lab")]


def layout(title: str, body: str, active: str, info: dict, msg: str = "", err: str = "") -> str:
    nav = "".join(f'<a href="{href}" class="{"active" if key == active else ""}">{label}</a>' for key, href, label in NAV)
    if info["live"]:
        mode = ('<div style="background:var(--warn-bg);color:var(--warn)"><b>LIVE mode</b>: messages are really '
                'sent to customers and contractors.</div>')
    else:
        mode = ('<div style="background:var(--info-bg);color:var(--info)"><b>Test mode</b>: nothing is sent. '
                'Messages and alerts only appear here.</div>')
    if not info["claude"]:
        mode += ('<div style="background:var(--warn-bg);color:var(--warn);margin-top:8px"><b>Offline stand-in</b>: '
                 'no Claude API key found, so replies are simple placeholder texts. Add your key to the '
                 '<code>.env</code> file and restart.</div>')
    flash = (f'<div class="flash">{e(msg)}</div>' if msg else "") + (f'<div class="flash error">{e(err)}</div>' if err else "")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width, initial-scale=1"><title>{e(title)} · OfferteMotor</title><style>{CSS}</style>'
            f'</head><body><header><div class="bar"><span class="brand">OfferteMotor</span><nav>{nav}</nav></div></header>'
            f'<div class="mode">{mode}</div><main>{flash}{body}</main></body></html>')


# ---------------------------------------------------------------- pages

def clients(conn) -> list[ClientProfile]:
    return [ClientProfile.model_validate_json(r["profile_json"])
            for r in conn.execute("SELECT profile_json FROM clients ORDER BY created_at")]


def page_overview(conn, info, q) -> str:
    since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(timespec="seconds")
    one = lambda sql, *a: conn.execute(sql, a).fetchone()[0] or 0  # noqa: E731
    leads = one("SELECT COUNT(*) FROM contacts WHERE kind='lead' AND created_at>=?", since)
    warm = sum(1 for r in conn.execute("SELECT qualification_json FROM contacts WHERE kind='lead' AND created_at>=?", (since,))
               if db.loads(r[0]).get("lead_score", 0) >= 4)
    open_q = one("SELECT COUNT(*) FROM contacts WHERE kind='quote' AND status='open'")
    open_v = one("SELECT SUM(quote_value) FROM contacts WHERE kind='quote' AND status='open'")
    won_v = one("SELECT SUM(quote_value) FROM contacts WHERE kind='quote' AND status='won' AND followup_step>0 "
                "AND COALESCE(closed_at, created_at)>=?", since)
    waiting = conn.execute("SELECT * FROM contacts WHERE status='handoff' ORDER BY id DESC LIMIT 20").fetchall()
    tiles = "".join(f'<div class="tile"><div class="n">{n}</div><div class="l">{label}</div></div>' for n, label in [
        (leads, "New leads (30 days)"), (warm, "Warm leads (30 days)"), (open_q, f"Open quotes · {euro(open_v)}"),
        (euro(won_v), "Won after follow-up (30 days)"), (len(waiting), "Waiting for the owner")])

    rows = ""
    for p in clients(conn):
        c = lambda sql, *a, _id=p.id: one(sql, _id, *a)  # noqa: E731
        rows += (f'<tr class="link" onclick="location=\'/admin/clients/{e(p.id)}\'"><td><b>{e(p.company)}</b><div class="muted small">{e(p.trade)}</div></td>'
                 f'<td>{c("SELECT COUNT(*) FROM contacts WHERE client_id=? AND kind=\'lead\' AND created_at>=?", since)}</td>'
                 f'<td>{c("SELECT COUNT(*) FROM contacts WHERE client_id=? AND kind=\'quote\' AND status=\'open\'")}</td>'
                 f'<td>{c("SELECT COUNT(*) FROM contacts WHERE client_id=? AND status=\'handoff\'")}</td>'
                 f'<td>{euro(c("SELECT SUM(quote_value) FROM contacts WHERE client_id=? AND status=\'won\' AND followup_step>0"))}</td></tr>')
    client_table = (f'<div class="card scroll"><h2>Clients</h2><table><tr><th>Client</th><th>Leads 30d</th><th>Open quotes</th>'
                    f'<th>Needs owner</th><th>Won after follow-up</th></tr>{rows}</table></div>' if rows else
                    '<div class="card"><h2>No clients yet</h2><p>Start in <a href="/admin/clients/new">Clients → Add client</a>, '
                    'or try everything first in the <a href="/admin/test">Test lab</a>.</p></div>')

    wait_rows = "".join(f'<tr class="link" onclick="location=\'/admin/c/{r["id"]}\'"><td>{e(r["name"])}</td><td>{e(r["client_id"])}</td>'
                        f'<td>{local(r["created_at"])}</td></tr>' for r in waiting)
    wait = (f'<div class="card scroll"><h2>Waiting for the owner</h2><table><tr><th>Customer</th><th>Client</th><th>Since</th></tr>'
            f'{wait_rows}</table></div>' if waiting else "")
    return f'<h1>Overview</h1><div class="tiles">{tiles}</div>{wait}{client_table}{alerts_card(conn, limit=10)}'


def alerts_card(conn, client_id=None, contact_id=None, limit=15) -> str:
    sql, args = "SELECT * FROM alerts", []
    if contact_id is not None:
        sql += " WHERE contact_id=?"; args.append(contact_id)
    elif client_id:
        sql += " WHERE client_id=?"; args.append(client_id)
    rows = conn.execute(sql + " ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()
    if not rows:
        return '<div class="card"><h2>Alerts to the owner</h2><p class="muted">None yet.</p></div>'
    items = ""
    for r in rows:
        link = f' · <a href="/admin/c/{r["contact_id"]}">open conversation</a>' if r["contact_id"] and contact_id is None else ""
        items += (f'<details class="card" style="margin-bottom:8px"><summary><b>{e(r["subject"])}</b> '
                  f'<span class="muted small">{local(r["created_at"])} · {e(r["client_id"])}{link}</span></summary>'
                  f'<pre class="small" style="margin-top:8px">{e(r["body"])}</pre></details>')
    return f'<div class="card"><h2>Alerts to the owner</h2><p class="help">Exactly what the contractor receives by email.</p>{items}</div>'


def page_conversations(conn, info, q) -> str:
    client, status, kind = q.get("client", ""), q.get("status", ""), q.get("kind", "")
    sql, args = "SELECT * FROM contacts WHERE 1=1", []
    for col, val in (("client_id", client), ("status", status), ("kind", kind)):
        if val:
            sql += f" AND {col}=?"; args.append(val)
    rows = conn.execute(sql + " ORDER BY id DESC LIMIT 300", args).fetchall()
    opt = lambda cur, pairs: "".join(f'<option value="{e(v)}"{" selected" if v == cur else ""}>{e(text)}</option>' for v, text in pairs)  # noqa: E731
    filters = (f'<form class="card filters" method="get"><div><label>Client</label><select name="client">'
               f'{opt(client, [("", "All")] + [(p.id, p.company) for p in clients(conn)])}</select></div>'
               f'<div><label>Status</label><select name="status">{opt(status, [("", "All")] + [(k, v[0]) for k, v in STATUS.items()])}</select></div>'
               f'<div><label>Type</label><select name="kind">{opt(kind, [("", "All"), ("lead", "Lead"), ("quote", "Quote")])}</select></div>'
               f'<div><button>Filter</button></div></form>')
    body = ""
    for r in rows:
        last = conn.execute("SELECT body FROM messages WHERE contact_id=? AND direction!='note' ORDER BY id DESC LIMIT 1",
                            (r["id"],)).fetchone()
        snippet = (last[0][:90] + "…") if last and len(last[0]) > 90 else (last[0] if last else "")
        body += (f'<tr class="link" onclick="location=\'/admin/c/{r["id"]}\'"><td>{local(r["created_at"])}</td>'
                 f'<td><b>{e(r["name"])}</b><div class="muted small">{e(snippet)}</div></td><td>{e(r["client_id"])}</td>'
                 f'<td>{"Quote " + euro(r["quote_value"]) if r["kind"] == "quote" else "Lead"}</td><td>{badge(r["status"])}</td>'
                 f'<td class="small">{send_time(r["next_action_at"]) if r["status"] == "open" else "-"}</td></tr>')
    table = (f'<div class="card scroll"><table><tr><th>Started</th><th>Customer</th><th>Client</th><th>Type</th><th>Status</th>'
             f'<th>Next follow-up</th></tr>{body}</table></div>' if body else '<div class="card muted">No conversations match.</div>')
    return f'<h1>Conversations</h1>{filters}{table}'


def page_conversation(conn, info, cid: int) -> str:
    c = db.get_contact(conn, cid)
    profile = _any_profile(conn, c["client_id"])     # also for paused clients
    qual = db.loads(c["qualification_json"])
    details = db.loads(c["details_json"])
    chips = []
    if qual:
        chips += [f'Score {qual.get("lead_score", "-")}/5', f'Job: {qual.get("job_type", "-")}',
                  f'Postcode: {qual.get("postcode") or "-"}', f'Timing: {qual.get("timeline", "-")}',
                  f'Next: {qual.get("next_action", "-")}']
    if c["kind"] == "quote":
        chips += [f'Quote {details.get("reference") or ""} {euro(c["quote_value"])}'.replace("  ", " "),
                  f'Follow-ups sent: {c["followup_step"]}' + (f'/{len(profile.followup_days)}' if profile else "")]
    chip_html = "".join(f'<span class="chip">{e(x)}</span>' for x in chips)
    company = profile.company if profile else c["client_id"]
    who = {"in": e(c["name"] or "Customer"), "out": f"Assistant · {e(company)}", "note": "System"}
    thread = "".join(f'<div class="msg {m["direction"]}"><div class="who">{who[m["direction"]]} · {local(m["created_at"])}</div>{e(m["body"])}</div>'
                     for m in db.history(conn, cid))
    reason = f'<p class="muted small">{e(qual.get("reason"))}</p>' if qual.get("reason") else ""

    actions = '<div class="card"><h2>Actions</h2>'
    if c["status"] == "open":
        actions += (f'<p class="small muted">Next follow-up: <b>{send_time(c["next_action_at"])}</b> (Brussels time; '
                    f'follow-ups go out Mon–Sat 08:00–20:00)</p>'
                    + button_form(f"/admin/c/{cid}/followup", "Send next follow-up now"))
    actions += '<div class="actions">'
    if c["status"] != "won":
        actions += button_form(f"/admin/c/{cid}/outcome?o=won", "Mark won", "secondary")
    if c["status"] != "lost":
        actions += button_form(f"/admin/c/{cid}/outcome?o=lost", "Mark lost", "secondary")
    if c["status"] in ("open", "handoff"):
        actions += button_form(f"/admin/c/{cid}/stop", "Stop all messages", "danger", "Stop all messages to this customer?")
    actions += '</div></div>'
    test = (f'<div class="card"><h2>Reply as the customer</h2><p class="help">Test how the assistant reacts. In real use '
            f'customer replies arrive by email automatically.</p><form method="post" action="/admin/c/{cid}/reply">{csrf_field()}'
            f'<textarea name="body" required placeholder="Bv. Wat kost dat ongeveer? / Wij gaan akkoord / Stop"></textarea>'
            f'<div class="actions"><button>Send as customer</button></div></form></div>')
    contact_info = (f'<div class="card"><h2>Customer</h2><p>{e(c["name"])}<br><span class="small">{e(c["email"] or "")} '
                    f'{e(c["phone"] or "")}</span><br><span class="small muted">Channel: {e(c["channel"])} · Client: '
                    f'<a href="/admin/clients/{e(c["client_id"])}">{e(company)}</a></span></p></div>')
    return (f'<p class="small"><a href="/admin/conversations">← Conversations</a></p><h1>{e(c["name"])} {badge(c["status"])}</h1>'
            f'<div class="chips" style="margin-bottom:8px">{chip_html}</div>{reason}'
            f'<div class="grid2"><div><div class="card"><h2>Conversation</h2><div class="thread">{thread}</div></div>'
            f'{alerts_card(conn, contact_id=cid)}</div><div>{actions}{test}{contact_info}</div></div>')


def _any_profile(conn, client_id) -> ClientProfile | None:
    try:
        return engine.load_profile(conn, client_id)
    except KeyError:
        return None


def _client_exists(conn, client_id) -> bool:
    return conn.execute("SELECT 1 FROM clients WHERE id=?", (client_id,)).fetchone() is not None


def page_clients(conn, info, q) -> str:
    rows = "".join(
        f'<tr class="link" onclick="location=\'/admin/clients/{e(r["id"])}\'"><td><b>{e(p.company)}</b>'
        f'<div class="muted small">{e(r["id"])}</div></td><td>{e(p.region)}</td><td>{e(p.owner_name)}<div class="muted small">'
        f'{e(p.owner_email)}</div></td><td>{"Active" if r["active"] else "Paused"}</td></tr>'
        for r in conn.execute("SELECT * FROM clients ORDER BY created_at")
        for p in [ClientProfile.model_validate_json(r["profile_json"])])
    table = (f'<div class="card scroll"><table><tr><th>Company</th><th>Region</th><th>Owner</th><th>Status</th></tr>{rows}</table></div>'
             if rows else '<div class="card muted">No clients yet.</div>')
    return f'<h1>Clients</h1><p><a class="btn" href="/admin/clients/new">+ Add client</a></p>{table}'


def lines(v) -> str:
    return "\n".join(v)


def client_form(d: dict, open_questions: list[str] | None = None, error: str = "", draft_ok: bool = True) -> str:
    faq = "\n".join(f"{k} | {v}" for k, v in (d.get("faq") or {}).items())
    field = lambda name, label, help_="", typ="text", req=True: (  # noqa: E731
        f'<label for="{name}">{label}</label><input id="{name}" name="{name}" type="{typ}" value="{e(d.get(name, ""))}"'
        f'{" required" if req else ""}>' + (f'<div class="help">{help_}</div>' if help_ else ""))
    area = lambda name, label, value, help_="": (  # noqa: E731
        f'<label for="{name}">{label}</label><textarea id="{name}" name="{name}">{e(value)}</textarea>'
        + (f'<div class="help">{help_}</div>' if help_ else ""))
    lang = d.get("language", "nl-BE")
    qs = ("<div class='card' style='background:var(--warn-bg);color:var(--warn)'><b>Ask the owner on the onboarding call:</b><ul>"
          + "".join(f"<li>{e(x)}</li>" for x in open_questions) + "</ul></div>") if open_questions else ""
    draft = (f'<div class="card"><h2>Fill this in from their website</h2><p class="help">Claude reads the site and drafts the '
             f'form below. Check every field with the owner; prices and lead times must come from them.</p>'
             f'<form method="post" action="/admin/clients/draft">{csrf_field()}<label>Website address(es), one per line</label>'
             f'<textarea name="urls" required placeholder="https://www.bedrijf.be">{e(d.get("_urls", ""))}</textarea>'
             f'<label>Short id</label><input name="id" value="{e(d.get("id", ""))}" placeholder="bv. dakwerken-peeters" required>'
             f'<label>Owner email</label><input name="owner_email" type="email" value="{e(d.get("owner_email", ""))}" required>'
             f'<div class="actions"><button class="secondary">Draft from website</button></div></form></div>') if draft_ok else ""
    err = f'<div class="flash error">{e(error)}</div>' if error else ""
    importer = (f'<details class="card"><summary>Or paste a ready-made profile (JSON)</summary>'
                f'<form method="post" action="/admin/clients/import" style="margin-top:12px">{csrf_field()}'
                f'<textarea name="profile" class="mono" style="min-height:220px" placeholder="{{ &quot;id&quot;: ... }}"></textarea>'
                f'<div class="actions"><button class="secondary">Import profile</button></div></form></details>')
    return (f'<p class="small"><a href="/admin/clients">← Clients</a></p><h1>Add client</h1>{err}{draft}{importer}{qs}'
            f'<form class="card" method="post" action="/admin/clients/new">{csrf_field()}'
            + field("id", "Short id", "Lowercase, no spaces, e.g. <code>dakwerken-peeters</code>. Start with <code>demo-</code> for a sales-call demo.")
            + field("company", "Company name") + field("trade", "What they do", "e.g. warmtepompen en zonnepanelen")
            + field("region", "Region they serve")
            + f'<label for="language">Language</label><select id="language" name="language"><option value="nl-BE"{" selected" if lang == "nl-BE" else ""}>'
              f'Flemish (Belgium)</option><option value="nl-NL"{" selected" if lang == "nl-NL" else ""}>Dutch (Netherlands)</option></select>'
            + field("owner_name", "Owner first name") + field("owner_email", "Owner email", "Alerts and reports go here. Also the address allowed to BCC quotes.", "email")
            + field("booking_url", "Booking link for site visits", "Their Cal.com / Calendly link. Leave empty if they prefer to call back.", "url", False)
            + area("services", "Services", lines(d.get("services", [])), "One per line.")
            + area("price_guidance", "What the assistant may say about price", d.get("price_guidance", ""),
                   "Only ranges the owner approves. Empty = the assistant says the price follows after a site visit.")
            + area("not_served", "What they don't do", lines(d.get("not_served", [])), "One per line: jobs or regions to politely decline.")
            + area("faq", "Frequently asked questions", faq, "One per line: <code>question | answer</code>")
            + '<div class="actions"><button>Save client</button></div></form>')


def form_to_profile(f: dict) -> dict:
    split = lambda k: [x.strip() for x in f.get(k, "").splitlines() if x.strip()]  # noqa: E731
    faq = {}
    for line in split("faq"):
        qn, _, ans = line.partition("|")
        if qn.strip() and ans.strip():
            faq[qn.strip()] = ans.strip()
    return {"id": f.get("id", "").strip().lower(), "company": f.get("company", "").strip(), "trade": f.get("trade", "").strip(),
            "region": f.get("region", "").strip(), "language": f.get("language", "nl-BE"),
            "owner_name": f.get("owner_name", "").strip(), "owner_email": f.get("owner_email", "").strip(),
            "booking_url": f.get("booking_url", "").strip(), "services": split("services"),
            "price_guidance": f.get("price_guidance", "").strip(), "not_served": split("not_served"), "faq": faq}


def page_client(conn, info, client_id: str, base_url: str) -> str:
    row = conn.execute("SELECT * FROM clients WHERE id=?", (client_id,)).fetchone()
    if row is None:
        raise KeyError(client_id)
    p = ClientProfile.model_validate_json(row["profile_json"])
    reply_domain = os.environ.get("REPLY_DOMAIN") or "&lt;your-reply-domain&gt;"
    demo_link = (f'<tr><th>Sales demo page</th><td><a href="/demo/{e(p.id)}" target="_blank">{e(base_url)}/demo/{e(p.id)}</a>'
                 f'<div class="help">Needs DEMO_ENABLED=1 in .env.</div></td></tr>' if p.id.startswith("demo-") else "")
    setup = (f'<div class="card scroll"><h2>Connect this client</h2><table>'
             f'<tr><th>Website form sends to</th><td><code>POST {e(base_url)}/webhook/lead/{e(p.id)}</code></td></tr>'
             f'<tr><th>Header</th><td><code>X-Api-Token</code>: <details style="display:inline"><summary>show token</summary>'
             f'<code>{e(row["api_token"])}</code></details></td></tr>'
             f'<tr><th>Netlify form / form tools</th><td><details><summary>show full link (contains the token)</summary>'
             f'<code>{e(base_url)}/webhook/form/{e(p.id)}?token={e(row["api_token"])}</code>'
             f'<div class="help">Netlify: Forms → Notifications → Outgoing webhook → paste this as URL.</div></details></td></tr>'
             f'<tr><th>Quotes: BCC address</th><td><code>offerte+{e(p.id)}@{reply_domain}</code></td></tr>{demo_link}</table></div>')
    r = report.build(conn, client_id)
    rep = f'<div class="card"><h2>Report (last 30 days)</h2><pre>{e(report.render_text(r))}</pre></div>'
    rotate = button_form(f"/admin/clients/{p.id}/token", "New token", "secondary",
                         "The old token stops working immediately. Update the link in Netlify (and other forms) after this. Continue?")
    toggle = button_form(f"/admin/clients/{p.id}/active", "Pause client" if row["active"] else "Activate client",
                         "danger" if row["active"] else "secondary",
                         "Pausing stops all replies and follow-ups for this client. Continue?" if row["active"] else "")
    edit = (f'<div class="card"><h2>Profile</h2><p class="help">Everything the assistant knows about this company. '
            f'Edit carefully: the assistant only states facts from here.</p><form method="post" action="/admin/clients/{e(p.id)}">'
            f'{csrf_field()}<textarea name="profile" style="min-height:360px" class="mono">{e(p.model_dump_json(indent=2))}</textarea>'
            f'<div class="actions"><button>Save profile</button></div></form></div>')
    convos = f'<p><a href="/admin/conversations?client={quote(p.id)}">All conversations for this client →</a></p>'
    return (f'<p class="small"><a href="/admin/clients">← Clients</a></p><h1>{e(p.company)} '
            f'{"" if row["active"] else badge("stopped")}</h1>{convos}<div class="grid2"><div>{setup}{edit}</div>'
            f'<div>{rep}<div class="card"><h2>Status</h2>{toggle}<p class="help" style="margin-top:14px">Token leaked '
            f'(e.g. in a screenshot)? Make a new one:</p>{rotate}</div>{alerts_card(conn, client_id=p.id, limit=8)}</div></div>')


def page_test(conn, info, q) -> str:
    cl = clients(conn)
    if not cl:
        return ('<h1>Test lab</h1><div class="card"><p>Add a client first. Fastest: '
                + button_form("/admin/test/example-client", "Add the example client (Voorbeeld Warmtepompen)") + '</p></div>')
    opts = "".join(f'<option value="{e(p.id)}">{e(p.company)}</option>' for p in cl)
    lead = (f'<div class="card"><h2>1. A customer fills in the website form</h2><form method="post" action="/admin/test/lead">{csrf_field()}'
            f'<label>Client</label><select name="client">{opts}</select>'
            f'<label>Customer name</label><input name="name" value="Sofie Peeters" required>'
            f'<label>Postcode</label><input name="postcode" value="2440">'
            f'<label>Question</label><textarea name="message" required>Wij willen onze gasketel vervangen door een warmtepomp. '
            f'Rijwoning uit 1975. Wat kost dat ongeveer?</textarea><div class="actions"><button>Send test lead</button></div></form></div>')
    quote_ = (f'<div class="card"><h2>2. The contractor sends a quote</h2><p class="help">In real use the contractor just BCCs the '
              f'quote email. This form does the same thing directly.</p><form method="post" action="/admin/test/quote">{csrf_field()}'
              f'<label>Client</label><select name="client">{opts}</select>'
              f'<label>Customer name</label><input name="name" value="Tom Wouters" required>'
              f'<label>What the quote is for</label><input name="description" value="Lucht-water warmtepomp 8 kW + buffervat">'
              f'<label>Amount (€)</label><input name="value" type="number" value="14800" min="0" step="1">'
              f'<label>Quote sent</label><select name="days_ago"><option value="0">today</option><option value="3" selected>3 days ago '
              f'(first follow-up is due)</option><option value="10">10 days ago</option></select>'
              f'<div class="actions"><button>Log test quote</button></div></form></div>')
    run = ('<div class="card"><h2>3. Time passes</h2><p class="help">On the server this runs automatically every 15 minutes, '
           'Mon–Sat 08:00–20:00. This button sends everything that is due right now (ignoring the time of day).</p>'
           + button_form("/admin/test/tick", "Send all due follow-ups now")
           + '<p class="help" style="margin-top:14px">Or open a conversation and use <b>Send next follow-up now</b>.</p></div>'
           '<div class="card"><h2>4. Monthly report</h2><p class="help">Normally sent automatically on the 1st.</p>'
           + button_form("/admin/test/reports", "Send monthly reports now", "secondary") + '</div>')
    example = ("" if any(p.id == "voorbeeld-warmtepompen" for p in cl) else
               '<div class="card">' + button_form("/admin/test/example-client", "Add the example client (Voorbeeld Warmtepompen)",
                                                  "secondary") + '</div>')
    return (f'<h1>Test lab</h1><p class="muted">Walk through the whole customer journey. In test mode nothing leaves this '
            f'computer; results appear in Conversations and as alerts.</p><div class="grid2"><div>{lead}{quote_}</div><div>{run}{example}</div></div>')


# ---------------------------------------------------------------- dispatcher

def respond_html(h, code: int, body: str) -> None:
    data = body.encode()
    h.send_response(code)
    h.send_header("Content-Type", "text/html; charset=utf-8")
    h.send_header("Content-Length", str(len(data)))
    h.send_header("Cache-Control", "no-store")
    h.send_header("X-Frame-Options", "DENY")
    h.end_headers()
    h.wfile.write(data)


def redirect(h, location: str, msg: str = "", err: str = "") -> None:
    params = {k: v for k, v in (("msg", msg), ("err", err)) if v}
    if params:
        location += ("&" if "?" in location else "?") + urlencode(params)
    h.send_response(303)
    h.send_header("Location", location)
    h.send_header("Content-Length", "0")
    h.end_headers()


def handle(h, method: str, conn, brain, sender, info: dict) -> None:
    if not authorised(h):
        if os.environ.get("ADMIN_PASSWORD"):
            h.send_response(401)
            h.send_header("WWW-Authenticate", 'Basic realm="OfferteMotor"')
            h.send_header("Content-Length", "0")
            h.end_headers()
        else:
            respond_html(h, 403, "<p>Dashboard is only available on this computer. Set ADMIN_PASSWORD to use it remotely.</p>")
        return

    url = urlparse(h.path)
    parts = url.path.strip("/").split("/")[1:]            # without leading 'admin'
    q = {k: v[0] for k, v in parse_qs(url.query).items()}
    # Behind a host like Render, HTTPS ends at their proxy: X-Forwarded-Proto tells the real scheme.
    scheme = (h.headers.get("X-Forwarded-Proto") or "http").split(",")[0].strip()
    base_url = (os.environ.get("PUBLIC_URL") or f"{scheme}://{h.headers.get('Host', '127.0.0.1:8080')}").rstrip("/")

    if method == "POST":
        length = min(int(h.headers.get("Content-Length", "0")), 200_000)
        form = {k: v[0] for k, v in parse_qs(h.rfile.read(length).decode("utf-8", "replace"), keep_blank_values=True).items()}
        if not secrets.compare_digest(form.get("csrf", ""), CSRF):
            return redirect(h, "/admin", err="That form was outdated (the app restarted). Please try again.")
        return _post(h, parts, q, form, conn, brain, sender, info)

    render = lambda title, body, active: respond_html(h, 200, layout(title, body, active, info, q.get("msg", ""), q.get("err", "")))  # noqa: E731
    try:
        if parts in ([], [""]):
            return render("Overview", page_overview(conn, info, q), "overview")
        if parts == ["conversations"]:
            return render("Conversations", page_conversations(conn, info, q), "conversations")
        if len(parts) == 2 and parts[0] == "c" and parts[1].isdigit():
            return render("Conversation", page_conversation(conn, info, int(parts[1])), "conversations")
        if parts == ["clients"]:
            return render("Clients", page_clients(conn, info, q), "clients")
        if parts == ["clients", "new"]:
            return render("Add client", client_form({}, draft_ok=info["claude"]), "clients")
        if len(parts) == 2 and parts[0] == "clients":
            return render("Client", page_client(conn, info, parts[1], base_url), "clients")
        if parts == ["test"]:
            return render("Test lab", page_test(conn, info, q), "test")
    except KeyError:
        pass
    respond_html(h, 404, layout("Not found", "<h1>Not found</h1>", "", info))


def _post(h, parts, q, form, conn, brain, sender, info) -> None:
    try:
        # conversation actions
        if len(parts) == 3 and parts[0] == "c" and parts[1].isdigit():
            cid, action = int(parts[1]), parts[2]
            back = f"/admin/c/{cid}"
            if action == "reply":
                engine.handle_inbound(conn, brain, sender, cid, form.get("body", "").strip() or "(leeg)")
                return redirect(h, back, "Customer reply processed.")
            if action == "followup":
                ok = engine.send_next_followup_now(conn, brain, sender, cid)
                return redirect(h, back, "Follow-up sent." if ok else "", "" if ok else "No follow-up left to send.")
            if action == "outcome" and q.get("o") in ("won", "lost"):
                engine.mark_outcome(conn, cid, q["o"])
                return redirect(h, back, f"Marked as {q['o']}.")
            if action == "stop":
                conn.execute("UPDATE contacts SET status='stopped', next_action_at=NULL WHERE id=?", (cid,))
                db.add_message(conn, cid, "note", "Gestopt via dashboard.")
                conn.commit()
                return redirect(h, back, "All messages to this customer are stopped.")

        if parts == ["clients", "new"]:
            data = form_to_profile(form)
            try:
                profile = ClientProfile.model_validate(data)
            except ValidationError as ex:
                return respond_html(h, 200, layout("Add client", client_form(data, error=_nice(ex), draft_ok=info["claude"]), "clients", info))
            if not profile.id or not all(ch.isalnum() or ch == "-" for ch in profile.id):
                return respond_html(h, 200, layout("Add client", client_form(data, error="Short id: use only letters, digits and '-'.",
                                                                              draft_ok=info["claude"]), "clients", info))
            if _client_exists(conn, profile.id):
                return respond_html(h, 200, layout("Add client", client_form(data, error="That short id already exists.",
                                                                              draft_ok=info["claude"]), "clients", info))
            engine.add_client(conn, profile)
            return redirect(h, f"/admin/clients/{profile.id}", "Client added. Connect their form with the details below.")

        if parts == ["clients", "import"]:
            try:
                profile = ClientProfile.model_validate_json(form.get("profile", ""))
            except ValidationError as ex:
                return redirect(h, "/admin/clients/new", err=f"Not imported: {_nice(ex)}")
            if not profile.id or not all(ch.isalnum() or ch == "-" for ch in profile.id):
                return redirect(h, "/admin/clients/new", err="Not imported: the id may only use letters, digits and '-'.")
            if _client_exists(conn, profile.id):
                return redirect(h, "/admin/clients/new", err=f"Not imported: a client '{profile.id}' already exists.")
            engine.add_client(conn, profile)
            return redirect(h, f"/admin/clients/{profile.id}", "Profile imported. Connect the form with the details below.")

        if parts == ["clients", "draft"]:
            from .onboarding import draft_profile, fetch_text
            urls = [u.strip() for u in form.get("urls", "").splitlines() if u.strip()][:5]
            base = {"id": form.get("id", "").strip().lower(), "owner_email": form.get("owner_email", "").strip(), "_urls": "\n".join(urls)}
            try:
                profile, questions = draft_profile(base["id"] or "nieuw", base["owner_email"], {u: fetch_text(u) for u in urls})
            except Exception as ex:  # network, site blocked, API problem: show it instead of crashing
                return respond_html(h, 200, layout("Add client", client_form(base, error=f"Could not draft: {ex}"), "clients", info))
            d = json.loads(profile.model_dump_json())
            d.update({"_urls": base["_urls"], "region": "" if d["region"] == "TODO" else d["region"],
                      "owner_name": "" if d["owner_name"] == "TODO" else d["owner_name"]})
            return respond_html(h, 200, layout("Add client", client_form(d, questions), "clients", info,
                                               msg="Draft ready. Check every field, then save."))

        if len(parts) == 3 and parts[0] == "clients" and parts[2] == "token":
            engine.rotate_token(conn, parts[1])
            return redirect(h, f"/admin/clients/{parts[1]}",
                            "New token made. Copy the new full link and paste it in Netlify (Forms → Notifications).")

        if len(parts) == 3 and parts[0] == "clients" and parts[2] == "active":
            conn.execute("UPDATE clients SET active=1-active WHERE id=?", (parts[1],))
            conn.commit()
            return redirect(h, f"/admin/clients/{parts[1]}", "Status changed.")

        if len(parts) == 2 and parts[0] == "clients":
            try:
                profile = ClientProfile.model_validate_json(form.get("profile", ""))
            except ValidationError as ex:
                return redirect(h, f"/admin/clients/{parts[1]}", err=f"Not saved: {_nice(ex)}")
            if profile.id != parts[1]:
                return redirect(h, f"/admin/clients/{parts[1]}", err="Not saved: the id cannot be changed.")
            conn.execute("UPDATE clients SET profile_json=? WHERE id=?", (profile.model_dump_json(), parts[1]))
            conn.commit()
            return redirect(h, f"/admin/clients/{parts[1]}", "Profile saved.")

        # test lab
        if parts == ["test", "example-client"]:
            here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            with open(os.path.join(here, "examples", "client.json"), encoding="utf-8") as f:
                profile = ClientProfile.model_validate(json.load(f))
            if not _client_exists(conn, profile.id):
                engine.add_client(conn, profile)
            return redirect(h, "/admin/test", "Example client added.")
        if parts == ["test", "lead"]:
            cid = engine.handle_new_lead(conn, brain, sender, form["client"], {
                "name": form.get("name", ""), "email": "klant@example.com", "postcode": form.get("postcode", ""),
                "message": form.get("message", "")})
            return redirect(h, f"/admin/c/{cid}", "Test lead received and answered.")
        if parts == ["test", "quote"]:
            days = int(form.get("days_ago", "0") or 0)
            sent = datetime.now(timezone.utc) - timedelta(days=days)
            cid = engine.register_quote(conn, form["client"], {
                "name": form.get("name", ""), "email": "klant@example.com", "value": float(form.get("value") or 0),
                "description": form.get("description", ""), "reference": f"TEST-{secrets.randbelow(9000) + 1000}",
                "sent_at": sent.isoformat()})
            return redirect(h, f"/admin/c/{cid}", "Test quote logged. Use 'Send next follow-up now' to see a follow-up.")
        if parts == ["test", "tick"]:
            now = datetime.now(timezone.utc)
            n = sum(engine.send_followup(conn, brain, sender, c, now) for c in engine.due_contacts(conn, now))
            return redirect(h, "/admin/conversations", f"{n} follow-up(s) sent.")
        if parts == ["test", "reports"]:
            n = report.send_all(conn, sender)
            return redirect(h, "/admin", f"{n} report(s) sent. See the alerts below.")
    except KeyError as ex:
        if "inactive" in str(ex):
            return redirect(h, "/admin/clients", err="This client is paused. Open the client and click 'Activate client' first.")
        return redirect(h, "/admin", err=f"Not found: {ex}")
    except Exception as ex:  # show problems (e.g. API errors) in the app instead of a broken page
        return redirect(h, "/admin", err=f"Something went wrong: {type(ex).__name__}: {ex}")
    respond_html(h, 404, layout("Not found", "<h1>Not found</h1>", "", info))


def _nice(ex: ValidationError) -> str:
    return "; ".join(f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in ex.errors())
