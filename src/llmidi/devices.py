"""MIDI device management functionality."""

import logging

import rtmidi

from llmidi import config

log = logging.getLogger(__name__)


def get_output_ports() -> list[str]:
    """Get list of available MIDI output ports."""
    midiout = rtmidi.MidiOut()
    return midiout.get_ports()


def get_input_ports() -> list[str]:
    """Get list of available MIDI input ports."""
    midiin = rtmidi.MidiIn()
    return midiin.get_ports()


def list_all_devices() -> tuple[list[str], list[str]]:
    """
    List all available MIDI devices.

    Returns:
        Tuple of (output_ports, input_ports)
    """
    return get_output_ports(), get_input_ports()


def select_device(port_index: int) -> tuple[int, str]:
    """
    Select a MIDI output device by port index.

    Args:
        port_index: The port index to select

    Returns:
        Tuple of (port_index, port_name)

    Raises:
        ValueError: If port_index is out of range
    """
    output_ports = get_output_ports()

    if not output_ports:
        raise ValueError("No MIDI output ports found")

    if port_index < 0 or port_index >= len(output_ports):
        raise ValueError(
            f"Port index {port_index} is out of range (0-{len(output_ports) - 1})"
        )

    port_name = output_ports[port_index]
    config.save_device_config(port_index, port_name)

    return port_index, port_name
