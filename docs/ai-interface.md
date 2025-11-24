# AI Tool Calling Interface

## Overview

The AI interface is designed to allow LLMs to control the sequencer through a set of well-defined tool functions. Each function represents a single, clear operation that modifies the sequencer state or controls playback.

## Design Philosophy

### 1. Natural Language to Function Mapping

The interface should feel natural when described in conversation:
- User: "Set the tempo to 128 BPM" → `set_tempo(128)`
- User: "Put a note on beat 1" → `add_note(0, 45, 100)`
- User: "Make it 16 steps long" → `set_pattern_length(16)`

### 2. Composability

Complex musical ideas are built from simple operations:
```python
# "Create a four-on-the-floor kick pattern"
set_pattern_length(16)
add_note(0, 36, 127)   # Kick on 1
add_note(4, 36, 127)   # Kick on 2
add_note(8, 36, 127)   # Kick on 3
add_note(12, 36, 127)  # Kick on 4
```

### 3. Error Recovery

Functions return descriptive success/error messages:
- Success: Confirms what was done
- Error: Explains what went wrong and how to fix it

This allows the LLM to self-correct and try alternative approaches.

## Core Tool Functions

### Transport Control

#### `start_playback() -> str`
Starts the sequencer playing from the beginning.

**Returns:**
- Success: "Playback started"
- Error: "Already playing" or "No pattern loaded"

**Example:**
```python
start_playback()
# "Playback started at 120 BPM, 16 steps"
```

---

#### `stop_playback() -> str`
Stops the sequencer.

**Returns:**
- Success: "Playback stopped"
- Error: "Already stopped"

---

#### `pause_playback() -> str`
Pauses playback at current position (allows resuming).

**Returns:**
- Success: "Playback paused at step X"

---

### Pattern Editing

#### `set_pattern_length(steps: int) -> str`
Sets the total length of the pattern in steps.

**Parameters:**
- `steps`: Number of steps (1-64, typically 16 or 32)

**Returns:**
- Success: "Pattern length set to 16 steps"
- Error: "Invalid length: must be 1-64"

**Notes:**
- Notes beyond the new length are preserved but won't play
- Common lengths: 16 (4 bars of 16th notes at 4/4), 32, 64

---

#### `set_tempo(bpm: float) -> str`
Sets the playback tempo.

**Parameters:**
- `bpm`: Beats per minute (20-300)

**Returns:**
- Success: "Tempo set to 120.0 BPM"
- Error: "Invalid tempo: must be 20-300 BPM"

**Notes:**
- Typical range: 80-140 for house/techno
- Changes take effect immediately, even during playback

---

#### `add_note(step: int, pitch: int, velocity: int = 100, duration: float = 1.0, accent: bool = False) -> str`
Adds a note to the pattern.

**Parameters:**
- `step`: Which step to place the note (0-based, 0 = first step)
- `pitch`: MIDI note number (0-127, typically 24-84 for basslines)
  - Middle C (C4) = 60
  - A2 (low bassline) = 45
- `velocity`: How hard the note is struck (1-127)
  - 1-40: Very soft
  - 50-90: Medium
  - 100-127: Hard
- `duration`: Length in steps (0.25 = 16th note, 1.0 = quarter note, 2.0 = half note)
- `accent`: If true, applies accent (increases filter cutoff and velocity)

**Returns:**
- Success: "Added note C3 (pitch 48) at step 4"
- Error: "Step 20 out of range for 16-step pattern"

**Examples:**
```python
# Basic note on beat 1
add_note(0, 45, 100)

# Short staccato note
add_note(4, 48, 90, duration=0.25)

# Accented note with emphasis
add_note(8, 52, 120, accent=True)

# Long sustained note
add_note(12, 45, 80, duration=4.0)
```

---

#### `remove_note(step: int, pitch: Optional[int] = None) -> str`
Removes note(s) from a step.

**Parameters:**
- `step`: Which step to remove from
- `pitch`: Specific note to remove, or None to remove all notes at this step

**Returns:**
- Success: "Removed note C3 from step 4" or "Removed 2 notes from step 4"
- Error: "No notes found at step 4"

**Notes:**
- Multiple notes can exist on the same step (chords)
- Omitting pitch removes all notes at that step

---

#### `modify_note(step: int, pitch: int, velocity: Optional[int] = None, duration: Optional[float] = None, accent: Optional[bool] = None) -> str`
Modifies an existing note's properties.

**Parameters:**
- `step`: Step where the note exists
- `pitch`: Which note to modify
- `velocity`: New velocity (or None to keep current)
- `duration`: New duration (or None to keep current)
- `accent`: New accent state (or None to keep current)

**Returns:**
- Success: "Modified note C3 at step 4"
- Error: "No note C3 found at step 4"

---

#### `clear_pattern() -> str`
Removes all notes from the pattern.

**Returns:**
- Success: "Pattern cleared (removed X notes)"

**Notes:**
- Preserves pattern length and tempo
- Useful for starting fresh

---

### Pattern Manipulation

#### `shift_pattern(steps: int) -> str`
Shifts all notes forward or backward by a number of steps.

**Parameters:**
- `steps`: Number of steps to shift (positive = forward, negative = backward)

**Returns:**
- Success: "Pattern shifted by 4 steps"

**Notes:**
- Notes wrap around (step 15 + 1 = step 0 in a 16-step pattern)

---

#### `transpose_pattern(semitones: int) -> str`
Transposes all notes up or down.

