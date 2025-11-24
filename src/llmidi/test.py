"""MIDI testing functionality."""

import logging
import time

import rtmidi

from llmidi import config, devices

log = logging.getLogger(__name__)


def send_test_notes(port_index: int, channel: int = 0) -> list[str]:
    """
    Send a sequence of test MIDI notes to the specified port.

    Args:
        port_index: MIDI output port index
        channel: MIDI channel (0-15, default 0 = channel 1)

    Returns:
        List of status messages describing what was sent

    Raises:
        ValueError: If port_index is invalid or no device is available
    """
    output_ports = devices.get_output_ports()

    if not output_ports:
        raise ValueError("No MIDI output ports found")

    if port_index < 0 or port_index >= len(output_ports):
        raise ValueError(
            f"Port index {port_index} is out of range (0-{len(output_ports) - 1})"
        )

    midiout = rtmidi.MidiOut()
    midiout.open_port(port_index)

    messages = [f"Connected to: {output_ports[port_index]}"]

    # Note: MIDI messages are [status, note, velocity]
    # Status byte: 0x90 = Note On, 0x80 = Note Off
    # For channel, add channel number (0-15) to status byte
    note_on = 0x90 + channel
    note_off = 0x80 + channel

    # Send a simple sequence of notes (C, E, G, C)
    notes = [
        (60, "C4"),   # Middle C
        (64, "E4"),   # E
        (67, "G4"),   # G
        (72, "C5"),   # C (octave up)
    ]

    try:
        for note_num, note_name in notes:
            # Send Note On
            midiout.send_message([note_on, note_num, 100])  # velocity 100
            messages.append(f"Note ON:  {note_name} (MIDI {note_num})")
            time.sleep(0.5)

            # Send Note Off
            midiout.send_message([note_off, note_num, 0])
            messages.append(f"Note OFF: {note_name} (MIDI {note_num})")
            time.sleep(0.1)

    finally:
        # Clean up
        del midiout

    return messages


def test_with_saved_device(channel: int = 0) -> list[str]:
    """
    Send test notes using the saved device configuration.

    Args:
        channel: MIDI channel (0-15, default 0 = channel 1)

    Returns:
        List of status messages

    Raises:
        ValueError: If no device is configured or device is unavailable
    """
    device_config = config.load_device_config()

    if device_config is None:
        raise ValueError(
            "No device configured. Please run 'llmidi devices use' first."
        )

    port_index = device_config["port_index"]
    port_name = device_config["port_name"]

    messages = [f"Using saved device: [{port_index}] {port_name}"]
    messages.extend(send_test_notes(port_index, channel))

    return messages
