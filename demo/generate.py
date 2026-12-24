"""Made-up B2B SaaS company "Lumora": billing + CRM exports (CSV) and an app database (SQL).

usage: generate.py <out dir> <truth.json>
The truth is computed from the real companies, not from the messy exports, so it
can check what an agent builds. Deterministic: same seed, same files.
"""
import csv
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

rnd = random.Random(20261130)
out, truth_path = Path(sys.argv[1]), Path(sys.argv[2])
START, END = date(2025, 1, 1), date(2026, 11, 30)
PLANS = {"Starter": 99, "Team": 390, "Business": 1200, "Enterprise": 3000}
A = "Amber Birch Cobalt Drift Ember Fern Granite Harbor Indigo Juniper Kestrel Larch Maple Nimbus Orchid Pebble Quartz Raven Saffron Tundra".split()
B = "field gate loop mark path ridge stone wick yard works".split()
C = ["Logistics", "Foods", "Health", "Labs", "Studio", "Energy", "Retail", "Robotics", "Travel", "Legal"]
names = [f"{a}{b} {C[(i * 7 + j * 3) % 10]}" for i, a in enumerate(A) for j, b in enumerate(B)]
rnd.shuffle(names)

day = lambda lo, hi: lo + timedelta(days=rnd.randrange((hi - lo).days + 1))
bill_customers, subs, crm, cancellations, workspaces, activity = [], [], [], [], [], []
truth_subs = []  # (company, monthly value, started, ended)


def customer(name, email, created):
    cid = f"cus_{rnd.getrandbits(40):010x}"
    bill_customers.append([cid, name, email, created])
    return cid


def subscribe(company, cid, plan, interval, started, ended=None, status=None):
    amount = PLANS[plan] * (12 if interval == "year" else 1)
    subs.append([f"sub_{rnd.getrandbits(40):010x}", cid, plan, interval, amount * 100, "eur",
                 status or ("canceled" if ended else "active"), started, ended or ""])
    if status != "trialing" and company:
        truth_subs.append((company, PLANS[plan], started, ended))


# The November 2026 story: who really left or shrank, and why.
LEAVERS = [("Enterprise", date(2026, 11, 9), "Missing feature", "Needs SAML single sign-on, security team blocked renewal"),
           ("Enterprise", date(2026, 11, 17), "Missing feature", "No single sign-on, moved to a competitor that has it"),
           ("Business", date(2026, 11, 12), "Missing feature", "SSO was a hard requirement after their audit"),
           ("Business", date(2026, 11, 24), "Price", "Budget cut for 2027"),
           ("Team", date(2026, 11, 20), "No longer needed", "Project ended")]

for i, name in enumerate(names):
    domain = name.lower().replace(" ", "") + ".example"
    leaver = LEAVERS[i] if i < len(LEAVERS) else None
    downgrade, moved = 5 <= i < 7, 7 <= i < 13
    old = leaver or downgrade or moved
    created = day(date(2024, 3, 1), date(2025, 10, 1)) if old else day(date(2024, 3, 1), END - timedelta(days=5))
    plan = leaver[0] if leaver else "Enterprise" if downgrade else rnd.choice(["Business", "Team", "Business"]) if moved else rnd.choices(list(PLANS), [45, 33, 17, 5])[0]
    interval = "month" if old or rnd.random() < 0.7 else "year"
    cid = customer(name, f"billing@{domain}", created)

    ended = None
    if leaver:
        ended = leaver[1]
        subscribe(name, cid, plan, interval, created, ended)
    elif downgrade:
        when = date(2026, 11, 5 + i)
        subscribe(name, cid, "Enterprise", interval, created, when)
        subscribe(name, cid, "Business", interval, when)
    elif moved:
        # Same company re-created in billing under a second customer id (new legal entity / card).
        when = date(2026, 11, 3 + i)
        subscribe(name, cid, plan, interval, created, when)
        cid2 = customer(name.upper() if i % 2 else name + " GmbH", f"finance@{domain}", when)
        subscribe(name, cid2, plan, interval, when)
    else:
        if rnd.random() < 0.18 and created < date(2026, 8, 1):   # left before November
            ended = day(created + timedelta(days=60), date(2026, 10, 31))
        elif rnd.random() < 0.15 and plan != "Enterprise" and created < date(2026, 7, 1):
            when = day(created + timedelta(days=45), date(2026, 10, 31))
            subscribe(name, cid, plan, interval, created, when)
            created_sub, plan = when, list(PLANS)[list(PLANS).index(plan) + 1]
            subscribe(name, cid, plan, interval, created_sub)
            created_sub = None
        if not any(s[1] == cid for s in subs):
            subscribe(name, cid, plan, interval, created, ended)

    # CRM: one record per company, plus duplicates typed in by hand.
    company_id = 9000 + i * 3
    segment = {"Starter": "SMB", "Team": "SMB", "Business": "Mid-market", "Enterprise": "Enterprise"}[plan]
    owner = rnd.choice(["Ana", "Marko", "Priya", "Tom"])
    crm.append([company_id, name, domain, segment, owner, created])
    dup = i in (1, 3) or (i > 12 and rnd.random() < 0.07)
    if dup:
        crm.append([company_id + 1, name.split()[0], "www." + domain.upper() if i % 2 else "https://" + domain + "/", segment, owner, created + timedelta(days=30)])
    if ended:
        reason, note = leaver[2:] if leaver else rnd.choice([("Price", "Too expensive"), ("No longer needed", "Project ended"), ("Missing feature", "Reporting gaps"), ("Went out of business", "")])
        cancellations.append([company_id + (1 if dup else 0), ended, reason, note])

    # App database: a workspace and its daily use. Leavers fade out from August.
    ws = i + 1
    workspaces.append([ws, name, f"admin@{domain}", created])
    seats = {"Starter": 6, "Team": 25, "Business": 80, "Enterprise": 210}[plan]
    d = max(START, created)
    while d <= (ended or END):
        fade = max(0.15, 1 - (d - date(2026, 8, 1)).days / 110) if leaver and d >= date(2026, 8, 1) else 1
        weekend = 0.15 if d.weekday() > 4 else 1
        users = int(seats * fade * weekend * rnd.uniform(0.6, 0.85))
        activity.append([ws, d, users, users * rnd.randrange(8, 20)])
        d += timedelta(days=1)

