"""CLI for L8 Bench."""

import click
import json
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from . import __version__
from .benchmark import Benchmark
from .client import GranvilleClient

console = Console()


@click.group()
@click.version_option(version=__version__)
def main():
    """L8 Bench - Benchmark tool for L8 OS."""
    pass


@main.command()
@click.option("--requests", "-n", default=100, help="Number of requests to send")
@click.option("--concurrency", "-c", default=1, help="Number of concurrent requests")
@click.option("--socket", "-s", default="/tmp/granville.sock", help="Granville socket path")
@click.option("--prompt", "-p", default="What is 2+2?", help="Prompt to send")
@click.option("--max-tokens", "-t", default=64, help="Max tokens per response")
@click.option("--format", "-f", type=click.Choice(["table", "json", "csv"]), default="table")
def run(requests, concurrency, socket, prompt, max_tokens, format):
    """Run benchmark against Granville."""
    console.print(f"[bold blue]L8 Bench v{__version__}[/bold blue]")
    console.print(f"Target: {socket}")
    console.print(f"Requests: {requests} | Concurrency: {concurrency}")
    console.print()

    # Check connection
    client = GranvilleClient(socket)
    if not client.ping():
        console.print(f"[red]Error: Cannot connect to Granville at {socket}[/red]")
        raise SystemExit(1)

    bench = Benchmark(
        socket_path=socket,
        prompt=prompt,
        max_tokens=max_tokens,
    )

    # Run with progress bar
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("Running benchmark...", total=requests)

        def on_progress(completed, total):
            progress.update(task, completed=completed)

        result = bench.run(
            requests=requests,
            concurrency=concurrency,
            progress_callback=on_progress,
        )

    console.print()

    if format == "json":
        output = {
            "total_requests": result.total_requests,
            "successful_requests": result.successful_requests,
            "failed_requests": result.failed_requests,
            "total_time_s": round(result.total_time_s, 2),
            "decisions_per_sec": round(result.decisions_per_sec, 2),
            "latency": {
                "p50_ms": round(result.p50_ms, 1),
                "p95_ms": round(result.p95_ms, 1),
                "p99_ms": round(result.p99_ms, 1),
                "avg_ms": round(result.avg_ms, 1),
                "min_ms": round(result.min_ms, 1),
                "max_ms": round(result.max_ms, 1),
            },
        }
        print(json.dumps(output, indent=2))

    elif format == "csv":
        print("metric,value")
        print(f"total_requests,{result.total_requests}")
        print(f"successful_requests,{result.successful_requests}")
        print(f"failed_requests,{result.failed_requests}")
        print(f"total_time_s,{result.total_time_s:.2f}")
        print(f"decisions_per_sec,{result.decisions_per_sec:.2f}")
        print(f"p50_ms,{result.p50_ms:.1f}")
        print(f"p95_ms,{result.p95_ms:.1f}")
        print(f"p99_ms,{result.p99_ms:.1f}")

    else:
        # Table format
        console.print("[bold green]Results[/bold green]")
        console.print()

        table = Table(show_header=False, box=None)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="white")

        table.add_row("Total time", f"{result.total_time_s:.2f}s")
        table.add_row("Decisions/sec", f"[bold]{result.decisions_per_sec:.1f}[/bold]")
        table.add_row("", "")
        table.add_row("Successful", f"{result.successful_requests}")
        table.add_row("Failed", f"{result.failed_requests}")
        table.add_row("", "")
        table.add_row("Latency p50", f"{result.p50_ms:.1f}ms")
        table.add_row("Latency p95", f"{result.p95_ms:.1f}ms")
        table.add_row("Latency p99", f"{result.p99_ms:.1f}ms")
        table.add_row("Latency avg", f"{result.avg_ms:.1f}ms")
        table.add_row("Latency min", f"{result.min_ms:.1f}ms")
        table.add_row("Latency max", f"{result.max_ms:.1f}ms")

        console.print(table)


@main.command()
@click.option("--socket", "-s", default="/tmp/granville.sock", help="Granville socket path")
def ping(socket):
    """Check if Granville is running."""
    client = GranvilleClient(socket)
    if client.ping():
        console.print(f"[green]Granville is running at {socket}[/green]")
    else:
        console.print(f"[red]Cannot connect to Granville at {socket}[/red]")
        raise SystemExit(1)


@main.command()
@click.option("--socket", "-s", default="/tmp/granville.sock", help="Granville socket path")
@click.option("--max-tokens", "-t", default=64, help="Max tokens per response")
@click.argument("prompt")
def prompt(socket, max_tokens, prompt):
    """Send a single prompt and display the response."""
    client = GranvilleClient(socket)

    if not client.ping():
        console.print(f"[red]Error: Cannot connect to Granville at {socket}[/red]")
        raise SystemExit(1)

    console.print(f"[dim]Sending prompt...[/dim]")

    try:
        response = client.send(text=prompt, max_tokens=max_tokens)
        console.print()
        console.print(f"[bold]Response:[/bold] {response.text}")
        console.print(f"[dim]Latency: {response.latency_ms:.1f}ms[/dim]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
