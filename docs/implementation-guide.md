# Implementation Guide

## Overview

This guide provides a step-by-step roadmap for implementing LLMIDI, from basic MIDI output to a complete AI-controlled sequencer.

## Prerequisites

- Python 3.13+
- `python-rtmidi` library
- Erica Synths Bassline DB-01 connected via USB MIDI
- DB-01 configured for external MIDI clock and receiving on Channel 1

## Implementation Phases

### Phase 1: MIDI Foundation (Weeks 1-2)

**Goal:** Establish reliable MIDI communication and clock generation.

#### 1.1 Basic MIDI Output

**Tasks:**
- [ ] Implement MIDI device discovery and selection
- [ ] Create wrapper for `rtmidi.MidiOut`
- [ ] Test sending Note On/Off messages
- [ ] Verify DB-01 receives and plays notes

**Deliverables:**
```python
# midi_output.py
class MIDIOutput:
    def __init__(self, port_index: int):
        """Initialize MIDI output on specified port"""

    def send_note_on(self, channel: int, pitch: int, velocity: int):
        """Send Note On message"""

    def send_note_off(self, channel: int, pitch: int):
        """Send Note Off message"""

    def send_cc(self, channel: int, cc_number: int, value: int):
        """Send Control Change message"""
```

**Testing:**
```bash
llmidi test-midi --port 0 --note 45 --duration 1.0
# Should play A2 on DB-01 for 1 second
```

---

#### 1.2 MIDI Clock Implementation

**Tasks:**
- [ ] Implement precise clock generation at 24 PPQN
- [ ] Create timing thread with high-resolution timers
- [ ] Send Start/Stop/Continue messages
- [ ] Test clock synchronization with DB-01

**Deliverables:**
```python
# clock.py
class MIDIClock:
    def __init__(self, midi_out: MIDIOutput, bpm: float):
        """Initialize clock with specified tempo"""

    def start(self):
        """Start clock and send MIDI Start"""

    def stop(self):
        """Stop clock and send MIDI Stop"""

    def set_tempo(self, bpm: float):
        """Change tempo (can be called during playback)"""
```

**Testing:**
```bash
llmidi test-clock --bpm 120
# DB-01 internal sequencer should sync to external clock
```

**Validation:**
- Clock timing accuracy within ±1ms
- No drift over 100+ bars
- Tempo changes smooth and immediate

---

### Phase 2: Core Sequencer (Weeks 3-4)

**Goal:** Build step-based sequencer with pattern playback.

#### 2.1 Data Structures

**Tasks:**
- [ ] Implement `Note` dataclass with validation
- [ ] Implement `Pattern` dataclass with note management
- [ ] Implement `SequencerState` for playback tracking
- [ ] Add serialization (JSON) for patterns

**Deliverables:**
```python
# models.py
@dataclass(frozen=True)
class Note:
    step: int
    pitch: int
    velocity: int
    duration: float = 1.0
    accent: bool = False

@dataclass
class Pattern:
    notes: List[Note]
    length: int = 16
    tempo: float = 120.0
```

**Testing:**
```python
# Test creating patterns
pattern = Pattern(length=16, tempo=128)
pattern.add_note(Note(0, 45, 100))
assert pattern.count_notes() == 1

# Test serialization
save_pattern(pattern, "test.json")
loaded = load_pattern("test.json")
assert loaded == pattern
```

---

#### 2.2 Sequencer Engine

**Tasks:**
- [ ] Integrate clock with pattern playback
- [ ] Implement step advancement logic
- [ ] Handle note triggering at correct times
- [ ] Implement Note Off scheduling and execution
- [ ] Add thread-safety for concurrent pattern modifications

**Deliverables:**
```python
# sequencer.py
class Sequencer:
    def __init__(self, midi_out: MIDIOutput, pattern: Pattern):
        """Initialize sequencer with pattern"""

    def start(self):
        """Begin playback from start"""

    def stop(self):
        """Stop playback and silence all notes"""

    def pause(self):
        """Pause at current position"""

    def set_pattern(self, pattern: Pattern):
        """Update pattern (thread-safe)"""
```

