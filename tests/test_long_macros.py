"""A macro too long for two of the hub's messages is read back whole."""

from sofabaton.macros import MacroAssembler, parse_macro_records_from_burst

import sofabaton_config  # noqa: F401  (importing it corrects the library's macro reader)

ACTIVITY, FRAME_BODY = 106, 250


def hub_messages(slot, name, steps):
    """One macro the way an X2 sends it, copied from a capture of a real hub."""
    rows = b"".join(bytes([device, command, 0, 0, 0, 0, 0, 0, 0, 255]) for device, command in steps)
    body = bytes([ACTIVITY, slot, len(steps)]) + rows + name.encode("utf-16-be").ljust(60, b"\0") + b"\0"
    pages = [body[:FRAME_BODY - 6]]
    rest = body[FRAME_BODY - 6:]
    pages += [rest[i:i + FRAME_BODY - 3] for i in range(0, len(rest), FRAME_BODY - 3)]
    first = bytes([1, 0, 1, 1]) + len(pages).to_bytes(2, "big") + pages[0]
    return [first] + [bytes([1, 0, number]) + page for number, page in enumerate(pages[1:], 2)]


def read_back(messages):
    assembler = MacroAssembler()
    return [
        (record.key_id, record.label, [(key.device_id, key.key_id) for key in record.key_sequence])
        for message in messages
        for activity, data, starts in assembler.feed(len(message) << 8 | 0x13, message)
        for record in parse_macro_records_from_burst(
            data, activity_id=activity, record_boundaries=starts, hub_version="X2")
    ]


def test_a_macro_spanning_six_messages_is_read_whole():
    steps = [(2, 100 + i % 20) for i in range(121)]
    messages = hub_messages(14, "Retro Picture", steps)
    assert len(messages) == 6

    assert read_back(messages) == [(14, "Retro Picture", steps)]


def test_a_macro_in_one_message_is_still_read():
    steps = [(1, 89), (1, 87)]

    assert read_back(hub_messages(3, "Movie -20dB", steps)) == [(3, "Movie -20dB", steps)]
