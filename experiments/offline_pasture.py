"""Can the same standing order run day by day or after a long absence?"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    storage: int = 12
    daily_feed: int = 2
    trip_feed: int = 4
    protected_feed: int = 4


@dataclass(frozen=True)
class Pasture:
    day: int = 0
    hay: int = 12
    loads_waiting: int = 5
    loads_delivered: int = 0
    harvested: int = 0
    eaten: int = 0
    unmet: int = 0


def advance_day(s: Pasture, order: Order, harvest_limit: int, road_open: bool) -> tuple[Pasture, str]:
    # Harvest and consumption can overlap. Only the closing stock needs storage.
    available = s.hay + harvest_limit
    full_cost = order.daily_feed + order.trip_feed
    trips = 0
    if not s.loads_waiting:
        action = "订单已完"
    elif not road_open:
        action = "道路中断"
    elif available < full_cost + order.protected_feed:
        action = "保留口粮"
    else:
        trips = 1
        action = "运送一车"
    demand = order.daily_feed + trips * order.trip_feed
    harvested = min(harvest_limit, max(0, order.storage + demand - s.hay))
    eaten = min(s.hay + harvested, demand)
    after = Pasture(
        day=s.day + 1, hay=s.hay + harvested - eaten,
        loads_waiting=s.loads_waiting - trips,
        loads_delivered=s.loads_delivered + trips,
        harvested=s.harvested + harvested, eaten=s.eaten + eaten,
        unmet=s.unmet + demand - eaten,
    )
    assert 0 <= after.hay <= order.storage
    assert not trips or after.hay >= order.protected_feed
    assert after.loads_waiting + after.loads_delivered == s.loads_waiting + s.loads_delivered
    if eaten < demand:
        action = "口粮不足"
    return after, action


def settle(s: Pasture, order: Order, calendar: list[tuple[int, bool]], through: int):
    """Apply each world day once, using its actual harvest limit and road state."""
    if through < 0 or through > len(calendar):
        raise ValueError("Missing world events")
    if min(vars(order).values()) < 0 or min(vars(s).values()) < 0 or s.hay > order.storage:
        raise ValueError("Invalid order or stock")
    log = []
    for day in range(s.day, through):
        if calendar[day][0] < 0:
            raise ValueError("Negative harvest limit")
        s, action = advance_day(s, order, *calendar[day])
        log.append((s, action))
    return s, log


if __name__ == "__main__":
    # Test fixtures, not a second harvest from the valley_cycle simulation.
    calendar = [(0 if 4 <= day <= 6 else 6, True) for day in range(1, 13)]
    start, order = Pasture(), Order()
    end, records = settle(start, order, calendar, len(calendar))
    print("天  采草  喂草  余粮  送达总车数  状态")
    last = start
    for now, reason in records:
        print(now.day, now.harvested - last.harvested, now.eaten - last.eaten,
              now.hay, now.loads_delivered, reason, sep="    ")
        assert start.hay + now.harvested == now.eaten + now.hay
        last = now

    # Replaying a day, reconnecting and processing in chunks give the same ledger.
    for cut in range(len(calendar) + 1):
        partial, left = settle(start, order, calendar, cut)
        assert settle(partial, order, calendar, cut) == (partial, [])
        resumed, right = settle(partial, order, calendar, len(calendar))
        assert (resumed, left + right) == (end, records)
    assert end.unmet == 0 and end.loads_delivered == 5
    assert records[6][0].hay == 6 and records[6][0].loads_delivered == 4
    assert records[7][0].loads_delivered == 5
    unprotected, _ = settle(start, Order(protected_feed=0), calendar, 7)
    assert unprotected.unmet == 2
    blocked, _ = settle(start, order, [(6, False)] * 12, 12)
    assert blocked.loads_delivered == 0 and blocked.harvested == 24