**Testing:**
```bash
# Create test pattern and play
llmidi play-pattern test.json

# Should hear pattern playing on DB-01
```

**Validation:**
- Notes trigger on exact step boundaries
- Note durations accurate (use metronome to verify)
- Pattern loops seamlessly
- Can modify pattern during playback without glitches

---

### Phase 3: AI Tool Interface (Weeks 5-6)

**Goal:** Create function-based interface for AI control.

#### 3.1 Tool Functions Implementation

**Tasks:**
- [ ] Implement all transport control functions (start, stop, pause)
- [ ] Implement pattern editing functions (add, remove, modify notes)
- [ ] Implement pattern manipulation (shift, transpose, randomize)
- [ ] Implement synth parameter control (filter, envelope, etc.)
- [ ] Add comprehensive input validation and error messages
- [ ] Return descriptive success/error strings

**Deliverables:**
```python
# tools.py
class SequencerTools:
    def __init__(self, sequencer: Sequencer):
        self.sequencer = sequencer

    def start_playback(self) -> str:
        """Start the sequencer playing"""

    def add_note(self, step: int, pitch: int, velocity: int = 100,
                 duration: float = 1.0, accent: bool = False) -> str:
        """Add a note to the pattern"""

    def set_tempo(self, bpm: float) -> str:
        """Set the sequencer tempo"""

    # ... all other tool functions
```

**Testing:**
```python
# Test each tool function
tools = SequencerTools(sequencer)

result = tools.set_tempo(128)
assert result == "Tempo set to 128.0 BPM"

result = tools.add_note(0, 45, 120, accent=True)
assert result == "Added note A2 (pitch 45) at step 0"

result = tools.add_note(100, 45, 120)  # Out of range
assert "out of range" in result.lower()
```

---

#### 3.2 CLI Tool Integration

**Tasks:**
- [ ] Create interactive mode for tool calling
- [ ] Add command history and completion
- [ ] Implement real-time pattern display (optional)
- [ ] Add pattern saving/loading commands

**Deliverables:**
```bash
# Interactive mode
llmidi interactive

> set_tempo(130)
Tempo set to 130.0 BPM

> add_note(0, 45, 120, accent=True)
Added note A2 (pitch 45) at step 0

> start_playback()
Playback started

> stop_playback()
Playback stopped
```

---

### Phase 4: LLM Integration (Weeks 7-8)

**Goal:** Connect AI model to control the sequencer.

#### 4.1 Tool Schema Definition

**Tasks:**
- [ ] Define JSON schemas for all tool functions
- [ ] Map tool functions to LLM function calling format
- [ ] Test schema compatibility with target LLM (Claude, GPT-4, etc.)

**Deliverables:**
```python
# tool_schemas.py
TOOL_SCHEMAS = [
    {
        "name": "add_note",
        "description": "Add a note to the sequencer pattern",
        "parameters": {
            "type": "object",
            "properties": {
                "step": {
                    "type": "integer",
                    "description": "Which step to place the note (0-based)",
                },
                "pitch": {
                    "type": "integer",
                    "description": "MIDI note number (0-127)",
                },
                # ... more parameters
            },
            "required": ["step", "pitch"]
        }
    },
    # ... more tool schemas
]
```

---

#### 4.2 LLM Integration

**Tasks:**
- [ ] Choose LLM API (Anthropic Claude, OpenAI, etc.)
- [ ] Implement prompt template for music generation
- [ ] Create tool call execution loop
- [ ] Handle errors and retries
- [ ] Add conversation context management

**Deliverables:**
```python
# ai_controller.py
class AIController:
    def __init__(self, tools: SequencerTools, api_key: str):
        """Initialize AI controller with tool access"""

    async def process_request(self, user_prompt: str) -> str:
        """
        Process user request through LLM.

        Args:
            user_prompt: Natural language description of desired pattern

        Returns:
            Summary of actions taken
        """
```

