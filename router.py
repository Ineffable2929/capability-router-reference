"""Offline reference router: reject ineligible lanes before ranking evidence."""
from dataclasses import dataclass, asdict
from fractions import Fraction
from typing import Optional


@dataclass(frozen=True)
class Request:
    actor: str
    task: str
    data_class: str
    tools: frozenset[str]
    budget_cents: int
    consent: bool


@dataclass(frozen=True)
class Grant:
    actor: str
    task: str
    data_classes: frozenset[str]
    locations: frozenset[str]
    tools: frozenset[str]
    lane_ids: frozenset[str]
    active: bool


@dataclass(frozen=True)
class Evidence:
    task: str
    passed: int
    trials: int


@dataclass(frozen=True)
class Lane:
    id: str
    inference_location: str
    data_classes: frozenset[str]
    tools: frozenset[str]
    available: bool
    cost_cents: Optional[int]
    evidence: Optional[Evidence]


@dataclass(frozen=True)
class Decision:
    status: str
    selected: Optional[str]
    reason: str
    trace: tuple[dict, ...]


DATA_CLASSES = frozenset({"public", "internal", "restricted"})
LOCATIONS = frozenset({"device", "approved_service"})
MIN_TRIALS = 3


def route(request: Request, grant: Optional[Grant], lanes: tuple[Lane, ...]) -> Decision:
    """Use caller-supplied, trusted snapshots; never invoke a lane or grant access."""
    if (not request.actor or not request.task or request.data_class not in DATA_CLASSES
            or type(request.budget_cents) is not int or request.budget_cents < 0
            or request.consent is not True or grant is None or grant.active is not True
            or grant.actor != request.actor or grant.task != request.task
            or request.data_class not in grant.data_classes
            or not request.tools <= grant.tools):
        return Decision("human_review", None, "request_not_authorized", ())
    if len({lane.id for lane in lanes}) != len(lanes) or any(not lane.id for lane in lanes):
        return Decision("human_review", None, "invalid_lane_catalog", ())

    trace = []
    eligible = []
    for lane in sorted(lanes, key=lambda item: item.id):
        failures = []
        if lane.id not in grant.lane_ids:
            failures.append("lane_not_granted")
        if lane.inference_location not in LOCATIONS or lane.inference_location not in grant.locations:
            failures.append("inference_location")
        if request.data_class not in lane.data_classes:
            failures.append("unsupported_data_class")
        if not request.tools <= lane.tools:
            failures.append("missing_tool")
        if lane.available is not True:
            failures.append("unavailable")
        if type(lane.cost_cents) is not int or not 0 <= lane.cost_cents <= request.budget_cents:
            failures.append("cost_unknown_or_over_budget")

        row = {"lane": lane.id, "eligible": False, "reason_codes": failures}
        if not failures:
            # Performance data is assessed only after all eligibility gates pass.
            ev = lane.evidence
            if (ev is None or ev.task != request.task or type(ev.trials) is not int
                    or type(ev.passed) is not int or ev.trials < MIN_TRIALS
                    or not 0 <= ev.passed <= ev.trials):
                row["reason_codes"].append("insufficient_or_invalid_evidence")
            else:
                score = Fraction(ev.passed, ev.trials)
                row.update(eligible=True, quality=f"{score.numerator}/{score.denominator}",
                           trials=ev.trials, cost_cents=lane.cost_cents)
                eligible.append((score, lane.cost_cents, lane.id))
        trace.append(row)
    if not eligible:
        return Decision("human_review", None, "no_eligible_evidenced_lane", tuple(trace))
    # Highest observed quality, then lowest cost, then stable identifier.
    _, _, winner = min(eligible, key=lambda x: (-x[0], x[1], x[2]))
    return Decision("recommendation", winner, "quality_then_cost_then_id", tuple(trace))
