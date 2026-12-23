"""All lanes, grants, performance observations and costs are fictional."""
import json
from dataclasses import asdict, replace

from router import Evidence, Grant, Lane, Request, route


def scenarios():
    req = Request("operator-a", "summarize", "restricted", frozenset({"read"}), 10, True)
    grant = Grant("operator-a", "summarize", frozenset({"restricted"}), frozenset({"device"}),
                  frozenset({"read"}), frozenset({"lane-a", "lane-b"}), True)
    lanes = (
        Lane("lane-a", "approved_service", frozenset({"restricted"}), frozenset({"read"}),
             True, 1, Evidence("summarize", 5, 5)),
        Lane("lane-b", "device", frozenset({"restricted"}), frozenset({"read"}),
             True, 6, Evidence("summarize", 4, 5)),
    )
    return {
        "privacy_gate_overrides_quality_and_cost": route(req, grant, lanes),
        "revoked_grant": route(req, replace(grant, active=False), lanes),
        "no_safe_lane": route(req, grant, (lanes[0], replace(lanes[1], available=False))),
        "insufficient_evidence": route(req, grant, (lanes[0], replace(lanes[1], evidence=Evidence("summarize", 2, 2)))),
        "equal_quality_cheaper_lane": route(
            req, replace(grant, locations=frozenset({"device", "approved_service"})),
            (lanes[0], replace(lanes[1], evidence=Evidence("summarize", 5, 5)))),
    }


if __name__ == "__main__":
    print(json.dumps({label: asdict(decision) for label, decision in scenarios().items()},
                     indent=2))
