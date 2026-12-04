"""Unified CLI entrypoint for running the VaniPulse API server or LiveKit Agent Worker."""

from __future__ import annotations

import sys

import uvicorn
from livekit.agents import cli

from config.settings import ConfigurationError, get_settings
from src.livekit_manager import create_agent_server
from src.logging_config import configure_logging, get_logger

logger = get_logger("main")


def run_api() -> None:
    """Start the FastAPI control-plane server."""
    settings = get_settings()
    configure_logging(log_level=settings.log_level, json_logs=settings.is_production)
    logger.info(
        "starting_api_server",
        host=settings.backend_host,
        port=settings.backend_port,
        env=settings.app_env,
    )
    uvicorn.run(
        "src.api:app",
        host=settings.backend_host,
        port=settings.backend_port,
        log_level=settings.log_level.lower(),
        reload=False,
    )


def run_agent(agent_args: list[str] | None = None) -> None:
    """Start the LiveKit Voice Agent worker."""
    settings = get_settings()
    configure_logging(log_level=settings.log_level, json_logs=settings.is_production)
    try:
        settings.validate_required_credentials(require_voice_providers=True)
    except ConfigurationError as exc:
        logger.error("configuration_validation_failed", message=str(exc))
        print(f"\n[Configuration Error] {exc}\n", file=sys.stderr)
        raise SystemExit(1) from exc

    server = create_agent_server(settings)
    # Forward CLI subcommands (e.g., dev, start, console, download-files) to LiveKit Agents CLI
    sys.argv = [sys.argv[0], *(agent_args if agent_args is not None else ["start"])]
    cli.run_app(server)


def main() -> None:
    """Dispatch between API server mode and LiveKit agent worker mode."""
    args = sys.argv[1:]
    if not args or args[0] == "api":
        run_api()
        return

    if args[0] == "agent":
        run_agent(args[1:] or ["start"])
        return

    # Direct LiveKit CLI subcommand (dev, start, download-files, console)
    run_agent(args)


if __name__ == "__main__":
    main()
