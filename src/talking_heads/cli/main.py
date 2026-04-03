"""CLI interface for Talking Heads."""

from __future__ import annotations

import click

from talking_heads.analyzer.analyze import analyze_repo


@click.group()
def cli() -> None:
    """Talking Heads — Turn codebases into podcasts."""


@cli.command()
@click.option("--repo", required=True, help="Path to the git repository.")
@click.option("--prompt", required=True, help="Focus prompt describing what to cover.")
@click.option("--budget", default=80_000, help="Character budget for extracted context.")
def analyze(repo: str, prompt: str, budget: int) -> None:
    """Analyze a repository and show extracted context."""
    from talking_heads.config import AnalyzerConfig

    config = AnalyzerConfig(context_budget=budget)

    click.echo(f"Analyzing {repo}...")
    click.echo(f"Focus: {prompt}\n")

    result = analyze_repo(repo, prompt, config)

    click.echo(f"Files scanned: {result.file_count}")
    click.echo(f"Files included in context: {result.included_count}")
    click.echo(f"Context size: {result.total_chars:,} chars\n")
    click.echo("=== File Tree ===")
    click.echo(result.file_tree)
    click.echo("\n=== Extracted Context (first 2000 chars) ===")
    click.echo(result.context[:2000])
    if len(result.context) > 2000:
        click.echo(f"\n... ({result.total_chars - 2000:,} more chars)")


if __name__ == "__main__":
    cli()
