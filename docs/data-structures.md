# Data Structures

## Overview

This document defines the core data structures used in LLMIDI. The design prioritizes simplicity, AI-friendliness, and efficient manipulation during playback.

## Design Principles

1. **Immutability where possible**: Reduces threading bugs
2. **Flat structures**: Easier for AI to reason about
3. **Explicit over implicit**: Clear field names and types
4. **Validation built-in**: Data classes enforce constraints

## Core Data Structures

### Note

Represents a single note event in the sequence.

```python
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class Note:
    """
    A single note event in the sequence.

    Attributes:
        step: Position in the sequence (0-based)
        pitch: MIDI note number (0-127)
        velocity: How hard the note is struck (1-127)
        duration: Length in steps (0.25 = 16th, 1.0 = quarter, etc.)
        accent: Whether this note is accented (affects filter/velocity)
    """
    step: int
    pitch: int
    velocity: int
    duration: float = 1.0
    accent: bool = False

    def __post_init__(self):
        """Validate note parameters"""
        if not 0 <= self.pitch <= 127:
            raise ValueError(f"pitch must be 0-127, got {self.pitch}")
        if not 1 <= self.velocity <= 127:
            raise ValueError(f"velocity must be 1-127, got {self.velocity}")
        if self.duration <= 0:
            raise ValueError(f"duration must be positive, got {self.duration}")
        if self.step < 0:
            raise ValueError(f"step must be non-negative, got {self.step}")

    def with_velocity(self, velocity: int) -> 'Note':
        """Return a new Note with modified velocity"""
        return Note(self.step, self.pitch, velocity, self.duration, self.accent)

    def with_duration(self, duration: float) -> 'Note':
        """Return a new Note with modified duration"""
        return Note(self.step, self.pitch, self.velocity, duration, self.accent)

    def transposed(self, semitones: int) -> 'Note':
        """Return a new Note transposed by semitones"""
        new_pitch = self.pitch + semitones
        if not 0 <= new_pitch <= 127:
            raise ValueError(f"Transposition would result in invalid pitch {new_pitch}")
        return Note(self.step, new_pitch, self.velocity, self.duration, self.accent)

    def shifted(self, steps: int, pattern_length: int) -> 'Note':
        """Return a new Note shifted in time (wraps around)"""
        new_step = (self.step + steps) % pattern_length
        return Note(new_step, self.pitch, self.velocity, self.duration, self.accent)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization"""
        return {
            'step': self.step,
            'pitch': self.pitch,
            'velocity': self.velocity,
            'duration': self.duration,
            'accent': self.accent,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Note':
        """Create Note from dictionary"""
        return cls(**data)
```

**Why frozen=True?**
- Immutable notes prevent accidental modification
- Thread-safe by default
- To modify, create a new Note (functional style)

---

### Pattern

Represents a complete musical pattern with all notes and settings.

