# LLMIDI - AI-Powered MIDI Sequencer

An experimental MIDI sequencer that uses Large Language Models (LLMs) to generate and manipulate sequences through natural language descriptions. The AI can call functions to update sequencer settings and MIDI patterns, creating a conversational interface for music creation.

## Overview

LLMIDI bridges the gap between AI generation and real-time hardware performance by creating a Python-based sequencer that the AI can control through tool calling. Since AI cannot output notes in real-time, this sequencer acts as an intermediary layer that can be programmatically updated and then played back to hardware instruments.

## Hardware Setup

The current implementation is designed for:

- **Synth**: Erica Synths Bassline DB-01 (MIDI Channel 1)
- **Controller**: Ableton Push 3
- **Connection**: USB to MIDI cables

The DB-01 is configured to receive external MIDI clock from the Python sequencer. The sequencer sends both timing clock signals and note data.

## Architecture

### Sequencer Design

The sequencer is built in Python and optimized for AI tool calling rather than using the DB-01's internal sequencer. This approach provides:

- Full programmatic control over note patterns, timing, and parameters
- Easy updates via LLM function calls
- Simplified recording and audio capture workflows
- Independence from hardware sequencer limitations

### AI Integration

The system works by:

1. User provides a natural language description of the desired sequence
2. LLM interprets the request and calls sequencer control functions
3. Sequencer updates its internal state (notes, timing, parameters)
4. Sequence plays back to the connected hardware

Future enhancements may include:
- Audio feedback loop (AI listens to results and makes adjustments)
- MCP server implementation for broader integration
- Real-time parameter modulation

## Installation

Requires Python 3.13 or higher.

```bash
# Install using uv
uv sync

# Or using pip
pip install -e .
```

## Usage

```bash
# Test the CLI
llmidi test

# List available MIDI devices
llmidi devices list
```

## Project Status

This is an early-stage experimental project. Current focus areas:

- [ ] Core sequencer implementation with MIDI clock
- [ ] Note pattern data structures optimized for AI updates
- [ ] LLM tool calling interface
- [ ] Basic playback engine
- [ ] DB-01 parameter control
- [ ] Audio recording integration

## Documentation

- [Erica Synths Bassline DB-01 Manual](./BASSLINE.md)

## Development

```bash
# Run with debug logging
llmidi --debug <command>

# Linting
uv run ruff check

# Type checking
uv run mypy src
```

## Future Considerations

- **Audio Feedback**: Investigate audio input capabilities in AI SDKs to enable iterative refinement
- **MCP Server**: Convert sequencer controls to Model Context Protocol for broader integration
- **Multi-track**: Support for multiple instruments and MIDI channels
- **Real-time modulation**: Parameter changes during playback

## License

TBD

## Author

Ryan Gerstenkorn (me@ryanjarv.sh)
