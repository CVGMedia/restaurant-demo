"""Live sales demo: during a call the prospect fills in a form and sees the AI reply within seconds.

Make it personal: before the call run
    python -m offertemotor draft-profile demo-<prospect> you@yourdomain https://their-site.be > clients/demo-<prospect>.json
    python -m offertemotor add-client clients/demo-<prospect>.json
then share  https://app.<yourdomain>/demo/demo-<prospect>  on the call. The reply speaks as THEIR company.

Safety: only client ids starting with 'demo-' are exposed; nothing is ever sent by email/WhatsApp;
requests are rate-limited per IP and per day because each one costs an API call.
Set DEMO_ENABLED=1 on the server to switch the page on.
"""
from __future__ import annotations

import html
import os
import threading
import time
from collections import defaultdict, deque

from . import db, engine


class CaptureSender:
    """Records messages instead of sending them."""

    def __init__(self):
        self.customer: list[str] = []
        self.owner: list[str] = []

    def send(self, contact, profile, body, html=None):
        self.customer.append(body)

    def notify_owner(self, profile, subject, body, attachments=None):
        self.owner.append(f"{subject}\n{body}")


class RateLimiter:
    def __init__(self, per_ip_per_hour: int = 6, per_day: int = 100):
        self.per_ip, self.per_day = per_ip_per_hour, per_day
        self.hits: dict[str, deque] = defaultdict(deque)
        self.day: deque = deque()
        self.lock = threading.Lock()

    def allow(self, ip: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        with self.lock:
            for q, window in ((self.hits[ip], 3600), (self.day, 86400)):
                while q and q[0] < now - window:
                    q.popleft()
            if len(self.hits[ip]) >= self.per_ip or len(self.day) >= self.per_day:
                return False
            self.hits[ip].append(now)
            self.day.append(now)
            return True


def enabled() -> bool:
    return os.environ.get("DEMO_ENABLED") == "1"


def is_demo_client(client_id: str) -> bool:
    return client_id.startswith("demo-")


def run(conn, brain, client_id: str, form: dict) -> dict:
    """Process a demo lead exactly like a real one; return what would have been sent."""
    lead = {k: str(form.get(k, ""))[:1000] for k in ("name", "postcode", "message")}
    lead["email"] = "demo@example.invalid"      # never a real address: nothing can be sent
    cap = CaptureSender()
    started = time.time()
    contact_id = engine.handle_new_lead(conn, brain, cap, client_id, lead)
    # Demo contacts must never be followed up by the scheduler.
    conn.execute("UPDATE contacts SET status='stopped', next_action_at=NULL WHERE id=?", (contact_id,))
    conn.commit()
    qual = db.loads(db.get_contact(conn, contact_id)["qualification_json"])
    return {
        "reply": cap.customer[0] if cap.customer else "",
        "owner_alert": cap.owner[0] if cap.owner else "",
        "seconds": round(time.time() - started, 1),
        "lead_score": qual.get("lead_score"),
        "next_action": qual.get("next_action"),
    }


PAGE = """<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Demo {company}</title>
<style>
:root{{--bg:#f7f6f2;--fg:#1b1d1f;--muted:#5d6166;--card:#fff;--line:#e3e1da;--accent:#1f6f4a;--accent-fg:#fff}}
@media (prefers-color-scheme:dark){{:root{{--bg:#141617;--fg:#ecebe6;--muted:#a3a7ab;--card:#1d2022;--line:#2c3033;--accent:#3fa774;--accent-fg:#0d1210}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
.wrap{{max-width:640px;margin:0 auto;padding:24px 16px}}h1{{font-size:24px;margin:0 0 4px}}p.sub{{color:var(--muted);margin:0 0 20px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:16px}}
label{{display:block;font-weight:600;margin:10px 0 4px}}input,textarea{{width:100%;padding:10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg);font:inherit}}
button{{margin-top:14px;background:var(--accent);color:var(--accent-fg);border:0;border-radius:10px;padding:12px 18px;font:inherit;font-weight:600;cursor:pointer}}
button:disabled{{opacity:.6}}.msg{{white-space:pre-wrap}}.meta{{color:var(--muted);font-size:14px;margin-top:8px}}
.hidden{{display:none}}h2{{font-size:16px;margin:0 0 8px}}
</style></head><body><div class="wrap">
<h1>{company}</h1><p class="sub">Doe alsof u een klant bent. U ziet meteen wat de assistent zou antwoorden.</p>
<form id="f" class="card">
<label for="name">Naam</label><input id="name" name="name" required value="Sofie">
<label for="postcode">Postcode</label><input id="postcode" name="postcode" value="">
<label for="message">Uw vraag</label><textarea id="message" name="message" rows="4" required placeholder="Bv. Wij willen onze gasketel vervangen. Wat kost dat ongeveer?"></textarea>
<button id="b" type="submit">Verstuur aanvraag</button>
</form>
<div id="out" class="hidden">
<div class="card"><h2>Antwoord aan de klant</h2><div id="reply" class="msg"></div><div id="meta" class="meta"></div></div>
<div class="card" id="alertcard"><h2>Melding aan de zaakvoerder</h2><div id="alert" class="msg"></div></div>
</div>
<script>
const f=document.getElementById('f'),b=document.getElementById('b');
f.addEventListener('submit',async e=>{{e.preventDefault();b.disabled=true;b.textContent='Bezig...';
try{{const r=await fetch(location.pathname+'/lead',{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify(Object.fromEntries(new FormData(f)))}});const d=await r.json();
if(!r.ok)throw new Error(d.error||'fout');
document.getElementById('reply').textContent=d.reply||'(doorgegeven aan de zaakvoerder)';
document.getElementById('meta').textContent='Antwoord na '+d.seconds+' seconden · score '+(d.lead_score??'-')+'/5';
document.getElementById('alert').textContent=d.owner_alert||'(geen melding nodig)';
document.getElementById('out').classList.remove('hidden');}}
catch(err){{alert('Even geduld en probeer opnieuw: '+err.message)}}
finally{{b.disabled=false;b.textContent='Verstuur aanvraag'}}}});
</script></div></body></html>"""


def page(company: str) -> str:
    return PAGE.format(company=html.escape(company))
