
# Open WebUI + Local Ollama

This project sets up Open WebUI to run in Docker, connecting to a local Ollama installation on Windows.

## What is this?

Open WebUI is a web interface for LLM models. This setup runs Open WebUI in a Docker container and connects it to Ollama running on the host machine via `host.docker.internal`.

## How to run

```bash
make up
```

This builds and starts the Open WebUI container. Access the UI at http://localhost:3000

### Other Makefile commands

| Command | Action |
|---------|--------|
| `make up` | Start the container (builds if needed) |
| `make down` | Stop the container |
| `make logs` | Follow container logs |
| `make clean` | Stop and remove container, volume, and image |
| `make rebuild` | Full clean and rebuild |

## Files

| File | Description |
|------|-------------|
| `Dockerfile` | Extends the official `ghcr.io/open-webui/open-webui:main` image with room for future customization |
| `docker-compose.yml` | Defines the `open-webui` service with port mapping, host gateway, volume, and environment variables |
| `Makefile` | Convenience shortcuts for Docker Compose commands |
| `CLAUDE.md` | This file |

## Configuration

- **Port:** `5000` (mapped to container port `8080`) - NOTE: Container shows as running on port 5000
- **Ollama URL:** `http://host.docker.internal:11434` (points to local Ollama)
- **Data volume:** Named volume `open-webui` mounted at `/app/backend/data`
- **Restart policy:** `always`

## Changelog

### 2026-04-10 - Initial Setup

Created the following files:
- `Dockerfile` - FROM ghcr.io/open-webui/open-webui:main (placeholder for customization)
- `docker-compose.yml` - Service definition with port 3000:8080, host.docker.internal gateway, data volume, OLLAMA_BASE_URL env var
- `Makefile` - Targets: up, down, logs, clean, rebuild
- `CLAUDE.md` - Project documentation and changelog

Changes made:
- Setup Docker containerization for Open WebUI
- Configured connection to local Ollama via host.docker.internal
- Added persistent data volume
- Added Makefile shortcuts for common operations

### 2026-04-23 - Email Automation Integration

Added email automation capabilities:
- `mcp_server.py` - Enhanced with email send and check inbox functions
- `register_tools.py` - Tool registration script for Open WebUI
- `config.py` - Configuration management with environment variables
- `.env` - Secure storage for email credentials
- `INTEGRATION.md` - Comprehensive integration documentation
- Updated `Makefile` with new targets: start-mcp, register-tools, start-all
- Added proper OpenAPI specifications for email tools
- Enhanced security with environment variable configuration
