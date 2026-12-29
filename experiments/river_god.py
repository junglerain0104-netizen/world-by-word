"""Offline choice among known flood responses. No model, network or player input."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    name: str
    facility: str
    cost: int
    west_at_risk: int
    east_at_risk: int
    damage: int = 0


@dataclass(frozen=True)
class Situation:
    energy: int
    facilities: frozenset[str]
    duty_to_east: int = 1


# The impact estimates here are fictional test inputs, not a flood simulator.
WAIT = Plan("等待", "", 0, 12, 0)
BELL = Plan("敲钟撤人", "警钟", 1, 7, 0)
DIVERT = Plan("向东分洪", "东渠", 3, 0, 5)
GATE = Plan("开旧闸泄洪", "旧闸", 8, 0, 0)
FIELD = Plan("用庙田蓄洪", "庙田", 4, 0, 0, 2)
KNOWN = (BELL, DIVERT, GATE)
SITE = frozenset({"警钟", "东渠", "旧闸", "庙田"})


def choose(situation: Situation, known: tuple[Plan, ...]) -> Plan:
    def rank(plan: Plan):
        loss = (plan.west_at_risk + situation.duty_to_east * plan.east_at_risk
                + plan.damage)
        return loss, plan.cost, plan.name

    options = [WAIT]
    for plan in known:
        if plan.cost <= situation.energy and plan.facility in situation.facilities:
            options.append(plan)
    return min(options, key=rank)


if __name__ == "__main__":
    cases = [
        ("旧闸可用，能量充足", Situation(8, SITE), KNOWN, GATE),
        ("能量不足，尚无额外承诺", Situation(4, SITE), KNOWN, DIVERT),
        ("同一场洪水，曾承诺保护东村", Situation(4, SITE, 2), KNOWN, BELL),
        ("已学会并验证新办法", Situation(4, SITE, 2), KNOWN + (FIELD,), FIELD),
        ("庙田已不在控制范围", Situation(4, SITE - {"庙田"}, 2), KNOWN + (FIELD,), BELL),
        ("能量耗尽", Situation(0, SITE, 2), KNOWN + (FIELD,), WAIT),
    ]
    for label, situation, known, expected in cases:
        plan = choose(situation, known)
        assert plan == expected and plan.cost <= situation.energy
        assert plan == choose(situation, tuple(reversed(known)))
        print(label, "→", plan.name, "所需灵能", plan.cost)
