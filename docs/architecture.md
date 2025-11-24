# LLMIDI Architecture

## Overview

LLMIDI is designed around a core principle: AI models cannot generate MIDI notes in real-time due to latency constraints. Instead, we create a sequencer that acts as a programmable buffer between the AI and the hardware, allowing the AI to update patterns via tool calls that are then played back with precise timing.

## System Components

```
┌─────────────┐
│    User     │
│ (Natural    │
│  Language)  │
└──────┬──────┘
       │
       v
┌─────────────────┐
│   LLM with      │
│  Tool Calling   │
└──────┬──────────┘
       │ Function Calls
       v
┌─────────────────┐         ┌──────────────┐
│  Sequencer      │────────>│ MIDI Clock   │
│  Engine         │         │ Generator    │
└──────┬──────────┘         └──────┬───────┘
       │                           │
       │ Note Events               │ Timing
       v                           v
┌─────────────────────────────────────┐
│        MIDI Output Layer            │
└──────────────┬──────────────────────┘
               │
               v
     ┌─────────────────┐
     │  Erica Synths   │
     │  Bassline DB-01 │
     │  (MIDI Ch 1)    │
     └─────────────────┘
```

## Core Components

### 1. Sequencer Engine

The heart of the system, responsible for:
- Storing note patterns and timing information
- Managing playback state (playing, stopped, position)
- Executing the sequence loop
- Sending note on/off messages at precise times

**Key Design Decisions:**
- Python-based for easy AI integration
- Thread-safe for concurrent updates during playback
- Step-based sequencing (not piano roll) for simplicity
- Optimized for modification via function calls

### 2. MIDI Clock Generator

Generates timing signals for external sync:
- Sends 24 MIDI clock pulses per quarter note (standard MIDI timing)
- Sends START, STOP, CONTINUE messages
- Maintains tempo in BPM
- Ensures precise timing using high-resolution timers

### 3. AI Tool Interface

Provides function calls for the LLM to:
- Set tempo
- Add/remove/modify notes
- Change pattern length
- Set note velocity, duration, pitch
- Control synth parameters (filter cutoff, resonance, etc.)
- Start/stop playback
- Clear/randomize patterns

### 4. MIDI Output Layer

Handles low-level MIDI communication:
- Interfaces with `python-rtmidi`
- Manages device connections
- Sends properly formatted MIDI messages
- Handles MIDI channel routing (Channel 1 for DB-01)

## Data Structures

### Pattern Representation

```python
@dataclass
class Note:
    """A single note event"""
    step: int          # Which step in the sequence (0-based)
    pitch: int         # MIDI note number (0-127)
    velocity: int      # Note velocity (1-127, 0 = note off)
    duration: float    # Duration in steps (0.5 = half step, 2.0 = two steps)
    accent: bool       # Accent flag (affects velocity/filter)

@dataclass
class Pattern:
    """A complete sequence pattern"""
    notes: List[Note]
    length: int        # Pattern length in steps (e.g., 16)
    tempo: float       # BPM
    swing: float       # Swing amount (0.0-1.0)
```

### Step-Based Sequencing

Each pattern is divided into steps (typically 16 or 32). Notes are placed on specific steps and can have fractional timing for sub-step precision.

**Advantages:**
- Simple mental model for both humans and AI
- Easy to express musically ("put a note on step 4")
- Natural fit for drum patterns and basslines
- Efficient for tool-based updates

## MIDI Implementation

### Channel Configuration
- **DB-01**: MIDI Channel 1
- **Clock**: Sent on all channels (per MIDI spec)

### Message Types Sent

1. **Timing Messages** (sent continuously during playback)
   - Clock (0xF8): 24 per quarter note
   - Start (0xFA): When playback begins
   - Stop (0xFC): When playback stops
   - Continue (0xFB): When resuming

2. **Note Messages** (Channel 1)
   - Note On (0x90 + channel): When a note starts
   - Note Off (0x80 + channel): When a note ends

3. **Control Change** (Channel 1, optional)
   - CC messages for filter cutoff, resonance, etc.
   - See BASSLINE.md for supported parameters

### Timing Precision

Critical requirements:
- MIDI clock must be sent at precise 24ppqn intervals
- Use Python's `threading.Timer` or `time.perf_counter()` for high-resolution timing
- Account for message sending latency
- Notes must trigger on exact step boundaries

## AI Tool Calling Interface

### Design Principles

1. **Atomic Operations**: Each tool call should accomplish one clear task
2. **Idempotent**: Repeated calls with same parameters produce same result
3. **Descriptive**: Function names clearly indicate what they do
4. **Validated**: Input validation prevents invalid states

### Example Tool Functions

```python
def set_tempo(bpm: float) -> str:
    """Set the sequencer tempo in beats per minute"""

def add_note(step: int, pitch: int, velocity: int = 100,
             duration: float = 1.0) -> str:
    """Add a note at the specified step"""

def remove_note(step: int, pitch: int) -> str:
    """Remove a note from the specified step"""

def set_pattern_length(steps: int) -> str:
    """Set the total length of the pattern"""

def clear_pattern() -> str:
    """Remove all notes from the pattern"""

def start_playback() -> str:
    """Begin playing the sequence"""

def stop_playback() -> str:
    """Stop playing the sequence"""
```

### Tool Call Workflow

1. User: "Create a simple bassline in A minor"
2. LLM analyzes request
3. LLM calls tools:
   - `set_tempo(120)`
   - `set_pattern_length(16)`
   - `add_note(0, 45, 100, 1.0)`  # A2
   - `add_note(4, 48, 80, 0.5)`   # C3
   - `add_note(8, 52, 100, 1.0)`  # E3
   - `add_note(12, 45, 90, 1.0)`  # A2
   - `start_playback()`
4. Sequencer updates internal state
5. Playback begins with updated pattern

## Thread Safety

Since the AI may update patterns while playback is active:
- Use threading locks for pattern modifications
- Implement double-buffering (optional): modifications go to a buffer, swap on pattern loop
- Ensure atomic updates for critical state

## Future Enhancements

### Audio Feedback Loop
- Capture audio output from DB-01
- Convert to format suitable for AI analysis
- Allow AI to "listen" and make refinements
- Research: Check latest Anthropic/OpenAI audio input capabilities

### Parameter Automation
- Modulation track for filter sweeps
- Per-step parameter changes
- LFO-style automation curves

### MCP Server Integration
- Convert tool interface to Model Context Protocol
- Allow external tools to control sequencer
- Enable integration with DAWs and other software

### Pattern Banks
- Store multiple patterns (DB-01 has 8 banks × 16 patterns)
- Chain patterns for song mode
- Pattern variations and fills
