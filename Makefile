.PHONY: up down logs clean rebuild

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
