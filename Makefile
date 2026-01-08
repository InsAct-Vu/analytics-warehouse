.PHONY: setup start stop restart clean test ingest dbt-run dbt-test dbt-docs logs help

# Colors for output
GREEN  := \033[0;32m
YELLOW := \033[0;33m
NC     := \033[0m # No Color

help:
	@echo "$(GREEN)Analytics Warehouse - Available Commands$(NC)"
	@echo ""
	@echo "$(YELLOW)Setup & Lifecycle:$(NC)"
	@echo "  make setup          - Initial project setup (generate data, create .env)"
	@echo "  make start          - Start all services (Postgres, Airflow)"
	@echo "  make stop           - Stop all services"
	@echo "  make restart        - Restart all services"
	@echo "  make clean          - Stop services and remove volumes (WARNING: deletes data)"
	@echo ""
	@echo "$(YELLOW)Data Operations:$(NC)"
	@echo "  make ingest         - Run all ingestion scripts"
	@echo "  make dbt-run        - Execute all dbt models"
	@echo "  make dbt-test       - Run all dbt tests"
	@echo "  make dbt-docs       - Generate and serve dbt documentation"
	@echo ""
	@echo "$(YELLOW)Development:$(NC)"
	@echo "  make logs           - View logs from all services"
	@echo "  make test           - Run integration tests"
	@echo "  make db-shell       - Connect to Postgres database"
	@echo ""

setup:
	@echo "$(GREEN)Setting up Analytics Warehouse...$(NC)"
	@if [ ! -f .env ]; then cp .env.example .env; echo "Created .env file"; fi
	@echo "Generating mock data..."
	@python3 scripts/generate_mock_data.py
	@echo "$(GREEN)Setup complete!$(NC)"
	@echo "Run 'make start' to launch the services"

start:
	@echo "$(GREEN)Starting all services...$(NC)"
	@docker-compose up -d
	@echo ""
	@echo "$(GREEN)Services are starting up. Please wait 30-60 seconds for initialization.$(NC)"
	@echo ""
	@echo "Available services:"
	@echo "  - PostgreSQL:   localhost:5432"
	@echo "  - Airflow UI:   http://localhost:8080 (admin/admin)"
	@echo ""
	@echo "Check status with: make logs"

stop:
	@echo "$(YELLOW)Stopping all services...$(NC)"
	@docker-compose down

restart: stop start

clean:
	@echo "$(YELLOW)WARNING: This will delete all data and volumes!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker-compose down -v; \
		rm -rf data/*/*.csv; \
		echo "$(GREEN)Cleanup complete$(NC)"; \
	fi

logs:
	@docker-compose logs -f

ingest:
	@echo "$(GREEN)Running ingestion scripts...$(NC)"
	@docker exec airflow_webserver python /opt/ingestion/crm_ingest.py
	@docker exec airflow_webserver python /opt/ingestion/property_ingest.py
	@docker exec airflow_webserver python /opt/ingestion/marketing_ingest.py
	@docker exec airflow_webserver python /opt/ingestion/finance_ingest.py
	@echo "$(GREEN)Ingestion complete$(NC)"

dbt-run:
	@echo "$(GREEN)Running dbt models...$(NC)"
	@docker exec airflow_webserver bash -c "cd /opt/dbt && dbt run --profiles-dir ."
	@echo "$(GREEN)dbt run complete$(NC)"

dbt-test:
	@echo "$(GREEN)Running dbt tests...$(NC)"
	@docker exec airflow_webserver bash -c "cd /opt/dbt && dbt test --profiles-dir ."
	@echo "$(GREEN)dbt test complete$(NC)"

dbt-docs:
	@echo "$(GREEN)Generating dbt documentation...$(NC)"
	@docker exec airflow_webserver bash -c "cd /opt/dbt && dbt docs generate --profiles-dir ."
	@echo "$(GREEN)Documentation generated$(NC)"
	@echo "To view: docker exec -d airflow_webserver bash -c 'cd /opt/dbt && dbt docs serve --port 8081'"

test:
	@echo "$(GREEN)Running integration tests...$(NC)"
	@python3 -m pytest tests/ -v

db-shell:
	@docker exec -it analytics_postgres psql -U analytics_user -d analytics_warehouse

# Development helpers
dbt-deps:
	@docker exec airflow_webserver bash -c "cd /opt/dbt && dbt deps --profiles-dir ."

dbt-compile:
	@docker exec airflow_webserver bash -c "cd /opt/dbt && dbt compile --profiles-dir ."

dbt-source-freshness:
	@docker exec airflow_webserver bash -c "cd /opt/dbt && dbt source freshness --profiles-dir ."

reset-db:
	@echo "$(YELLOW)Resetting database...$(NC)"
	@docker exec analytics_postgres psql -U analytics_user -d analytics_warehouse -c "DROP SCHEMA IF EXISTS raw CASCADE; DROP SCHEMA IF EXISTS staging CASCADE; DROP SCHEMA IF EXISTS marts CASCADE; DROP SCHEMA IF EXISTS snapshots CASCADE;"
	@docker exec analytics_postgres psql -U analytics_user -d analytics_warehouse -f /docker-entrypoint-initdb.d/01_create_schemas.sql
	@echo "$(GREEN)Database reset complete$(NC)"
