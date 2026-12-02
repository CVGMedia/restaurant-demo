# OfferteMotor — business plan (Dec 2026 → 30 June 2027)

## Honest framing first

No plan can guarantee €30,000/month in 7 months from €300/month and ~28 hours/week. What follows is
the plan with the best odds I can design under those constraints, with the maths shown
(`python docs/model.py`). **Target scenario: ~€31k revenue in June 2027. Slow-sales scenario: ~€17k.**
The difference is almost entirely *sales volume*, so the plan has hard checkpoints. If you miss one,
you change course right away instead of hoping.

"90% automated" holds for **delivery** (the product runs itself). **Selling** to small business owners
still needs you on calls about 6–8 hours a week. Everything around those calls (finding prospects, writing
emails, speed-testing, onboarding, reporting) is automated.

## The business

**What:** an AI assistant for contractors (heat pumps, solar, roofing, insulation, kitchens,
renovation) that does two things:

1. **Instant lead response.** A website form or ad lead gets a personal, qualifying reply within
   a minute, day or night, and is steered to a booked site visit.
2. **Automatic quote follow-up.** Quotes the contractor sent are followed up on day 2, 5, 9, 16 and 30
   until the customer answers. Acceptances, price questions and complaints go straight to the owner.

**Why this niche:**
- One signed job is worth €5k–30k to them. Recovering *one* extra job a quarter pays for a year
  of the service, so €690/month is an easy yes.
- Most contractors are on site all day. They answer leads late and rarely follow up on quotes, so the
  pain is real and you can measure it (see "speed test" below).
- Only ~35–40 clients are needed for €30k, not hundreds.
- Dutch-language Benelux is underserved by the US tools that do this. Writing natural Flemish and Dutch is
  your edge.

**Offer (sales/OFFER.md):** 30-day proof month for free. If no extra quote is signed, you walk away and owe nothing.
After that: €990 one-off setup + €690/month, cancel monthly.

## The numbers (docs/model.py)

| Month | New proof-month clients | Paying clients | Revenue |
|---|---|---|---|
| Dec 26 | 2 | 0 | €0 |
| Jan 27 | 5 | 1.6 | €2.7k |
| Feb 27 | 7 | 5.5 | €7.8k |
| Mar 27 | 9 | 10.9 | €13.1k |
| Apr 27 | 10 | 17.7 | €19.3k |
| May 27 | 11 | 25.0 | €25.2k |
| **Jun 27** | 11 | **32.8** | **€31.3k** |

Assumptions: 80% of proof-month clients convert, 4% monthly churn. June revenue = ~€22.6k recurring +
~€8.7k setup fees. The recurring part continues in July. Setup fees only continue as long as you keep selling.

**Funnel needed for ~10 new clients/month:**
~3,000 personalised cold emails → ~1.5–2% positive replies (~50) → ~33 demo calls → 30% start a
proof month. Calls also come from the phone day and partners (see Weekly rhythm).

## Budget: €300/month (verify current prices; these are estimates)

| Item | €/month |
|---|---|
| Claude API (prospecting + client conversations; grows with clients and is covered by their fees) | 40–80 |
| VPS for the app (e.g. Hetzner) | 5 |
| Cold-email sending tool (Instantly / Smartlead tier) | ~40 |
| 3 extra sending domains + 5 mailboxes (never send cold email from your main domain) | ~40 |
| Prospect data (Google Maps scraper credits, e.g. Apify) | 30–50 |
| Booking links (Cal.com free), inbound email (Cloudflare Email Routing free) | 0 |
| Buffer: WhatsApp fees until clients pay their own, accounting | ~40 |
| **Total** | **≤ 300** |

From the first paying clients onward, reinvest: a second sending tool seat, a part-time VA for
onboarding, then paid ads to contractors.

## 30-week roadmap with checkpoints

**Weeks 1–2 (Dec 1–14): set up**
- ✅ Domain offertemotor.com bought (Combell); website live via Netlify. Still check the name on boip.int. Register as self-employed / sole-trader side business and for VAT if needed (docs/LEGAL.md).
- Deploy the app (docs/SETUP.md). Run `python -m offertemotor demo` and the tests.
- Buy sending domains, start the 2–3 week mailbox warm-up **now**. This is on the critical path.
- Build the first list: 500 contractors in Antwerp/Limburg plus North Brabant (examples/prospects.csv format).

**Weeks 3–4 (Dec 15–31): two pilot clients, free**
- Pick 2 contractors you can reach personally (network, a neighbour, LinkedIn). Run them for free in
  exchange for a testimonial and real numbers.
- Speed-test 100 prospects (`growth/speedtest.py` logs it and finds the replies in your mailbox): submit a real-looking enquiry on their website form (in your own name, honest
  question) and log the reply time. This number is your best cold-email hook.

**January: launch outreach.** ✅ *Checkpoint 31 Jan: ≥5 proof-month clients started, ≥1 pilot shows a
recovered quote.* If missed: test a different trade first (switch heat pumps → roofing/renovation),
then a different message, before adding volume.
- ✅ Built: **BCC quote logging** (the #1 adoption risk), one-click won/lost links, automatic monthly
  ROI reports, onboarding profile drafter. In January: run all of them live with the 2 pilots and fix whatever breaks.

**February–March: scale sending to ~3,000/month.** ✅ *Checkpoint 31 Mar: ≥10 paying clients, revenue
≥ €10k.* If missed: raise price to €890 for new clients (the ROI supports it) and add a partner channel:
heat-pump wholesalers, installer federations and accountants of contractors, at 20% recurring commission.

**April–June: build the machine.** ✅ *Checkpoint 15 May: ≥20 paying clients.* Hire a freelance VA (paid from
revenue) for onboarding calls. Add the next trade. Turn client reports into case studies for outreach.

## Weekly rhythm (4 evenings × 3h + 2 days × 8h ≈ 28h)

| Slot | What | Automated part |
|---|---|---|
| Day 1 morning | Demo calls (batch them) | Cal.com booking, reminders, Claude-written prep notes |
| Day 1 afternoon | Onboarding new clients (≈1.5h each) | Profile JSON drafted by Claude from their website; you check it |
| Day 2 morning | Phone day: call 30 speed-tested prospects | List and talking points generated |
| Day 2 afternoon | Product improvements / next feature | — |
| Evening 1 | Build next list + run `growth/prospects.py` | Scraping + email writing |
| Evening 2 | Review handoffs, read 20 conversations for quality | App runs itself; you spot-check |
| Evening 3 | Reply to positive replies, book calls | Sending tool + AI reply drafts |
| Evening 4 | Numbers: funnel, client reports, checkpoint check | `report` command per client |

## Top risks and what to do about them

1. **Not enough sales** (most likely cause of failure). Fix: checkpoints above; lead with the speed-test
   number; phone day; partner channel.
2. **Clients don't log quotes.** Fix: BCC logging (built); onboarding includes testing it live with a real quote.
3. **Email deliverability.** Fix: separate domains, warm-up, ≤40 emails/mailbox/day, plain text, no links in mail 1.
4. **An AI message goes wrong in front of a customer.** Fix: strict prompt facts-only, handoff rules,
   refusal → human, weekly conversation review. The tests cover the handoff paths.
5. **Legal (GDPR, cold email, WhatsApp, AI Act).** See docs/LEGAL.md and get it checked once by a
   lawyer or your accountant before scaling. Budget a few hundred euros for that from the first revenue.
