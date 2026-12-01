"""Revenue model behind docs/PLAN.md. Run: python docs/model.py  (edit the inputs and re-run).

Mechanics: a new client gets a free 30-day proof month. From month 2 they pay the
setup fee once plus the monthly fee; after that only the monthly fee. Paying clients churn at CHURN/month.
"""
MONTHS = ["Dec 26", "Jan 27", "Feb 27", "Mar 27", "Apr 27", "May 27", "Jun 27"]
SETUP_FEE = 990
MONTHLY_FEE = 690
TRIAL_TO_PAID = 0.80          # share of proof-month clients that convert to paying
CHURN = 0.04                  # monthly churn of paying clients

SCENARIOS = {
    # new proof-month clients started per month
    "target (plan)": [2, 5, 7, 9, 10, 11, 11],
    "slow sales":    [1, 2, 4, 5, 6, 6, 6],
    "strong sales":  [2, 5, 8, 10, 12, 12, 12],
}


def run(starts):
    paying = 0.0
    rows = []
    for i, month in enumerate(MONTHS):
        converting = starts[i - 1] * TRIAL_TO_PAID if i > 0 else 0.0
        paying = paying * (1 - CHURN) + converting
        revenue = paying * MONTHLY_FEE + converting * SETUP_FEE
        rows.append((month, starts[i], paying, revenue))
    return rows


if __name__ == "__main__":
    for name, starts in SCENARIOS.items():
        print(f"\n{name}  (total proof-month starts: {sum(starts)})")
        print(f"{'month':<8}{'new trials':>11}{'paying':>9}{'revenue EUR':>13}")
        for month, s, paying, rev in run(starts):
            print(f"{month:<8}{s:>11}{paying:>9.1f}{rev:>13,.0f}")
