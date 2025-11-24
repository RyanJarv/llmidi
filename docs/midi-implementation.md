# MIDI Implementation Guide

## Overview

This document details the MIDI implementation for LLMIDI, covering clock generation, note output, and synchronization with the Erica Synths Bassline DB-01.

## MIDI Clock Fundamentals

### Timing Specification

The MIDI clock standard defines:
- **24 PPQN (Pulses Per Quarter Note)**: 24 clock messages for each quarter note
- **Clock Message**: 0xF8 (248 decimal)
- **Continuous**: Clock must be sent during playback, stop when paused

### Transport Messages

| Message   | Hex  | Decimal | When to Send |
|-----------|------|---------|--------------|
| Start     | 0xFA | 250     | Begin playback from position 0 |
| Stop      | 0xFC | 252     | Stop playback |
| Continue  | 0xFB | 251     | Resume playback from current position |

**Important:** Start/Stop/Continue are sent once. Clock (0xF8) is sent continuously during playback.

## Clock Generator Implementation

### Calculating Clock Interval

```python
def calculate_clock_interval(bpm: float) -> float:
    """
    Calculate the time between MIDI clock messages.

    Args:
        bpm: Beats per minute (tempo)

    Returns:
        Time in seconds between clock pulses
    """
    # One beat = one quarter note
    seconds_per_beat = 60.0 / bpm

    # 24 clock pulses per quarter note
    seconds_per_clock = seconds_per_beat / 24.0

    return seconds_per_clock

# Example: 120 BPM
# 60 / 120 = 0.5 seconds per beat
# 0.5 / 24 = 0.0208333 seconds per clock (20.83ms)
```

### High-Precision Timing

Python's standard `time.sleep()` is not accurate enough for MIDI timing. Use high-resolution alternatives:

```python
import time
import threading

class MIDIClock:
    def __init__(self, midi_out, bpm: float):
        self.midi_out = midi_out
        self.bpm = bpm
        self.running = False
        self.clock_interval = self.calculate_clock_interval(bpm)
        self.thread = None

    def calculate_clock_interval(self, bpm: float) -> float:
        return (60.0 / bpm) / 24.0

    def start(self):
        """Start the MIDI clock"""
        self.running = True

        # Send MIDI Start message
        self.midi_out.send_message([0xFA])

        # Start clock thread
        self.thread = threading.Thread(target=self._clock_loop, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop the MIDI clock"""
        self.running = False

        # Send MIDI Stop message
        self.midi_out.send_message([0xFC])

        if self.thread:
            self.thread.join()

    def _clock_loop(self):
        """Send clock messages at precise intervals"""
        next_tick = time.perf_counter()

        while self.running:
            # Send clock message
            self.midi_out.send_message([0xF8])

            # Calculate next tick time
            next_tick += self.clock_interval

            # Sleep until next tick
            sleep_time = next_tick - time.perf_counter()
            if sleep_time > 0:
                time.sleep(sleep_time)
            # If we're behind, don't sleep (catch up)

    def set_tempo(self, bpm: float):
        """Change tempo (can be called during playback)"""
        self.bpm = bpm
        self.clock_interval = self.calculate_clock_interval(bpm)
```

### Timing Accuracy Considerations

**Jitter**: Small variations in timing can cause audible issues
- Use `time.perf_counter()` for high-resolution timing
- Calculate next tick based on start time, not relative delays
- Avoid blocking operations in the clock loop

**Drift**: Accumulating timing errors over many beats
- Use absolute time calculations (`next_tick += interval`)
- Don't use relative timing (`time.sleep(interval)` repeatedly)

**Latency**: MIDI message sending takes time
- Account for ~1-3ms USB MIDI latency
- Send clock slightly early if needed (advanced)

## Note Messages

### Note On/Off Format

```
Note On:  [0x90 + channel, note_number, velocity]
Note Off: [0x80 + channel, note_number, velocity]
```

For the DB-01 on channel 1:
```python
# Note On - A2 (MIDI 45) with velocity 100
midi_out.send_message([0x90, 45, 100])

# Note Off - A2
midi_out.send_message([0x80, 45, 0])
```

**Alternative Note Off:**
Many devices treat a Note On with velocity 0 as Note Off:
```python
# Note Off using Note On with velocity 0
midi_out.send_message([0x90, 45, 0])
```

### MIDI Channel Numbers

