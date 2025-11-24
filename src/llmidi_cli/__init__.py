import logging
import sys

import typer

from llmidi import test as test_lib
from llmidi_cli import devices

def setup(
    debug: bool = typer.Option(False, "--debug", help="Enable debug logging."),
):
    log_level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=log_level,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    log.debug(f"Logging level set to {logging.getLevelName(log.getEffectiveLevel())}")


app = typer.Typer(
    name="llmidi",
    help="CLI tool for LLM-based MIDI sequencing.",
    callback=setup,
    # By default, only `--help` is supported, so we add `-h` as well.
    context_settings={"help_option_names": ["-h", "--help"]},
    # Disable pretty exceptions because it tends to break traceback links in editors.
    pretty_exceptions_enable=False,
)

log = logging.getLogger(__name__)


app.add_typer(devices.app, help="List available MIDI input and output devices.")


@app.command(name="test")
def test(
    channel: int = typer.Option(1, "--channel", "-c", help="MIDI channel (1-16)"),
):
    """Send a test sequence of MIDI notes to verify the connection is working."""

    # Convert channel from 1-16 to 0-15
    channel_index = channel - 1

    if not 0 <= channel_index <= 15:
        typer.echo("Error: Channel must be between 1 and 16")
        raise typer.Exit(code=1)

    try:
        messages = test_lib.test_with_saved_device(channel_index)

        for message in messages:
            typer.echo(message)

        typer.echo("\n✓ Test sequence completed successfully!")

    except ValueError as e:
        typer.echo(f"Error: {e}")
        raise typer.Exit(code=1)
