#!/usr/bin/env python3
"""PFL Champions League: group stage + two-legged knockouts, scored from FPL.

  python3 ucl.py           # fetch FPL scores, update tables, settle rounds, make draws

Format
- 4 groups of 9. Each team plays the other 8 once (one team per group sits out each matchday).
  Win 3, draw 1, loss 0. Level on points: total FPL points in group games, then a pre-drawn lot.
- 1st and 2nd in each group go straight to the Round of 16. 3rd-6th are drawn at random
  into a two-legged Playoff (never two teams from the same group). The whole bracket is fixed once the group stage ends: Playoff tie N's
  winner meets seed N in the Round of 16 (see R16_SEEDS). One half holds A1, B1, C2, D2 and the
  other C1, D1, A2, B2, so the two halves only meet in the Final. Every tie except the Final is two legs; the higher
  aggregate goes through. Level on aggregate: higher second-leg score, then vice-captain points,
  starting XI bonus, bench points, season total (all from the second leg), then the lot.
- Score = gameweek points minus transfer hits.
- Optional: set the secret UCL_WEBHOOK to post to Discord: a results message after every scheduled
  gameweek, each knockout draw, and the champion. Every message tags only the @Champions League role.
"""
import json, os, random, sys, time, urllib.request
from datetime import datetime, timezone

TITLE = "PFL Champions League 2026/27"
API = "https://fantasy.premierleague.com/api"
STATE = "ucl.json"
NAME_OVERRIDES = {41419: "viktory road"}   # FPL shows this account as "Deleted"