MIDI channels are 1-16 for humans, but 0-15 in the protocol:
```python
def channel_to_status_byte(channel: int, message_type: int) -> int:
    """
    Convert human channel number to MIDI status byte.

    Args:
        channel: 1-16 (human numbering)
        message_type: 0x90 (Note On), 0x80 (Note Off), 0xB0 (CC), etc.

    Returns:
        Status byte with channel encoded
    """
    return message_type | (channel - 1)

# Example: Note On, Channel 1
status_byte = channel_to_status_byte(1, 0x90)  # Returns 0x90
```

## Sequencer Timing

### Step-Based Sequencing

The sequencer operates on steps, typically 16th notes:

```python
class Sequencer:
    def __init__(self, midi_out, bpm: float, steps_per_beat: int = 4):
        self.midi_out = midi_out
        self.bpm = bpm
        self.steps_per_beat = steps_per_beat  # 4 = 16th notes
        self.clock = MIDIClock(midi_out, bpm)

        # 24 PPQN / steps_per_beat = clocks per step
        self.clocks_per_step = 24 // steps_per_beat  # 6 for 16th notes

        self.current_step = 0
        self.clock_counter = 0

    def on_clock_tick(self):
        """Called for each MIDI clock pulse (24 PPQN)"""
        self.clock_counter += 1

        # Advance step when we've received enough clock pulses
        if self.clock_counter >= self.clocks_per_step:
            self.clock_counter = 0
            self._advance_step()

    def _advance_step(self):
        """Move to next step and trigger any notes"""
        # Check for notes at current step
        notes_at_step = self.get_notes_at_step(self.current_step)

        for note in notes_at_step:
            # Send Note On
            self.midi_out.send_message([0x90, note.pitch, note.velocity])

            # Schedule Note Off for later
            self._schedule_note_off(note)

        # Advance step
        self.current_step = (self.current_step + 1) % self.pattern_length
```

### Note Duration Handling

Notes can last multiple steps. We need to track when to send Note Off:

```python
from dataclasses import dataclass
from typing import List
import time

@dataclass
class ScheduledNoteOff:
    pitch: int
    off_time: float  # Absolute time when Note Off should be sent

class Sequencer:
    def __init__(self, midi_out, bpm: float):
        self.scheduled_note_offs: List[ScheduledNoteOff] = []
        self.step_duration = self._calculate_step_duration(bpm)

    def _calculate_step_duration(self, bpm: float) -> float:
        """Calculate duration of one step in seconds"""
        beats_per_second = bpm / 60.0
        steps_per_second = beats_per_second * 4  # Assuming 16th notes
        return 1.0 / steps_per_second

    def _schedule_note_off(self, note):
        """Schedule a Note Off for the future"""
        off_time = time.perf_counter() + (note.duration * self.step_duration)
        self.scheduled_note_offs.append(
            ScheduledNoteOff(note.pitch, off_time)
        )

    def _process_note_offs(self):
        """Check and send any due Note Off messages"""
        current_time = time.perf_counter()

        # Find notes that should be turned off
        due_notes = [n for n in self.scheduled_note_offs if n.off_time <= current_time]

        for note_off in due_notes:
            self.midi_out.send_message([0x80, note_off.pitch, 0])
            self.scheduled_note_offs.remove(note_off)
```

## Control Change (CC) Messages

The DB-01 supports MIDI CC for parameter control:

```python
def send_cc(midi_out, channel: int, cc_number: int, value: int):
    """
    Send a Control Change message.

    Args:
        midi_out: MIDI output device
        channel: MIDI channel (1-16)
        cc_number: Controller number (0-127)
        value: Controller value (0-127)
    """
    status_byte = 0xB0 | (channel - 1)
    midi_out.send_message([status_byte, cc_number, value])

# Example: Set filter cutoff (CC 74) to 80
send_cc(midi_out, 1, 74, 80)
```

### Common DB-01 CC Numbers

Based on typical analog synth implementations (refer to BASSLINE.md for specifics):

| Parameter        | CC# | Range | Description |
|------------------|-----|-------|-------------|
| Filter Cutoff    | 74  | 0-127 | Low-pass filter frequency |
| Filter Resonance | 71  | 0-127 | Filter resonance/emphasis |
| Envelope Decay   | 75  | 0-127 | Amplitude envelope decay |
| Accent Level     | 76  | 0-127 | Accent amount |
| LFO Rate         | 3   | 0-127 | LFO speed |

**Note:** Verify actual CC mappings in the DB-01 manual or through testing.

## Threading Architecture

