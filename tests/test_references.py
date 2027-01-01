"""Every activity in the committed configuration points at things that exist.

The library's planner accepts a button, favorite or macro step whose target is
missing, so a slip in a hand edit would otherwise reach the hub.
"""

from pathlib import Path

from sofabaton_config import load_config

CONFIG = Path(__file__).resolve().parent.parent / "hub"
WAIT, INPUT, POWER_ON, POWER_OFF = 255, 197, 198, 199


def broken_references(config):
    devices = {row["device"]["device_id"]: row for row in config["devices"]}
    commands = {i: {c["command_id"] for c in row["commands"]} for i, row in devices.items()}
    broken = []
    for activity in config["activities"]:
        name, own_id = activity["device"]["name"], activity["device"]["device_id"]
        macros, favorites = activity["macros"], activity["favorite_slots"]
        targets = {**commands, own_id: {macro["button_id"] for macro in macros}}

        def check(where, device_id, command_id):
            if command_id not in targets.get(device_id, ()):
                broken.append(f"{name}: {where} -> device {device_id} command {command_id}")

        for button in activity["button_bindings"]:
            check(button["button_name"], button["device_id"], button["command_id"])
            if button["long_press_device_id"] is not None:
                check(f"{button['button_name']} long press",
                      button["long_press_device_id"], button["long_press_command_id"])
        for favorite in favorites:
            check(f"favorite {favorite['button_id']}", favorite["device_id"], favorite["command_id"])
        for macro in macros:
            for step in macro["steps"]:
                device_id, command_id = step["device_id"], step["command_id"]
                if command_id == WAIT:
                    continue
                if command_id not in (INPUT, POWER_ON, POWER_OFF):
                    check(macro["name"], device_id, command_id)
                elif device_id not in devices:
                    broken.append(f"{name}: {macro['name']} -> missing device {device_id}")
                elif command_id == INPUT and step["duration"]:
                    # The hub reads the number as a position in the input list, counted from 1.
                    position = step["duration"]
                    inputs = (devices[device_id].get("input_record") or {}).get("entries", [])
                    if position > len(inputs):
                        broken.append(f"{name}: {macro['name']} -> device {device_id} has no input {position}")
                    else:
                        check(f"input {position}", device_id, inputs[position - 1]["command_id"])

        # Every activity has both; if they are missing, its macros were lost when it was read from the hub.
        for power in {POWER_ON, POWER_OFF} - targets[own_id]:
            broken.append(f"{name}: macro {power} is missing")

        slots = [row["button_id"] for row in macros + favorites]
        broken += [f"{name}: slot {slot} is used twice" for slot in sorted(set(slots)) if slots.count(slot) > 1]
    return broken


def test_every_activity_points_at_things_that_exist():
    assert broken_references(load_config(CONFIG)) == []