```python
from dataclasses import dataclass, field
from typing import List, Tuple

@dataclass
class Pattern:
    """
    A complete musical pattern.

    Attributes:
        notes: List of Note objects
        length: Pattern length in steps (typically 16, 32, or 64)
        tempo: Tempo in BPM (20-300)
        swing: Swing amount 0.0-1.0 (0 = straight, 0.5 = triplet feel)
        name: Optional pattern name
    """
    notes: List[Note] = field(default_factory=list)
    length: int = 16
    tempo: float = 120.0
    swing: float = 0.0
    name: str = "Untitled"

    def __post_init__(self):
        """Validate pattern parameters"""
        if not 1 <= self.length <= 64:
            raise ValueError(f"length must be 1-64, got {self.length}")
        if not 20 <= self.tempo <= 300:
            raise ValueError(f"tempo must be 20-300, got {self.tempo}")
        if not 0.0 <= self.swing <= 1.0:
            raise ValueError(f"swing must be 0.0-1.0, got {self.swing}")

        # Validate all notes are within pattern length
        for note in self.notes:
            if note.step >= self.length:
                raise ValueError(
                    f"Note at step {note.step} exceeds pattern length {self.length}"
                )

    def add_note(self, note: Note) -> None:
        """Add a note to the pattern"""
        if note.step >= self.length:
            raise ValueError(f"Note step {note.step} exceeds pattern length {self.length}")
        self.notes.append(note)

    def remove_note(self, step: int, pitch: Optional[int] = None) -> int:
        """
        Remove note(s) from a step.

        Args:
            step: Step to remove from
            pitch: Specific pitch to remove, or None for all notes at step

        Returns:
            Number of notes removed
        """
        if pitch is None:
            # Remove all notes at this step
            original_count = len(self.notes)
            self.notes = [n for n in self.notes if n.step != step]
            return original_count - len(self.notes)
        else:
            # Remove specific note
            original_count = len(self.notes)
            self.notes = [n for n in self.notes if not (n.step == step and n.pitch == pitch)]
            return original_count - len(self.notes)

    def get_notes_at_step(self, step: int) -> List[Note]:
        """Get all notes at a specific step"""
        return [n for n in self.notes if n.step == step]

    def clear(self) -> None:
        """Remove all notes"""
        self.notes.clear()

    def transpose(self, semitones: int) -> None:
        """Transpose all notes by semitones"""
        self.notes = [note.transposed(semitones) for note in self.notes]

    def shift(self, steps: int) -> None:
        """Shift all notes forward/backward in time"""
        self.notes = [note.shifted(steps, self.length) for note in self.notes]

    def count_notes(self) -> int:
        """Return total number of notes"""
        return len(self.notes)

    def get_pitch_range(self) -> Tuple[int, int]:
        """Return (lowest_pitch, highest_pitch) or (0, 0) if empty"""
        if not self.notes:
            return (0, 0)
        pitches = [n.pitch for n in self.notes]
        return (min(pitches), max(pitches))

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization"""
        return {
            'notes': [n.to_dict() for n in self.notes],
            'length': self.length,
            'tempo': self.tempo,
            'swing': self.swing,
            'name': self.name,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Pattern':
        """Create Pattern from dictionary"""
        notes = [Note.from_dict(n) for n in data['notes']]
        return cls(
            notes=notes,
            length=data['length'],
            tempo=data['tempo'],
            swing=data.get('swing', 0.0),
            name=data.get('name', 'Untitled'),
        )

    def clone(self) -> 'Pattern':
        """Create a deep copy of this pattern"""
        return Pattern(
            notes=self.notes.copy(),
            length=self.length,
            tempo=self.tempo,
            swing=self.swing,
            name=self.name,
        )
```

---

### SequencerState

Tracks the current playback state.

```python
from dataclasses import dataclass
from enum import Enum
from typing import List
import time

class PlaybackState(Enum):
    """Playback states"""
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"

@dataclass
class ScheduledNoteOff:
    """A note scheduled to be turned off at a specific time"""
    pitch: int
    off_time: float  # Absolute time (from time.perf_counter())

@dataclass
class SequencerState:
    """
    Current state of the sequencer.

    Attributes:
        pattern: The pattern being played
        state: Current playback state
        current_step: Current position in the pattern (0-based)
        clock_count: Number of MIDI clocks since start (for internal timing)
        scheduled_note_offs: Notes waiting to be turned off
        start_time: When playback started (for time calculations)
    """
    pattern: Pattern
    state: PlaybackState = PlaybackState.STOPPED
    current_step: int = 0
    clock_count: int = 0
    scheduled_note_offs: List[ScheduledNoteOff] = field(default_factory=list)
    start_time: float = field(default_factory=time.perf_counter)

    def reset(self) -> None:
        """Reset playback state to beginning"""
        self.current_step = 0
        self.clock_count = 0
        self.scheduled_note_offs.clear()
        self.start_time = time.perf_counter()

    def is_playing(self) -> bool:
        """Check if currently playing"""
        return self.state == PlaybackState.PLAYING

    def advance_step(self) -> None:
        """Move to next step (wraps around)"""
        self.current_step = (self.current_step + 1) % self.pattern.length

    def schedule_note_off(self, pitch: int, duration_seconds: float) -> None:
        """Schedule a note to be turned off after duration"""
        off_time = time.perf_counter() + duration_seconds
        self.scheduled_note_offs.append(ScheduledNoteOff(pitch, off_time))

    def get_due_note_offs(self) -> List[int]:
        """
        Get pitches that should be turned off now.

        Returns:
            List of MIDI note numbers to turn off
        """
        current_time = time.perf_counter()
        due_pitches = []

        # Find and remove due note offs
        remaining = []
        for note_off in self.scheduled_note_offs:
            if note_off.off_time <= current_time:
                due_pitches.append(note_off.pitch)
            else:
                remaining.append(note_off)

        self.scheduled_note_offs = remaining
        return due_pitches
```

