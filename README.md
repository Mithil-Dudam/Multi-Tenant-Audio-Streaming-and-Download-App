# High-Scale Asynchronous Telemetry Ingestion & Traffic Control Engine

A production-grade, highly optimized microservices backend built on an asynchronous, distributed architecture. This system orchestrates a decoupled **Producer-Consumer design pattern** to handle stateless user authentication, sub-millisecond data ingestion queues, and high-speed volumetric rate-limiting.

## 🏗️ Architecture & System Data Flow

The system architecture is engineered for maximal throughput, resource isolation, and fault tolerance under heavy write spikes:

1. **Volumetric Shield:** Incoming client traffic is instantly screened by a sub-millisecond per-IP rate limiter running on an in-memory Redis cache.
2. **Stateless Security Gate:** Authenticated requests pass through a cryptographic JSON Web Token (JWT) verification dependency executing optimized CPU math.
3. **Data Ingestion (The Producer):** The FastAPI application layer drops incoming telemetry vectors into an in-memory Redis list queue (RPUSH) in under 2ms, returning an HTTP 202 Accepted status code immediately to free up the client connection.
4. **Persistent Durability (The Consumer):** A dedicated, non-blocking background worker process runs in an isolated runtime loop. It maintains a sliding network connection (BLPOP with a 30-second window) to calmly extract metrics out of Redis memory and write them persistently into a PostgreSQL database cluster.

## 🛠️ Tech Stack & Systems Engine

* **Framework:** FastAPI (Python 3.12)
* **ASGI Engine:** Uvicorn running on the uvloop event loop for non-blocking I/O performance.
* **Cache & Message Broker:** Redis (In-Memory Data Structure Store, Alpine distribution).
* **Persistent Database:** PostgreSQL 16 Cluster.
* **Database Driver:** asyncpg (Direct PostgreSQL Binary Protocol Wrapper using explicit connection pooling).
* **Package Management:** uv (Astral) for ultra-fast deterministic builds.

## 📁 Repository Layout

* app/
  * routes/
    * analytics.py (Telemetry Ingestion & Aggregations)
    * users.py (Identity Administration & Authentication)
  * schemas/
    * analytics.py (Pydantic Telemetry Validation Matrix)
    * users.py (Pydantic User Authentication Structs)
  * Dockerfile (Container construction instructions)
  * main.py (Core application routing & database lifespan pooling)
  * utils.py (Cryptography context & security dependencies)
  * worker.py (Asynchronous Queue Consumer Background Worker)
* docker-compose.yml (Orchestration footprint for the 4-container grid)
* pyproject.toml (Project dependency metadata)
* uv.lock (Deterministic package freeze profile)

## 🔒 Security & Optimization Strategies

* **Parameter Isolation:** Pure SQL query execution via positional parameters ($1, $2) to completely neutralize SQL Injection vulnerabilities.
* **Resource Isolation:** The background worker handles heavy data mutations inside an independent container sandbox, protecting the core web server from OOMKilled (Out Of Memory) system crashes.
* **Connection Pooling:** The FastAPI app shares a pre-allocated connection pool (min_size=5, max_size=20) inside the application lifespan state, avoiding the heavy TCP handshake cost of traditional sequential database connections.

## 🚀 Local Infrastructure Deployment

Ensure you have Docker and Docker Compose installed natively on your system.

### 1. Configure the Environment Profile
Create a local environment secret matrix file named .env in the project root folder:

POSTGRES_USER=admin_scale
POSTGRES_PASSWORD=secure_vault_password
POSTGRES_DB=scale_telemetry_db
DATABASE_URL=postgresql://admin_scale:secure_vault_password@relational_db:5432/scale_telemetry_db
JWT_SECRET_KEY=your_generated_32_byte_cryptographic_hex_string
JWT_ALGORITHM=HS256

### 2. Orchestrate and Spin Up the Grid
Compile, cache layers, and launch the multi-service cluster automatically:

docker compose up --build

Docker Compose will automatically initialize, configure internal system paths, and bring up all four components simultaneously:
* web_app-1 listening on port 8000
* background_worker-1 executing processing loops
* cache_db-1 mapping standard ports
* relational_db-1 managing storage points

## 🧪 Real-Time Verification Matrix

To test the decoupled state under load, send a secure telemetry tracking ping from an authorized client terminal:

curl -X POST "http://127.0.0.1:8000/analytics/track" -H "Authorization: Bearer YOUR_VALID_JWT_TOKEN_STRING" -H "Content-Type: application/json" -d '{"event_type": "page_view", "page_path": "/dashboard", "metadata": "MacBook - Chrome"}'

### Stream Verification Logs
web_app-1            | INFO: 172.19.0.1:48992 - "POST /analytics/track HTTP/1.1" 202 Accepted
background_worker-1  | Worker persistently saved event: page_view