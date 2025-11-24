import logging

import typer

from llmidi import config, devices as device_lib

log = logging.getLogger(__name__)

app = typer.Typer(
    name="devices",
    help="Tool for managing MIDI devices.",
    context_settings={"help_option_names": ["-h", "--help"]},
)

@app.command(name="list")
def list_devices():
    """List all available MIDI input and output devices."""
    output_ports, input_ports = device_lib.list_all_devices()

    # List MIDI output ports
    typer.echo("=== MIDI OUTPUT Devices ===")
    if not output_ports:
        typer.echo("No MIDI output ports found!")
    else:
        for i, port in enumerate(output_ports):
            typer.echo(f"  [{i}] {port}")

    typer.echo()

    # List MIDI input ports
    typer.echo("=== MIDI INPUT Devices ===")
    if not input_ports:
        typer.echo("No MIDI input ports found!")
    else:
        for i, port in enumerate(input_ports):
            typer.echo(f"  [{i}] {port}")


@app.command(name="use")
def use_device(port_index: int | None = typer.Argument(None, help="Port index to use")):
    """Select a MIDI output device to use for sending notes."""

    output_ports = device_lib.get_output_ports()

    if not output_ports:
        typer.echo("No MIDI output ports found!")
        raise typer.Exit(code=1)

    # If port_index is provided, use it directly
    if port_index is not None:
        try:
            selected_port, selected_name = device_lib.select_device(port_index)
        except ValueError as e:
            typer.echo(f"Error: {e}")
            raise typer.Exit(code=1)

    else:
        # Interactive selection: list all devices and prompt user
        typer.echo("=== Available MIDI OUTPUT Devices ===")
        for i, port in enumerate(output_ports):
            typer.echo(f"  [{i}] {port}")

        typer.echo()

        # Prompt for selection
        try:
            selected_port = typer.prompt(
                "Select device port index",
                type=int,
                default=0,
            )
        except (typer.Abort, EOFError):
            typer.echo("\nSelection cancelled")
            raise typer.Exit(code=1)

        try:
            selected_port, selected_name = device_lib.select_device(selected_port)
        except ValueError as e:
            typer.echo(f"Error: {e}")
            raise typer.Exit(code=1)

    typer.echo(f"\n✓ Selected device: [{selected_port}] {selected_name}")
    typer.echo(f"Configuration saved to: {config.get_config_file()}")
