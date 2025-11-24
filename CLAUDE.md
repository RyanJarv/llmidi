# LLMIDI Architecture Guidelines

## Code Organization

### Module Structure

The project follows a clear separation between business logic and CLI interface:

- **`./src/llmidi/`** - Core business logic and functionality
  - Contains all the actual implementation code
  - Pure Python functions and classes
  - No direct CLI dependencies (typer commands, echo, etc.)
  - Reusable across different interfaces (CLI, API, tests, etc.)

- **`./src/llmidi_cli/`** - CLI interface layer
  - Thin wrapper around `llmidi` module functionality
  - Contains Typer command definitions and CLI-specific logic
  - Handles user interaction (prompts, output formatting, error display)
  - Should primarily call functions from `llmidi` module

### Guidelines

1. **Implement logic in `llmidi`**: All core functionality, algorithms, and business logic must be implemented in the `llmidi` module.

2. **Keep CLI thin**: The `llmidi_cli` module should only:
   - Define Typer commands and parse arguments
   - Format output for the terminal
   - Handle user prompts and interaction
   - Call functions from `llmidi` module

3. **Avoid duplication**: Don't implement the same functionality in both modules. If CLI needs something, add it to `llmidi` and call it.

4. **Enable reusability**: By keeping logic in `llmidi`, the same functionality can be used by tests, future APIs, or other interfaces without depending on the CLI.

### Example

**Bad:**
```python
# src/llmidi_cli/devices.py
@app.command()
def list_devices():
    midiout = rtmidi.MidiOut()
    ports = midiout.get_ports()
    for i, port in enumerate(ports):
        typer.echo(f"[{i}] {port}")
```

**Good:**
```python
# src/llmidi/devices.py
def get_output_ports() -> list[str]:
    """Get list of available MIDI output ports."""
    midiout = rtmidi.MidiOut()
    return midiout.get_ports()

# src/llmidi_cli/devices.py
@app.command()
def list_devices():
    ports = device_lib.get_output_ports()
    for i, port in enumerate(ports):
        typer.echo(f"[{i}] {port}")
```
