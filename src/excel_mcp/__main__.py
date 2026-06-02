import asyncio
import logging
import sys

import typer

from .server import run_sse, run_stdio, run_streamable_http

logger = logging.getLogger("excel-mcp")

app = typer.Typer(help="Excel MCP Server")

@app.command()
def sse():
    """Start Excel MCP Server in SSE mode"""
    try:
        run_sse()
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
    except Exception as e:
        logger.exception(f"Error: {e}")
    finally:
        logger.info("Service stopped.")

@app.command()
def streamable_http():
    """Start Excel MCP Server in streamable HTTP mode"""
    try:
        run_streamable_http()
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
    except Exception as e:
        logger.exception(f"Error: {e}")
    finally:
        logger.info("Service stopped.")

@app.command()
def stdio():
    """Start Excel MCP Server in stdio mode"""
    try:
        run_stdio()
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    except Exception as e:
        logger.exception(f"Error: {e}")
    finally:
        logger.info("Service stopped.")

if __name__ == "__main__":
    app() 