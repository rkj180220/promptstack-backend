# PromptStack Backend

FastAPI backend with PostgreSQL database and Prisma ORM for the PromptStack prompt library system.

## How to Run

### Using Docker Compose (Recommended)

```bash
# Build and run (PostgreSQL + API)
docker compose up --build -d

# Check status
docker compose ps

# View logs
docker compose logs api
docker compose logs db

# Stop all services
docker compose down
```

### Services

- **API**: http://localhost:8000 (FastAPI backend)
- **Database**: localhost:5432 (PostgreSQL)
- **API Docs**: http://localhost:8000/docs (Swagger UI)

### Database Access

```bash
# Connect to PostgreSQL
docker exec -it promptstack-poc-backend-db-1 psql -U promptstack -d promptstack

# Or using local psql client
psql -h localhost -p 5432 -U promptstack -d promptstack
```

### Reset Database

```bash
# Stop and remove volumes
docker compose down -v

# Start fresh
docker compose up --build -d
```

## Configuration

Environment variables in `docker-compose.yml`:
- `DATABASE_URL`: PostgreSQL connection string
- `API_ALLOW_DEV_HEADERS`: Enable dev mode authentication
- `API_API_CORS_ORIGINS`: Frontend URL for CORS

## Tech Stack

- FastAPI + Uvicorn
- PostgreSQL 16
- Prisma ORM
- Pydantic v2
- Docker + Docker Compose