```
Main Thread
├── Handles user input and AI tool calls
└── Modifies pattern data (with locks)

Clock Thread
├── Sends MIDI clock at precise intervals (0xF8)
└── Calls sequencer.on_clock_tick()

Sequencer Thread
├── Monitors scheduled note offs
├── Sends Note On messages at step boundaries
└── Sends Note Off messages when duration expires

MIDI Output
└── Shared resource (thread-safe via python-rtmidi)
```

### Thread Safety

```python
import threading

class ThreadSafeSequencer:
    def __init__(self):
        self.pattern_lock = threading.Lock()
        self.notes = []

    def add_note(self, note):
        """Add a note (called from main thread)"""
        with self.pattern_lock:
            self.notes.append(note)

    def get_notes_at_step(self, step):
        """Get notes (called from clock thread)"""
        with self.pattern_lock:
            return [n for n in self.notes if n.step == step]
```

## DB-01 Specific Configuration

### External Clock Mode

The DB-01 must be set to receive external clock:
1. Hold MENU button
2. Navigate to CLOCK SOURCE
3. Set to "EXTERNAL" or "MIDI"
4. Save settings

### MIDI Channel

The DB-01 listens on MIDI Channel 1 by default. Verify in settings:
1. MENU → MIDI CHANNEL
2. Ensure set to 1

### Receive Settings

Enable MIDI note reception:
1. MENU → MIDI IN
2. Enable NOTE messages

## Testing MIDI Output

### List Available Ports

```python
import rtmidi

midiout = rtmidi.MidiOut()
available_ports = midiout.get_ports()

for i, port in enumerate(available_ports):
    print(f"{i}: {port}")
```

### Send Test Note

```python
import rtmidi
import time

midiout = rtmidi.MidiOut()
available_ports = midiout.get_ports()

# Open the DB-01 port (adjust index as needed)
midiout.open_port(0)

# Send Note On - A2 (45) with velocity 100
midiout.send_message([0x90, 45, 100])
time.sleep(1.0)

# Send Note Off
midiout.send_message([0x80, 45, 0])

# Clean up
midiout.close_port()
```

### Test Clock

```python
import rtmidi
import time

midiout = rtmidi.MidiOut()
midiout.open_port(0)

# Send Start
midiout.send_message([0xFA])

# Send 96 clocks (4 beats at 24 PPQN)
clock_interval = (60.0 / 120.0) / 24.0  # 120 BPM
for _ in range(96):
    midiout.send_message([0xF8])
    time.sleep(clock_interval)

# Send Stop
midiout.send_message([0xFC])

midiout.close_port()
```

## Common Issues and Solutions

### Issue: Notes stick or don't turn off
**Cause:** Note Off messages not sent or lost
**Solution:** Always send Note Off for every Note On, even when stopping playback

### Issue: Timing drifts over time
**Cause:** Using relative timing (sleep repeatedly)
**Solution:** Use absolute time calculations based on start time

### Issue: Jittery or uneven timing
**Cause:** Blocking operations in clock thread
**Solution:** Keep clock loop minimal, offload work to other threads

### Issue: DB-01 doesn't respond to clock
**Cause:** DB-01 not set to external clock mode
**Solution:** Check DB-01 clock source settings

### Issue: No sound from notes
**Cause:** Wrong MIDI channel or Note Off sent too quickly
**Solution:** Verify channel 1, ensure Note Off after sufficient duration

## Performance Considerations

### Latency Budget

- MIDI message: ~0.3ms to serialize
- USB MIDI: 1-3ms latency
- DB-01 processing: <1ms
- **Total:** ~5ms acceptable latency

### CPU Usage

- Clock thread runs continuously: lightweight
- Avoid complex calculations in clock callback
- Profile with: `python -m cProfile`

### Memory

- Scheduled Note Off list grows with long notes
- Limit pattern size to 64 steps max
- Clean up completed Note Offs promptly

## Reference Implementation Outline

```python
# sequencer.py
class MIDIClock:
    """Handles MIDI clock generation at 24 PPQN"""
    pass

class Sequencer:
    """Step-based sequencer with pattern playback"""

    def __init__(self, midi_out, pattern, bpm):
        self.clock = MIDIClock(midi_out, bpm)
        self.pattern = pattern

    def start(self):
        """Start playback"""
        self.clock.start()

    def stop(self):
        """Stop playback and send all Note Offs"""
        self._send_all_note_offs()
        self.clock.stop()

    def on_clock_tick(self):
        """Called 24 times per quarter note"""
        pass

    def _advance_step(self):
        """Move to next step and trigger notes"""
        pass
```

This implementation guide provides the foundation for precise MIDI timing and communication with the DB-01.