**Parameters:**
- `semitones`: Number of semitones (positive = up, negative = down)

**Returns:**
- Success: "Pattern transposed up 5 semitones"
- Error: "Transposition would exceed MIDI range"

---

#### `randomize_pattern(density: float = 0.5) -> str`
Generates random notes in the pattern.

**Parameters:**
- `density`: How many steps should have notes (0.0-1.0)
  - 0.25 = sparse (every 4th step average)
  - 0.5 = medium
  - 0.75 = dense

**Returns:**
- Success: "Randomized pattern with 8 notes"

**Notes:**
- Uses musically sensible defaults (velocities 80-120, durations 0.5-1.0)
- Useful for experimentation

---

### Synth Parameter Control

These control DB-01 parameters via MIDI CC messages.

#### `set_filter_cutoff(value: int) -> str`
Sets the filter cutoff frequency.

**Parameters:**
- `value`: Cutoff amount (0-127)
  - 0 = fully closed (dark, muffled)
  - 64 = half open
  - 127 = fully open (bright, harsh)

**Returns:**
- Success: "Filter cutoff set to 64"

---

#### `set_filter_resonance(value: int) -> str`
Sets the filter resonance (emphasis).

**Parameters:**
- `value`: Resonance amount (0-127)
  - 0 = no resonance
  - 127 = maximum resonance (self-oscillation)

**Returns:**
- Success: "Filter resonance set to 80"

---

#### `set_envelope_decay(value: int) -> str`
Sets the envelope decay time.

**Parameters:**
- `value`: Decay time (0-127)
  - 0 = very short (percussive)
  - 127 = very long (sustained)

**Returns:**
- Success: "Envelope decay set to 40"

---

#### `set_accent_amount(value: int) -> str`
Sets how much accented notes affect the filter.

**Parameters:**
- `value`: Accent amount (0-127)

**Returns:**
- Success: "Accent amount set to 100"

---

### Pattern Querying

#### `get_pattern_info() -> dict`
Returns complete information about the current pattern.

**Returns:**
```python
{
    "length": 16,
    "tempo": 120.0,
    "note_count": 8,
    "playing": True,
    "current_step": 4,
    "notes": [
        {"step": 0, "pitch": 45, "velocity": 100, "duration": 1.0},
        # ... more notes
    ]
}
```

**Notes:**
- Useful for the AI to understand current state
- Can inform decision-making about modifications

---

#### `describe_pattern() -> str`
Returns a human-readable description of the pattern.

**Returns:**
- "16-step pattern at 120 BPM with 8 notes, currently playing at step 4"

---

## MIDI Note Reference

Common notes for basslines (DB-01 range):

```
Note  | MIDI # | Frequency | Use
------|--------|-----------|------------------
C2    | 36     | 65.4 Hz   | Very low bass
A2    | 45     | 110 Hz    | Standard bass root
C3    | 48     | 130.8 Hz  | Bass
E3    | 52     | 164.8 Hz  | Bass melody
A3    | 57     | 220 Hz    | High bass
C4    | 60     | 261.6 Hz  | Middle C (melody)
```

### Musical Intervals (in semitones)
- Octave: 12
- Perfect Fifth: 7
- Perfect Fourth: 5
- Major Third: 4
- Minor Third: 3

## Usage Patterns

### Example 1: Creating a Simple Bassline

User: "Create a simple techno bassline in A minor"

AI Tool Calls:
```python
set_tempo(128)
set_pattern_length(16)
clear_pattern()

# Root note on beats 1 and 3
add_note(0, 45, 120, duration=0.5)   # A2
add_note(8, 45, 120, duration=0.5)   # A2

# Fifth on beat 2
add_note(4, 52, 100, duration=0.5)   # E3

# Octave on beat 4
add_note(12, 57, 110, duration=0.5)  # A3

# Set filter for movement
set_filter_cutoff(70)
set_filter_resonance(60)

start_playback()
```

---

### Example 2: Adding Variation

User: "Make it more interesting with some off-beat notes"

AI Tool Calls:
```python
# Add syncopated notes between beats
add_note(2, 48, 80, duration=0.25)   # C3 (off-beat)
add_note(6, 50, 85, duration=0.25)   # D3 (off-beat)
add_note(10, 52, 90, duration=0.25)  # E3 (off-beat)

# Add an accented note for emphasis
modify_note(0, 45, velocity=127, accent=True)
```

---

### Example 3: Fixing Issues

User: "The last note is too short"

AI identifies last note is at step 12, pitch 57:
```python
modify_note(12, 57, duration=2.0)
# "Modified note A3 at step 12, duration set to 2.0 steps"
```

---

## Error Handling Strategy

When the LLM encounters an error:

1. **Parse the error message** to understand what went wrong
2. **Adjust parameters** based on the constraint
3. **Retry** with corrected values

Example:
```python
# First attempt
add_note(20, 45, 100)
# Error: "Step 20 out of range for 16-step pattern"

# LLM recognizes need to extend pattern or use valid step
set_pattern_length(32)
add_note(20, 45, 100)
# Success: "Added note A2 at step 20"
```

## Tool Response Format

All tool functions follow consistent formatting:

**Success responses:**
- Clear, descriptive confirmation
- Include relevant details (what changed)
- Use musical terminology when appropriate

**Error responses:**
- Explain what went wrong
- Suggest how to fix it
- Use clear, non-technical language when possible

This consistency helps the LLM learn from errors and make better decisions.