**Testing:**
```bash
llmidi generate "Create a simple techno bassline in A minor at 128 BPM"

# AI should call appropriate tools to create the pattern
# Pattern should start playing automatically
```

---

#### 4.3 Prompt Engineering

**Tasks:**
- [ ] Design system prompt explaining sequencer capabilities
- [ ] Include musical context (scales, rhythms, genres)
- [ ] Add examples of tool usage patterns
- [ ] Test with various musical requests

**Example System Prompt:**
```
You are an expert music producer controlling a step sequencer for the Erica Synths
Bassline DB-01 synthesizer. You have access to tools for creating and manipulating
bassline patterns.

The sequencer uses 16th-note steps. A typical pattern is 16 steps (one bar at 4/4 time).

Musical guidelines:
- Basslines typically use notes in the 36-60 MIDI range (C2-C4)
- Accent important notes (usually on downbeats)
- Vary velocity for dynamics (80-120 is typical)
- Use shorter durations (0.25-0.5) for staccato, longer (1.0-2.0) for sustained

Available tools:
[Tool descriptions...]
```

---

### Phase 5: Synth Parameter Control (Week 9)

**Goal:** Enable AI to control DB-01 synthesis parameters.

#### 5.1 MIDI CC Mapping

**Tasks:**
- [ ] Identify DB-01 MIDI CC mappings from manual
- [ ] Implement CC sending functions
- [ ] Test each parameter's effect
- [ ] Document working CC mappings

**Research Required:**
- Test each CC number to verify DB-01 response
- Some parameters may not be MIDI-controllable
- Document any quirks or limitations

---

#### 5.2 Parameter Tools

**Tasks:**
- [ ] Implement filter control tools
- [ ] Implement envelope control tools
- [ ] Implement LFO control tools
- [ ] Add parameter presets (bass, lead, pad, etc.)

**Deliverables:**
```python
# In tools.py
def set_filter_cutoff(self, value: int) -> str:
    """Set filter cutoff (0-127)"""

def set_filter_resonance(self, value: int) -> str:
    """Set filter resonance (0-127)"""

def apply_preset(self, preset_name: str) -> str:
    """Apply parameter preset (e.g., 'acid', 'deep_bass', 'aggressive')"""
```

---

### Phase 6: Advanced Features (Weeks 10+)

Optional enhancements based on initial results.

#### 6.1 Pattern Banks

**Tasks:**
- [ ] Store multiple patterns in memory
- [ ] Implement pattern switching
- [ ] Chain patterns for song mode
- [ ] Sync pattern changes to bar boundaries

---

#### 6.2 Audio Feedback Loop

**Tasks:**
- [ ] Research audio input capabilities in AI APIs
- [ ] Implement audio capture from DB-01
- [ ] Convert audio to AI-compatible format
- [ ] Create iterative refinement loop (AI listens and adjusts)

**Note:** This is experimental and depends on AI API capabilities.

---

#### 6.3 MCP Server Implementation

**Tasks:**
- [ ] Convert tool interface to MCP protocol
- [ ] Implement server for external tool access
- [ ] Test with MCP-compatible clients
- [ ] Document MCP integration

---

## Development Guidelines

### Code Organization

```
src/
├── llmidi/
│   ├── __init__.py
│   ├── models.py          # Note, Pattern, SequencerState
│   ├── midi_output.py     # MIDI device wrapper
│   ├── clock.py           # MIDI clock generation
│   ├── sequencer.py       # Core sequencer engine
│   ├── tools.py           # AI tool functions
│   ├── ai_controller.py   # LLM integration
│   └── utils.py           # Helper functions
└── llmidi_cli/
    ├── __init__.py        # CLI app setup
    ├── commands.py        # CLI commands
    └── interactive.py     # Interactive mode
```

---

### Testing Strategy

**Unit Tests:**
- Data structure validation
- Note duration calculations
- Pattern manipulation functions
- Tool function input validation

**Integration Tests:**
- MIDI clock timing accuracy
- Pattern playback correctness
- Thread safety under concurrent modifications