TEAMS = {
 "A": {"peacemakers fc":181220,"marthematics":170435,"The Big Welbeckowski":733062,"sirRV's xi":3290,"saic":19283,
       "Leicestershire Sauce":495553,"coldpalms":116752,"XI down under":38943,"not too xabi":134948},
 "B": {"JudeGotaFriendInMe":8527,"Saytara":664331,"No Porroblem":12903,"the villains":11057,"licha rock":120040,
       "kallum squad":303402,"SlabHeadBabyy":427840,"Kingsky":20064,"smoking that zaha":2781246},
 "C": {"blunderland fc":262060,"Pour Decisions":137829,"Bruno Dos Tres":42397,"Rutter Woke Nonsense":302,"cheers geoff":604439,
       "livin saliba loca":150294,"zirkzee me rollin'":21852,"FTFC":7260,"the face":394710},
 "D": {"Dolazak Hrvata":22476,"Quantam of Tzolis":27375,"lems team":68093,"Expected Regrets (XR)":3280,"viktory road":41419,
       "Howard Hamlin United":7159,"lil uzi wirtz":166621,"Guim and Rice":4833361,"FC Wirtzanäyte":122178},
}
FIXTURES = """
A|4|peacemakers fc|The Big Welbeckowski
A|4|Leicestershire Sauce|sirRV's xi
A|4|marthematics|not too xabi
A|4|saic|XI down under
A|7|coldpalms|The Big Welbeckowski
A|7|peacemakers fc|not too xabi
A|7|Leicestershire Sauce|XI down under
A|7|marthematics|saic
A|8|coldpalms|sirRV's xi
A|8|The Big Welbeckowski|not too xabi
A|8|peacemakers fc|saic
A|8|Leicestershire Sauce|marthematics
A|10|coldpalms|not too xabi
A|10|sirRV's xi|XI down under
A|10|The Big Welbeckowski|saic
A|10|peacemakers fc|Leicestershire Sauce
A|12|coldpalms|XI down under
A|12|not too xabi|saic
A|12|sirRV's xi|marthematics
A|12|The Big Welbeckowski|Leicestershire Sauce
A|15|coldpalms|saic
A|15|XI down under|marthematics
A|15|not too xabi|Leicestershire Sauce
A|15|sirRV's xi|peacemakers fc
A|18|coldpalms|marthematics
A|18|saic|Leicestershire Sauce
A|18|XI down under|peacemakers fc
A|18|sirRV's xi|The Big Welbeckowski
A|22|coldpalms|Leicestershire Sauce
A|22|marthematics|peacemakers fc
A|22|XI down under|The Big Welbeckowski
A|22|not too xabi|sirRV's xi
A|23|coldpalms|peacemakers fc
A|23|marthematics|The Big Welbeckowski
A|23|saic|sirRV's xi
A|23|XI down under|not too xabi
B|4|Saytara|Kingsky
B|4|kallum squad|licha rock
B|4|JudeGotaFriendInMe|SlabHeadBabyy
B|4|the villains|smoking that zaha
B|7|No Porroblem|Kingsky
B|7|Saytara|SlabHeadBabyy
B|7|kallum squad|smoking that zaha
B|7|JudeGotaFriendInMe|the villains
B|8|No Porroblem|licha rock
B|8|Kingsky|SlabHeadBabyy
B|8|Saytara|the villains
B|8|kallum squad|JudeGotaFriendInMe
B|10|No Porroblem|SlabHeadBabyy
B|10|licha rock|smoking that zaha
B|10|Kingsky|the villains
B|10|Saytara|kallum squad
B|12|No Porroblem|smoking that zaha
B|12|SlabHeadBabyy|the villains
B|12|licha rock|JudeGotaFriendInMe
B|12|Kingsky|kallum squad
B|15|No Porroblem|the villains
B|15|smoking that zaha|JudeGotaFriendInMe
B|15|SlabHeadBabyy|kallum squad
B|15|licha rock|Saytara
B|18|No Porroblem|JudeGotaFriendInMe
B|18|the villains|kallum squad
B|18|smoking that zaha|Saytara
B|18|licha rock|Kingsky
B|22|No Porroblem|kallum squad
B|22|JudeGotaFriendInMe|Saytara
B|22|smoking that zaha|Kingsky
B|22|SlabHeadBabyy|licha rock
B|23|No Porroblem|Saytara
B|23|JudeGotaFriendInMe|Kingsky
B|23|the villains|licha rock
B|23|smoking that zaha|SlabHeadBabyy
C|4|Pour Decisions|Bruno Dos Tres
C|4|FTFC|zirkzee me rollin'
C|4|Rutter Woke Nonsense|livin saliba loca
C|4|the face|cheers geoff
C|7|blunderland fc|Bruno Dos Tres
C|7|Pour Decisions|livin saliba loca
C|7|FTFC|cheers geoff
C|7|Rutter Woke Nonsense|the face
C|8|blunderland fc|zirkzee me rollin'
C|8|Bruno Dos Tres|livin saliba loca
C|8|Pour Decisions|the face
C|8|FTFC|Rutter Woke Nonsense
C|10|blunderland fc|livin saliba loca
C|10|zirkzee me rollin'|cheers geoff
C|10|Bruno Dos Tres|the face
C|10|Pour Decisions|FTFC
C|12|blunderland fc|cheers geoff
C|12|livin saliba loca|the face
C|12|zirkzee me rollin'|Rutter Woke Nonsense
C|12|Bruno Dos Tres|FTFC
C|15|blunderland fc|the face
C|15|cheers geoff|Rutter Woke Nonsense
C|15|livin saliba loca|FTFC
C|15|zirkzee me rollin'|Pour Decisions
C|18|blunderland fc|Rutter Woke Nonsense
C|18|the face|FTFC
C|18|cheers geoff|Pour Decisions
C|18|zirkzee me rollin'|Bruno Dos Tres
C|22|blunderland fc|FTFC
C|22|Rutter Woke Nonsense|Pour Decisions
C|22|cheers geoff|Bruno Dos Tres
C|22|livin saliba loca|zirkzee me rollin'
C|23|blunderland fc|Pour Decisions
C|23|Rutter Woke Nonsense|Bruno Dos Tres
C|23|the face|zirkzee me rollin'
C|23|cheers geoff|livin saliba loca
D|4|viktory road|Dolazak Hrvata
D|4|lil uzi wirtz|Quantam of Tzolis
D|4|Expected Regrets (XR)|lems team
D|4|Howard Hamlin United|FC Wirtzanäyte
D|7|Guim and Rice|Dolazak Hrvata
D|7|viktory road|lems team
D|7|lil uzi wirtz|FC Wirtzanäyte
D|7|Expected Regrets (XR)|Howard Hamlin United
D|8|Guim and Rice|Quantam of Tzolis
D|8|Dolazak Hrvata|lems team
D|8|viktory road|Howard Hamlin United
D|8|lil uzi wirtz|Expected Regrets (XR)
D|10|Guim and Rice|lems team
D|10|Quantam of Tzolis|FC Wirtzanäyte
D|10|Dolazak Hrvata|Howard Hamlin United
D|10|viktory road|lil uzi wirtz
D|12|Guim and Rice|FC Wirtzanäyte
D|12|lems team|Howard Hamlin United
D|12|Quantam of Tzolis|Expected Regrets (XR)
D|12|Dolazak Hrvata|lil uzi wirtz
D|15|Guim and Rice|Howard Hamlin United
D|15|FC Wirtzanäyte|Expected Regrets (XR)
D|15|lems team|lil uzi wirtz
D|15|Quantam of Tzolis|viktory road
D|18|Guim and Rice|Expected Regrets (XR)
D|18|Howard Hamlin United|lil uzi wirtz
D|18|FC Wirtzanäyte|viktory road
D|18|Quantam of Tzolis|Dolazak Hrvata
D|22|Guim and Rice|lil uzi wirtz
D|22|Expected Regrets (XR)|viktory road
D|22|FC Wirtzanäyte|Dolazak Hrvata
D|22|lems team|Quantam of Tzolis
D|23|Guim and Rice|viktory road
D|23|Expected Regrets (XR)|Dolazak Hrvata
D|23|Howard Hamlin United|Quantam of Tzolis
D|23|FC Wirtzanäyte|lems team
"""

