"""The library's real planner, fed this repo's committed configuration."""

import copy
from pathlib import Path

from sofabaton.hub_sync import build_hub_sync_plan

from sofabaton_config import KINDS, desired_state, load_config

CONFIG = Path(__file__).resolve().parent.parent / "hub"


def live_hub(config):
    """What the hub reports: the same configuration plus its live state."""
    live = copy.deepcopy(config)
    for kind in KINDS:
        for row in live[kind]:
            row["device"].update(power_state=1, input_flag=0)
    return live


def plan(baseline, config):
    return build_hub_sync_plan(baseline, desired_state(baseline, config), hub_version="X2")


def test_unchanged_config_plans_nothing():
    config = load_config(CONFIG)

    assert plan(live_hub(config), config).items == ()


def test_the_input_the_receiver_was_last_switched_to_is_not_a_change():
    # Seen on the hub: the receiver's input_flag went from 1 to 6 when an activity selected its sixth input.
    config = load_config(CONFIG)
    live = live_hub(config)
    receiver = next(row for row in live["devices"] if row["device"]["name"] == "Receiver")
    receiver["device"]["input_flag"] = 6

    assert plan(live, config).items == ()


def test_renamed_command_plans_exactly_one_rename():
    config = load_config(CONFIG)
    edited = copy.deepcopy(config)
    receiver = next(row for row in edited["devices"] if row["device"]["name"] == "Receiver")
    receiver["commands"][0]["name"] = "Renamed in the repo"

    items = plan(live_hub(config), edited).items

    assert [(item.kind, item.entity_id, [s.kind for s in item.steps]) for item in items] == [
        ("sync_device", receiver["device"]["device_id"], ["command_rename"]),
    ]