**Hardware Tests:**
- Actual DB-01 response to MIDI messages
- Clock sync stability
- Parameter control via CC

**AI Tests:**
- Generate various musical styles
- Handle edge cases (invalid requests)
- Iterative refinement (modify existing patterns)

---

### Performance Targets

- **Clock Jitter:** < 1ms
- **Note Timing Accuracy:** < 2ms
- **Pattern Modification Latency:** < 50ms (while playing)
- **AI Response Time:** < 5 seconds for simple patterns
- **CPU Usage:** < 5% on modern hardware

---

### Error Handling

**Categories:**

1. **User Errors** (bad tool parameters)
   - Return clear error message
   - Suggest correction
   - Don't crash

2. **Hardware Errors** (MIDI device disconnected)
   - Detect and report
   - Attempt reconnection
   - Graceful degradation

3. **Timing Errors** (clock thread issues)
   - Log for debugging
   - Stop playback safely
   - Clean up resources

**Logging:**
```python
import logging

logger = logging.getLogger("llmidi")

# Use appropriate levels
logger.debug("Clock tick at step 4")
logger.info("Pattern loaded: test.json")
logger.warning("Pattern length adjusted to fit notes")
logger.error("MIDI device not found")
logger.critical("Clock thread crashed")
```

---

## Debugging Tools

### Timing Analysis

```python
# In clock.py
def _clock_loop(self):
    timing_errors = []
    next_tick = time.perf_counter()

    while self.running:
        actual_time = time.perf_counter()
        error = actual_time - next_tick
        timing_errors.append(error)

        # Log if timing is off
        if abs(error) > 0.001:  # 1ms threshold
            logger.warning(f"Clock timing error: {error*1000:.2f}ms")

        # ... rest of clock logic
```

---

### MIDI Monitor

```bash
# Add CLI command to monitor MIDI traffic
llmidi monitor --port 0

# Should show all messages sent:
# [0.000] Start (0xFA)
# [0.021] Clock (0xF8)
# [0.042] Clock (0xF8)
# [0.500] Note On: Ch 1, A2 (45), Vel 100
# ...
```

---

### Pattern Visualizer

```python
def visualize_pattern(pattern: Pattern) -> str:
    """
    Create ASCII visualization of pattern.

    Example:
        Step:  0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
        A2:    X  .  .  .  .  .  .  .  X  .  .  .  .  .  .  .
        C3:    .  .  .  .  X  .  .  .  .  .  .  .  .  .  .  .
        E3:    .  .  .  .  .  .  .  .  X  .  .  .  .  .  .  .
    """
    # Implementation...
```

---

## Milestones

### Milestone 1: Basic Playback
- [ ] Play hardcoded pattern on DB-01
- [ ] Verify timing accuracy
- [ ] Verify notes sound correct

### Milestone 2: Pattern Editing
- [ ] Load/save patterns from JSON
- [ ] Modify patterns via tool functions
- [ ] Hear changes immediately

### Milestone 3: AI Control
- [ ] AI generates simple patterns from prompts
- [ ] AI can modify existing patterns
- [ ] Error handling works correctly

### Milestone 4: Production Ready
- [ ] Comprehensive test coverage
- [ ] Documentation complete
- [ ] CLI polished and user-friendly
- [ ] Performance targets met

---

## Next Steps After MVP

1. **User Testing**
   - Get feedback from musicians
   - Identify usability issues
   - Refine prompts and tool interface

2. **Musical Expansion**
   - Add more pattern manipulation tools
   - Support multiple instruments/channels
   - Implement song structure (intro, verse, chorus)

3. **AI Refinement**
   - Fine-tune prompts for better results
   - Add musical knowledge to system prompt
   - Experiment with audio feedback loop

4. **Community**
   - Open source the project
   - Share example patterns
   - Create tutorial videos

---

This implementation guide provides a clear path from basic MIDI output to a fully functional AI-controlled sequencer. Follow the phases in order, validating each component before moving to the next.
