# OfferteMotor on offertemotor.com (dogfooding)

Goal: a contractor fills in the demo form on offertemotor.com and gets a personal reply from
OfferteMotor within a minute. You get an alert, the conversation is in your dashboard.

```
offertemotor.com form ──(Netlify outgoing webhook)──> app.offertemotor.com/webhook/form/offertemotor?token=…
                                                        │
                                       Claude writes the reply, the app sends it by email
                                       (from assistent@offertemotor.com, replies go to your own inbox)
```

## 1. Email sending (Resend, free tier)
1. Create an account at resend.com.
2. Domains → Add domain → `offertemotor.com`, region EU.
3. Resend shows a few DNS records (TXT for DKIM, MX + TXT for a `send` subdomain). Add each one in
   Combell → DNS & forwarding management → offertemotor.com, exactly as shown. Do not touch the existing records.
4. Wait until Resend says the domain is **Verified**.
5. API Keys → create a key with "Sending access". Copy it (you see it only once).
   SMTP settings for the app: host `smtp.resend.com`, port `465`, user `resend`, password = that key.

## 2. Hosting the app (Render, about $7/month — check current price)
1. Create an account at render.com, sign in with GitHub, give access to the repository.
2. New → **Blueprint** → choose the repository and the branch with OfferteMotor. Render reads `render.yaml`.
3. Fill in the secret values it asks for:
   - `ANTHROPIC_API_KEY`: your Claude key (a new one, not the one shown in a screenshot)
   - `ADMIN_PASSWORD`: a long password for the dashboard
   - `SMTP_HOST` `smtp.resend.com`, `SMTP_USER` `resend`, `SMTP_PASS` the Resend key,
     `SMTP_FROM` `assistent@offertemotor.com`
4. Deploy. When it is live, open `https://<name>.onrender.com/health` → should show `{"ok": true}`.

## 3. Address app.offertemotor.com
1. Render → the service → Settings → Custom Domains → add `app.offertemotor.com`.
2. Combell → DNS → CNAME: host `app`, value: the `….onrender.com` address Render shows.
3. Wait until Render shows the certificate as issued.

## 4. Your own profile
1. Open `https://app.offertemotor.com/admin` (username anything, password = ADMIN_PASSWORD).
2. Clients → Add client → "Or paste a ready-made profile" → paste the contents of
   `examples/offertemotor.json` → Import profile. Check the texts, especially the price.
3. On the client page, open "Netlify form / form tools" → copy the full link.

## 5. Connect the website form
1. Netlify → Manage → Forms → Notifications → add **Outgoing webhook** → event "New form submission",
   form `demo` → URL: the link from step 4.
2. Keep the email notification too: you still get every request in your mailbox.

## 6. Test
Fill in the form on offertemotor.com with your own second email address. Within a minute:
- that address gets a reply from "OfferteMotor <assistent@offertemotor.com>"
- your Hotmail gets the alert (and the Netlify email)
- the conversation shows up in the dashboard.
If a contractor replies to that email, the reply arrives in your own inbox (no automatic replies to
replies yet; that needs the Cloudflare email routing in docs/SETUP.md step 4).