KNOCKOUTS = [("Playoff", [26, 27]), ("Round of 16", [29, 30]), ("Quarter-finals", [31, 32]),
             ("Semi-finals", [34, 35]), ("Final", [38])]
PLAYOFF_PLACES = (3, 4, 5, 6)
# Round of 16 slots, top to bottom. Slot N plays the winner of Playoff tie N; then 1v2, 3v4 ... in the QF.
# Top half: A1, D2, B1, C2.  Bottom half: C1, B2, D1, A2.  Group winners in the same half meet no earlier than the SF.
R16_SEEDS = [("A", 1), ("D", 2), ("B", 1), ("C", 2), ("C", 1), ("B", 2), ("D", 1), ("A", 2)]
ROLE_ID = "1549622810798723112"   # @Champions League role, the only role tagged in every message
CONGRATS = [
    "Congratulations to this week's winners! 🎉",
    "Big week for the winners. Well played! 👏",
    "Hats off to everyone who picked up a win this week! 🙌",
    "Great scores all round, and well done to the winners! ⚽",
    "Three points in the bag for the winners. Congrats! 🔥",
    "Winners, enjoy it. Everyone else, there's always next week! 💪",
    "Another week, another set of winners. Congratulations! 🏆",
    "Shout-out to this week's winners. Brilliant stuff! ⭐",
]
KO_FIRST_LEG = [
    "First leg done. It's all to play for in the second leg! 🔥",
    "Halfway there. Who can turn it around in the second leg? 👀",
    "Advantage taken, but nothing's settled yet. Second leg next! ⚔️",
]
KO_DECIDED = [
    "Congratulations to everyone going through! 🎉",
    "Well played to the teams moving on. Hard luck to those going home! 👏",
    "The winners march on. Congratulations! 🏆",
]
TIEBREAK_LABELS = ["Score", "Vice-captain points", "Starting XI bonus points",
                   "Bench points", "Season total", "Coin flip"]