for k in range(3):   # the company's own test accounts, at list price
    cid = customer(f"QA test {k + 1}", f"qa+{k + 1}@lumora.example", date(2025, 2, 1))
    subscribe(None, cid, "Enterprise", "month", date(2025, 2, 1))
for k in range(9):   # open trials
    n = f"Trial{k + 1} {rnd.choice(C)}"
    cid = customer(n, f"billing@{n.lower().replace(' ', '')}.example", date(2026, 11, 20))
    subscribe(None, cid, "Team", "month", date(2026, 11, 20), status="trialing")

rnd.shuffle(bill_customers), rnd.shuffle(subs), rnd.shuffle(crm)
out.mkdir(parents=True, exist_ok=True)


def write(name, header, rows):
    (out / name).parent.mkdir(parents=True, exist_ok=True)
    with open(out / name, "w", newline="") as f:
        csv.writer(f).writerows([header, *rows])


write("billing/customers.csv", ["id", "name", "email", "created"], bill_customers)
write("billing/subscriptions.csv", ["id", "customer", "plan", "interval", "amount_cents", "currency", "status", "started_at", "ended_at"], subs)
write("crm/companies.csv", ["company_id", "name", "domain", "segment", "owner", "created"], crm)
write("crm/cancellations.csv", ["company_id", "cancelled_on", "reason", "note"], cancellations)
# The app tables are loaded into Postgres, so they go next to the truth, not in the agent's folder.
out = truth_path.parent
write("app_workspaces.csv", ["id", "name", "owner_email", "created_at"], workspaces)
write("app_daily_activity.csv", ["workspace_id", "day", "active_users", "api_calls"], activity)


def mrr(on):
    per = {}
    for company, value, s, e in truth_subs:
        if s <= on and (e is None or e > on):
            per[company] = per.get(company, 0) + value
    return per


months = [date(2026, m + 1, 1) - timedelta(days=1) for m in range(1, 12)]
oct_, nov = mrr(date(2026, 10, 31)), mrr(date(2026, 11, 30))
moves = {c: nov.get(c, 0) - oct_.get(c, 0) for c in {*oct_, *nov} if nov.get(c, 0) != oct_.get(c, 0)}
kind = lambda c: "churn" if c not in nov else "new" if c not in oct_ else "contraction" if moves[c] < 0 else "expansion"
truth = {"mrr_by_month": {str(m): sum(mrr(m).values()) for m in months},
         "customers_oct_nov": [len(oct_), len(nov)],
         "november": {k: sum(v for c, v in moves.items() if kind(c) == k) for k in ("new", "expansion", "contraction", "churn")},
         "losses": sorted(([v, c, kind(c)] for c, v in moves.items() if v < 0)),
         "moved_not_churned": names[7:13], "rows": {"customers": len(bill_customers), "subscriptions": len(subs), "companies": len(crm), "activity": len(activity)}}
assert sum(truth["november"].values()) == sum(nov.values()) - sum(oct_.values())
truth_path.write_text(json.dumps(truth, indent=1))
print(json.dumps(truth, indent=1))
