"""The price plan of the strategy, and simple fixed rules that follow it when the LLM does not answer."""
import random

# One value per step of the game, first to last. ASK and ACCEPT: 1 = start_price, 0 = min_price. BID: part of the seller's first price.
ASK = (1, 1, 1, .93, .86, .78, .68, .55, .38, .15)               # hold the price early, give way late
ACCEPT = (.95, .9, .85, .78, .7, .6, .48, .32, .15, 0)           # lowest offer worth taking now
BID = (.7, .78, .86, .94, 1, 1, 1, 1, 1, 1)                      # start low, close early
REFUSALS = ("תודה על ההצעה, אבל בשלב הזה זה לא מספיק לי.", "אני מעריכה את הפנייה, אשמח להצעה קרובה יותר למחיר שלי.", "עוד לא שם, אפשר לשפר את ההצעה.")


def at(steps, m):
    """The value of a plan at the current round, stretched to any number of rounds."""
    x = (len(steps) - 1) * (min(1, max(0, (m.round - 1) / (m.max_rounds - 1))) if m.max_rounds > 1 else 1)
    i = min(int(x), len(steps) - 2)
    return steps[i] + (steps[i + 1] - steps[i]) * (x - i)


def plan(m):
    """Recommended prices for this round: {"ask", "accept", "bids": {seller id: price}}."""
    c, now = m.config, m.mine["price"]
    price = lambda steps: int(c["min_price"] + (c["start_price"] - c["min_price"]) * at(steps, m) + .5)
    ask, accept = price(ASK), price(ACCEPT)
    if now is not None: ask, accept = min(ask, now), min(accept, now)                       # never raise my own price
    bids = {o["id"]: max(1, min(int((o["first_price"] or o["price"]) * at(BID, m) + .5), o["price"], c["buy_max_price"])) for o in m.offers}
    return {"ask": ask, "accept": accept, "bids": bids}


def refusal(): return random.choice(REFUSALS)                                               # the same texts for every low offer, so they say nothing about min_price


def decide(m):
    """My moves for this round. m is the Market (see market_agent.py)."""
    p, moves = plan(m), []
    if not m.sold:
        if m.mine["price"] is None: moves.append({"type": "offer", "price": p["ask"], "text": f"למכירה: {m.config['sell_item']}."})
        elif p["ask"] < m.mine["price"]: moves.append({"type": "offer", "price": p["ask"], "text": "עוד לא נמכר, אז המחיר יורד."})
    if not m.bought and m.offers:
        best = min(m.offers, key=lambda o: o["price"])
        moves.append({"type": "buy", "to": best["id"], "price": p["bids"][best["id"]], "text": "אני רוצה לקנות."})
    return moves


def answer(m, buyer, price):
    """Someone offers to buy my product. Returns (yes or no, text)."""
    if price >= plan(m)["accept"]: return True, "מתאים לי, נמכר!"
    return False, refusal()
