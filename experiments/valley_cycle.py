"""A bounded-pasture design experiment. All quantities are fictional game units."""

from dataclasses import dataclass


@dataclass
class Valley:
    soil: int = 24
    manure: int = 0
    pond: int = 18
    cloud: int = 0
    vessel: int = 10
    escaped: int = 0


@dataclass(frozen=True)
class Policy:
    compost: bool = True
    leak: bool = True
    recover: bool = True
    rain_interval: int = 3
    daily_power: int = 8
    daily_demand: int = 6


@dataclass(frozen=True)
class Day:
    feed: int
    maintenance: int
    unused_power: int
    shortage: str


def advance(v: Valley, policy: Policy, day: int) -> Day:
    """Advance one day. Plant growth and digestion are pooled across the herd."""
    if day > 1 and (day - 1) % policy.rain_interval == 0:
        v.pond += v.cloud
        v.cloud = 0

    # A separate solar drive can restart the system even with an empty vessel.
    power = policy.daily_power
    if policy.compost and v.manure and power:
        batch = min(6, v.manure)
        v.soil += batch
        v.manure -= batch
        power -= 1
    if policy.recover and v.escaped and power:
        v.vessel += 1
        v.escaped -= 1
        power -= 1
    maintenance = policy.daily_power - power

    # One charge and discharge per unit of bound medium per day.
    limits = {"土壤养分": v.soil, "池水": v.pond, "槽内灵质": v.vessel, "供能": power}
    feed = min(policy.daily_demand, *limits.values())
    shortage = ""
    if feed < policy.daily_demand:
        shortage = "、".join(key for key, value in limits.items() if value == feed)

    power -= feed
    v.pond -= feed
    v.cloud += feed
    v.soil -= feed
    v.manure += feed
    if policy.leak and v.vessel:
        v.vessel -= 1
        v.escaped += 1

    assert min(vars(v).values()) >= 0
    assert v.soil + v.manure == 24
    assert v.pond + v.cloud == 18
    assert v.vessel + v.escaped == 10
    assert power >= 0 and maintenance + feed + power == policy.daily_power
    return Day(feed, maintenance, power, shortage)


def simulate(policy: Policy, days: int = 30) -> list[Day]:
    if policy.rain_interval < 1 or min(policy.daily_power, policy.daily_demand, days) < 0:
        raise ValueError("Invalid rain interval, power, demand or duration")
    v = Valley()
    return [advance(v, policy, day) for day in range(1, days + 1)]


if __name__ == "__main__":
    cases = {
        "还田、回收、正常降雨": Policy(),
        "粪肥留在棚内": Policy(compost=False),
        "裂口逸散，停用回收": Policy(recover=False),
        "降雨间隔延长到六天": Policy(rain_interval=6),
        "每天只有五份动力": Policy(daily_power=5),
        "修好裂口，停止回收": Policy(leak=False, recover=False),
    }
    for name, policy in cases.items():
        days = simulate(policy)
        first = next((f"第{i}天，缺{d.shortage}" for i, d in enumerate(days, 1)
                      if d.shortage), "无短缺")
        print(name, "草料", sum(d.feed for d in days),
              "维护耗能", sum(d.maintenance for d in days), first)