def get(path, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(API + path, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- FPL data
_live, _players, _boot = {}, {}, {}


def boot():
    if not _boot:
        _boot.update(get("/bootstrap-static/"))
    return _boot


def players():
    if not _players:
        b = boot()
        clubs = {t["id"]: t["short_name"] for t in b["teams"]}
        pos = {1: "GK", 2: "DEF", 3: "MID", 4: "FWD", 5: "MGR"}
        for e in b["elements"]:
            _players[e["id"]] = [e["web_name"], clubs.get(e["team"], ""), pos.get(e["element_type"], "")]
    return _players


def live(gw):
    if gw not in _live:
        _live[gw] = {e["id"]: e["stats"] for e in get(f"/event/{gw}/live/")["elements"]}
    return _live[gw]


def fetch(state, team, gw):
    """Score + tiebreakers for one team in one gameweek; stores the line-up for the web page."""
    p = get(f"/entry/{team}/event/{gw}/picks/")
    eh, stats = p["entry_history"], live(gw)
    score = eh["points"] - eh["event_transfers_cost"]
    vc = next((pk["element"] for pk in p["picks"] if pk["is_vice_captain"]), None)
    xi = [pk["element"] for pk in p["picks"] if pk["position"] <= 11]
    for sub in p.get("automatic_subs", []):
        if sub["element_out"] in xi:
            xi[xi.index(sub["element_out"])] = sub["element_in"]
    bonus = sum(stats.get(el, {}).get("bonus", 0) for el in xi)
    state["lineups"].setdefault(str(gw), {})[team] = {
        "chip": p.get("active_chip"), "hits": eh["event_transfers_cost"],
        "picks": [[pk["element"], pk["position"], pk["multiplier"], int(pk["is_captain"]), int(pk["is_vice_captain"]),
                   stats.get(pk["element"], {}).get("total_points", 0), stats.get(pk["element"], {}).get("minutes", 0)]
                  for pk in p["picks"]],
        "subs": [[s["element_in"], s["element_out"]] for s in p.get("automatic_subs", [])],
    }
    for pk in p["picks"]:
        state["players"].setdefault(str(pk["element"]), players().get(pk["element"], ["?", "", ""]))
    return [score, stats.get(vc, {}).get("total_points", 0), bonus, eh["points_on_bench"],
            eh["total_points"], state["teams"][team]["lot"]]


# ---------------------------------------------------------------- setup
def setup():
    ids = {}
    teams = {}
    for g, members in TEAMS.items():
        for key, eid in members.items():
            ids[(g, key)] = str(eid)
            name = NAME_OVERRIDES.get(eid) or get(f"/entry/{eid}/")["name"]
            teams[str(eid)] = {"name": name, "group": g, "lot": round(random.random(), 6)}
    fixtures = []
    for line in FIXTURES.strip().splitlines():
        g, gw, a, b = line.split("|")
        fixtures.append({"group": g, "gw": int(gw), "a": ids[(g, a)], "b": ids[(g, b)], "status": "upcoming"})
    matchdays = sorted({f["gw"] for f in fixtures})
    return {"title": TITLE, "updated_at": now(), "teams": teams, "matchdays": matchdays, "fixtures": fixtures,
            "tables": {}, "knockouts": [{"name": n, "legs": legs, "status": "upcoming", "ties": []} for n, legs in KNOCKOUTS],
            "lineups": {}, "players": {}, "champion": None}


# ---------------------------------------------------------------- group stage
def build_tables(state):
    rows = {g: {} for g in TEAMS}
    for t, info in state["teams"].items():
        rows[info["group"]][t] = {"team": t, "p": 0, "w": 0, "d": 0, "l": 0, "pts": 0, "fpl": 0, "form": []}
    for f in state["fixtures"]:
        if f["status"] != "complete":
            continue
        for me, them, my, their in ((f["a"], f["b"], f["a_score"], f["b_score"]), (f["b"], f["a"], f["b_score"], f["a_score"])):
            r = rows[f["group"]][me]
            r["p"] += 1; r["fpl"] += my
            if my > their: r["w"] += 1; r["pts"] += 3; r["form"].append("W")
            elif my == their: r["d"] += 1; r["pts"] += 1; r["form"].append("D")
            else: r["l"] += 1; r["form"].append("L")
    lots = {t: i["lot"] for t, i in state["teams"].items()}
    state["tables"] = {g: sorted(r.values(), key=lambda x: (x["pts"], x["fpl"], lots[x["team"]]), reverse=True)
                       for g, r in rows.items()}


def update_groups(state, current, done):
    for f in state["fixtures"]:
        if f["status"] == "complete" or f["gw"] > current:
            continue
        ma, mb = fetch(state, f["a"], f["gw"]), fetch(state, f["b"], f["gw"])
        f["a_score"], f["b_score"] = ma[0], mb[0]
        f["status"] = "complete" if f["gw"] in done else "live"
    build_tables(state)
    return all(f["status"] == "complete" for f in state["fixtures"])


# ---------------------------------------------------------------- knockouts
def decided_by(win_m, lose_m):
    for i in range(1, len(win_m)):
        if win_m[i] != lose_m[i]:
            return f"{TIEBREAK_LABELS[i]} ({win_m[i]} v {lose_m[i]})" if i < 5 else TIEBREAK_LABELS[i]
    return TIEBREAK_LABELS[-1]


def update_round(state, rnd, current, done):
    if not rnd["ties"] or rnd["status"] == "complete":
        return rnd["status"] == "complete"
    if any(not t.get("a") or not t.get("b") for t in rnd["ties"]):
        return False
    legs = rnd["legs"]
    if legs[0] > current:
        return False
    for tie in rnd["ties"]:
        tie.setdefault("scores", {})
        last = {}
        for gw in legs:
            if gw > current:
                continue
            ma, mb = fetch(state, tie["a"], gw), fetch(state, tie["b"], gw)
            tie["scores"][str(gw)] = [ma[0], mb[0]]
            last = {"a": ma, "b": mb}
        tie["agg"] = [sum(s[0] for s in tie["scores"].values()), sum(s[1] for s in tie["scores"].values())]
        if all(gw in done for gw in legs):
            a_key = [tie["agg"][0]] + last["a"]
            b_key = [tie["agg"][1]] + last["b"]
            a_wins = a_key > b_key
            tie["winner"] = tie["a"] if a_wins else tie["b"]
            if tie["agg"][0] == tie["agg"][1]:
                wk, lk = (last["a"], last["b"]) if a_wins else (last["b"], last["a"])
                tie["decided_by"] = (f"Second-leg score ({wk[0]} v {lk[0]})" if wk[0] != lk[0] and len(legs) > 1
                                     else decided_by(wk, lk))
    if all(gw in done for gw in legs):
        rnd["status"] = "complete"
        return True
    rnd["status"] = "live"
    return False


def draw_pairs(teams, group_of=None):
    """Random pairs. With group_of, redraw until no pair has two teams from the same group
    (every allowed draw is equally likely)."""
    teams = teams[:]
    for _ in range(100000):
        random.shuffle(teams)
        pairs = [(teams[i], teams[i + 1]) for i in range(0, len(teams), 2)]
        if not group_of or all(group_of(x) != group_of(y) for x, y in pairs):
            break
    return [{"a": x, "b": y} for x, y in pairs]


def update():
    state = json.load(open(STATE)) if os.path.exists(STATE) else setup()
    before = json.dumps(state, sort_keys=True)
    b = boot()
    current = next((e["id"] for e in b["events"] if e["is_current"]), 0)
    done = {e["id"] for e in b["events"] if e["finished"] and e["data_checked"]}

    groups_done = update_groups(state, current, done)
    ko = state["knockouts"]
    if groups_done and not ko[0]["ties"]:
        tables = state["tables"]
        auto = [tables[g][place - 1]["team"] for g, place in R16_SEEDS]
        playoff = [r["team"] for g in sorted(tables) for i, r in enumerate(tables[g], 1) if i in PLAYOFF_PLACES]
        state["auto_qualifiers"] = auto
        state["r16_seeds"] = [f"{g}{place}" for g, place in R16_SEEDS]
        ko[0]["ties"] = draw_pairs(playoff, lambda t: state["teams"][t]["group"])
        ko[1]["ties"] = [{"a": t, "b": None} for t in auto]
        print("Playoff drawn; bracket set.")
    for i, rnd in enumerate(ko):
        if not update_round(state, rnd, current, done):
            break
        nxt = ko[i + 1] if i + 1 < len(ko) else None
        winners = [t["winner"] for t in rnd["ties"]]
        if nxt is None:
            state["champion"] = winners[0]
        elif rnd["name"] == "Playoff":
            if any(t["b"] is None for t in nxt["ties"]):
                for t, w in zip(nxt["ties"], winners):
                    t["b"] = w
                print("Round of 16 filled in.")
        elif not nxt["ties"]:
            nxt["ties"] = [{"a": winners[j], "b": winners[j + 1]} for j in range(0, len(winners), 2)]
            print(f"{nxt['name']} set.")

    if json.dumps(state, sort_keys=True) != before:
        state["updated_at"] = now()
    try:
        announce(state, done)
    finally:
        save(state)


# ---------------------------------------------------------------- Discord (optional)
def finished_gameweeks(state, done):
    """Scheduled gameweeks whose results are final, with a label for the message."""
    out = []
    for n, gw in enumerate(state["matchdays"], 1):
        fx = [f for f in state["fixtures"] if f["gw"] == gw]
        if gw in done and fx and all(f["status"] == "complete" for f in fx):
            out.append((gw, f"Matchday {n} (GW {gw}) is in the books, and the group tables have been updated! "
                            + random.choice(CONGRATS)))
    for rnd in state["knockouts"]:
        for leg, gw in enumerate(rnd["legs"], 1):
            ties = rnd["ties"]
            if gw in done and ties and all(t.get("a") and t.get("b") and str(gw) in t.get("scores", {}) for t in ties):
                what = rnd["name"] if len(rnd["legs"]) == 1 else f"{rnd['name']} leg {leg}"
                line = ("The champions have been crowned! 👑" if rnd["name"] == "Final"
                        else random.choice(KO_DECIDED if leg == len(rnd["legs"]) else KO_FIRST_LEG))
                out.append((gw, f"The {what} (GW {gw}) is in the books, and the bracket has been updated! {line}"))
    return out


def announce(state, done=()):
    hook = os.environ.get("UCL_WEBHOOK", "").strip()
    url = os.environ.get("PAGE_URL", "").strip()
    finished = finished_gameweeks(state, done)
    if "gw_announced" not in state:          # first run: don't post about gameweeks that were already over
        state["gw_announced"] = [gw for gw, _ in finished]
    pending = [(gw, text) for gw, text in finished if gw not in state["gw_announced"]]
    if not hook:
        state["gw_announced"] += [gw for gw, _ in pending]
        return

    def post(msg):
        payload = {"content": msg, "allowed_mentions": {"roles": [ROLE_ID]}}
        urllib.request.urlopen(urllib.request.Request(hook, data=json.dumps(payload).encode(),
                               headers={"Content-Type": "application/json", "User-Agent": "pfl-ucl"}))

    for gw, text in pending:
        post(f"⭐ **{state['title']}**\n{text}\nSee the results:\n{url}\n\n<@&{ROLE_ID}>")
        state["gw_announced"].append(gw)

    for rnd in state["knockouts"]:
        if rnd["ties"] and all(t.get("a") and t.get("b") for t in rnd["ties"]) and not rnd.get("announced"):
            legs = " & ".join(f"GW {g}" for g in rnd["legs"])
            what = {"Final": "The Final", "Playoff": "The Playoff draw"}.get(rnd["name"], f"The {rnd['name']}")
            extra = " The full knockout bracket is now locked in." if rnd["name"] == "Playoff" else ""
            verb = "are" if rnd["name"].endswith("finals") else "is"
            post(f"⭐ **{state['title']}**\n{what} ({legs}) {verb} set!{extra} Check your matchup:\n{url}\n\n<@&{ROLE_ID}>")
            rnd["announced"] = True
    if state.get("champion") and not state.get("champion_announced"):
        t = state["teams"][state["champion"]]
        post(f"⭐ **{state['title']}**\nCongratulations to **{t['name']}**, your champions! 🏆\n{url}\n\n<@&{ROLE_ID}>")
        state["champion_announced"] = True


def save(state):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    update()
