.PHONY: up down logs clean rebuild start-mcp register-tools start-all

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

clean:
	docker compose down -v
	docker rmi miniproject-open-webui 2>/dev/null || true

rebuild: clean up

start-mcp:
	python mcp_server.py

register-tools:
	python register_tools.py

start-all: up
	@echo "Starting MCP server in background..."
	@python mcp_server.py &
	@sleep 3
	@python register_tools.py
	@echo "Both services are now running!"
	@echo "Open WebUI: http://localhost:5000"
	@echo "MCP Server: http://localhost:5001"
	@echo "API Spec: http://localhost:5001/openapi.json"