---

### SynthParameters

Holds current synth parameter values (for DB-01 control).

```python
from dataclasses import dataclass

@dataclass
class SynthParameters:
    """
    Current synthesizer parameter settings.

    All values are MIDI CC values (0-127).
    """
    filter_cutoff: int = 64
    filter_resonance: int = 40
    envelope_decay: int = 50
    accent_amount: int = 80
    lfo_rate: int = 60

    def __post_init__(self):
        """Validate all parameters are in MIDI range"""
        for field_name, value in self.__dict__.items():
            if not 0 <= value <= 127:
                raise ValueError(f"{field_name} must be 0-127, got {value}")

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            'filter_cutoff': self.filter_cutoff,
            'filter_resonance': self.filter_resonance,
            'envelope_decay': self.envelope_decay,
            'accent_amount': self.accent_amount,
            'lfo_rate': self.lfo_rate,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'SynthParameters':
        """Create from dictionary"""
        return cls(**data)
```

---

## Helper Functions

### MIDI Utilities

```python
def midi_note_to_name(note_number: int) -> str:
    """
    Convert MIDI note number to note name.

    Examples:
        60 -> "C4"
        45 -> "A2"
    """
    if not 0 <= note_number <= 127:
        raise ValueError(f"Note number must be 0-127, got {note_number}")

    note_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    octave = (note_number // 12) - 1
    note_name = note_names[note_number % 12]

    return f"{note_name}{octave}"

def note_name_to_midi(note_name: str) -> int:
    """
    Convert note name to MIDI number.

    Examples:
        "C4" -> 60
        "A2" -> 45
    """
    note_names = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

    # Parse note name and octave
    name = note_name[:-1]
    octave = int(note_name[-1])

    # Handle sharps/flats
    offset = 0
    if '#' in name or 's' in name:
        offset = 1
        name = name[0]
    elif 'b' in name:
        offset = -1
        name = name[0]

    note_value = note_names[name] + offset
    midi_number = (octave + 1) * 12 + note_value

    return midi_number
```

### Pattern Generation

```python
import random

def generate_random_pattern(
    length: int = 16,
    density: float = 0.5,
    pitch_range: Tuple[int, int] = (36, 60),
    velocity_range: Tuple[int, int] = (80, 120)
) -> Pattern:
    """
    Generate a random pattern.

    Args:
        length: Pattern length in steps
        density: Probability of a note on each step (0.0-1.0)
        pitch_range: (min_pitch, max_pitch)
        velocity_range: (min_velocity, max_velocity)

    Returns:
        New Pattern with random notes
    """
    pattern = Pattern(length=length)

    for step in range(length):
        if random.random() < density:
            pitch = random.randint(*pitch_range)
            velocity = random.randint(*velocity_range)
            duration = random.choice([0.5, 1.0, 1.5, 2.0])
            accent = random.random() < 0.2  # 20% chance of accent

            note = Note(step, pitch, velocity, duration, accent)
            pattern.add_note(note)

    return pattern
```

---

## Serialization

### JSON Export/Import

```python
import json
from pathlib import Path

def save_pattern(pattern: Pattern, filepath: Path) -> None:
    """Save pattern to JSON file"""
    with open(filepath, 'w') as f:
        json.dump(pattern.to_dict(), f, indent=2)

def load_pattern(filepath: Path) -> Pattern:
    """Load pattern from JSON file"""
    with open(filepath, 'r') as f:
        data = json.load(f)
    return Pattern.from_dict(data)
```

### Example JSON Format

```json
{
  "name": "Simple Bassline",
  "length": 16,
  "tempo": 128.0,
  "swing": 0.0,
  "notes": [
    {
      "step": 0,
      "pitch": 45,
      "velocity": 120,
      "duration": 1.0,
      "accent": true
    },
    {
      "step": 4,
      "pitch": 48,
      "velocity": 100,
      "duration": 0.5,
      "accent": false
    },
    {
      "step": 8,
      "pitch": 52,
      "velocity": 110,
      "duration": 1.0,
      "accent": false
    },
    {
      "step": 12,
      "pitch": 45,
      "velocity": 100,
      "duration": 1.0,
      "accent": false
    }
  ]
}
```

---

## Memory Considerations

### Typical Pattern Size

```
Pattern with 16 steps, 10 notes:
- Note object: ~48 bytes each
- Pattern object: ~200 bytes + notes
- Total: ~700 bytes

Pattern with 64 steps, 40 notes:
- ~2.5 KB

Conclusion: Memory is not a concern for typical patterns
```

### Performance

- List operations (add/remove notes): O(n) where n = number of notes
- Get notes at step: O(n) linear scan
- For typical patterns (< 100 notes), this is fast enough

**Optimization opportunities (if needed):**
- Index notes by step: `Dict[int, List[Note]]`
- Sorted list for faster step lookup
- Only optimize if profiling shows bottleneck

---

## Thread Safety

The mutable structures (`Pattern`, `SequencerState`) require locking:

```python
import threading

class ThreadSafePattern:
    """Thread-safe wrapper around Pattern"""

    def __init__(self, pattern: Pattern):
        self._pattern = pattern
        self._lock = threading.RLock()

    def add_note(self, note: Note) -> None:
        with self._lock:
            self._pattern.add_note(note)

    def get_notes_at_step(self, step: int) -> List[Note]:
        with self._lock:
            return self._pattern.get_notes_at_step(step).copy()

    # ... wrap all other methods
```

**Best practice:** Use locks for all pattern modifications, even during playback.

---

## Usage Examples

### Creating a Pattern

```python
# Create empty pattern
pattern = Pattern(length=16, tempo=128.0, name="My Bassline")

# Add notes
pattern.add_note(Note(step=0, pitch=45, velocity=120, accent=True))
pattern.add_note(Note(step=4, pitch=48, velocity=100, duration=0.5))
pattern.add_note(Note(step=8, pitch=52, velocity=110))
pattern.add_note(Note(step=12, pitch=45, velocity=100))

# Modify pattern
pattern.transpose(5)  # Up a fourth
pattern.shift(2)      # Shift forward 2 steps

# Save
save_pattern(pattern, Path("bassline.json"))
```

### Using in Sequencer

```python
# Create pattern and state
pattern = Pattern(length=16, tempo=120.0)
state = SequencerState(pattern=pattern)

# During playback
notes = pattern.get_notes_at_step(state.current_step)
for note in notes:
    # Send MIDI Note On
    send_note_on(note.pitch, note.velocity)

    # Schedule Note Off
    duration_seconds = calculate_note_duration(note.duration, pattern.tempo)
    state.schedule_note_off(note.pitch, duration_seconds)

# Later, turn off notes
due_pitches = state.get_due_note_offs()
for pitch in due_pitches:
    send_note_off(pitch)
```

This data structure design provides a clean foundation for the sequencer implementation.
