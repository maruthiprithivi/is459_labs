# Quick Start Reference

> **Windows (PowerShell):** where a command says `curl`, type `curl.exe`. Plain `curl` is a different command in PowerShell.

One-page command reference for the blockchain data ingestion system.

## Initial Setup

```bash
# Clone repository
git clone https://github.com/maruthiprithivi/is459_labs.git
cd is459_labs/projects/blockchain-ingestion

# Start all services (macOS / Linux). Creates .env for you and builds the images the first time.
./scripts/start.sh

# Windows PowerShell instead:
# powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1

# Check everything works end to end (about 1 minute, optional)
./scripts/verify.sh          # Windows: .\scripts\verify.ps1

# Then open http://localhost:3001 in your browser
```

## Essential Commands

### Docker Operations

```bash
# Start all services (detached)
docker compose up -d

# Start and view logs
docker compose up

# Stop all services
docker compose down

# Restart specific service
docker compose restart collector

# View logs
docker compose logs -f collector  # Follow logs
docker compose logs --tail=100    # Last 100 lines

# Check status
docker compose ps

# Rebuild after code changes
docker compose build
docker compose up -d
```

### Data Collection

```bash
# Start collection (via dashboard)
# Go to http://localhost:3001 and click "Start Collection"

# OR via API
curl -X POST http://localhost:8000/start

# Stop collection
curl -X POST http://localhost:8000/stop

# Check status
curl http://localhost:8000/status
```

### Database Queries

```bash
# Connect to ClickHouse client
docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data

# Run single query
docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data --query "SELECT count() FROM bitcoin_blocks"

# Check the HTTP interface, then query from the command line
curl http://localhost:8123/ping   # prints Ok.
docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data --query "SELECT count() FROM bitcoin_blocks"
```

### Common Queries

```sql
-- Count records
SELECT count() FROM bitcoin_blocks;
SELECT count() FROM solana_transactions;

-- Latest blocks
SELECT * FROM bitcoin_blocks ORDER BY timestamp DESC LIMIT 10;
SELECT * FROM solana_blocks ORDER BY timestamp DESC LIMIT 10;

-- Aggregation
SELECT
    toStartOfHour(timestamp) AS hour,
    count() AS blocks,
    sum(transaction_count) AS transactions
FROM bitcoin_blocks
GROUP BY hour
ORDER BY hour DESC
LIMIT 24;

-- Data size
SELECT
    table,
    sum(rows) as rows,
    formatReadableSize(sum(bytes_on_disk)) as size
FROM system.parts
WHERE database = 'blockchain_data' AND active = 1
GROUP BY table;
```

## Key Endpoints

| Service | URL | Purpose |
|---------|-----|---------|
| Dashboard | http://localhost:3001 | Real-time monitoring UI |
| Collector API | http://localhost:8000 | Data collection API |
| Collector Docs | http://localhost:8000/docs | Auto-generated API docs |
| ClickHouse HTTP | http://localhost:8123 | Database HTTP interface |
| ClickHouse Client | Port 9000 | Native protocol (TCP) |

## API Response Examples

### Status Endpoint

```bash
curl http://localhost:8000/status
```

**Response:**
```json
{
  "is_running": true,
  "started_at": "2026-01-10T14:30:00Z",
  "stopped_at": null,
  "total_records": 15432,
  "total_size_bytes": 2147483648,
  "records_per_second": 12.45,
  "max_collection_time_minutes": 10,
  "max_data_size_gb": 5
}
```

**Field Descriptions:**
- `is_running`: Whether collection is currently active
- `started_at`: ISO8601 timestamp when collection started
- `stopped_at`: ISO8601 timestamp when collection stopped (null if running)
- `total_records`: Total count across all blockchain tables
- `total_size_bytes`: Compressed storage size in ClickHouse
- `records_per_second`: Average ingestion rate since collection started
- `max_collection_time_minutes`, `max_data_size_gb`: the safety limits from `.env`

The numbers above show the format only.

## Ports Reference

```
3001 → Dashboard (Next.js)
8000 → Collector API (FastAPI)
8123 → ClickHouse HTTP
9000 → ClickHouse Native (TCP)
```

## Quick Troubleshooting

```bash
# Problem: Port already in use
lsof -i :3001                  # Find the program. Windows: netstat -ano | findstr :3001
kill <PID>                     # Stop it. Windows: taskkill /PID <PID> /F

# Problem: Service won't start
docker compose logs <service-name>

# Problem: Out of memory
docker stats  # Check resource usage
# Increase Docker memory: Docker Desktop → Preferences → Resources

# Problem: Database won't start (this DELETES all collected data)
./scripts/cleanup.sh          # Windows: .\scripts\cleanup.ps1
./scripts/start.sh

# Problem: No data collecting
# 1. Check logs: docker compose logs collector
# 2. Verify status: curl http://localhost:8000/status
# 3. Start collection: Click "Start" in dashboard
```

## File Locations

```
projects/blockchain-ingestion/
├── README.md              # Main documentation
├── docker-compose.yml     # Service orchestration
├── .env                   # Your local config (copy from .env.example)
├── docs/
│   ├── EXERCISES.md       # Hands-on exercises
│   ├── GLOSSARY.md        # Terminology reference
│   ├── SAMPLE_QUERIES.md  # Query examples
│   ├── ARCHITECTURE.md    # Technical deep dive
│   └── TROUBLESHOOTING.md # Error solutions
├── collector/
│   ├── main.py            # FastAPI app
│   └── collectors/        # Bitcoin & Solana collectors
├── dashboard/
│   ├── app/page.tsx       # Main dashboard
│   └── app/api/           # API routes
└── data/
    └── clickhouse/        # Database files (auto-created)
```

## Environment Variables

Key variables in `.env`:

```bash
# Database
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=clickhouse_password
CLICKHOUSE_DB=blockchain_data

# Collection Settings
COLLECTION_INTERVAL_SECONDS=5
MAX_COLLECTION_TIME_MINUTES=10
MAX_DATA_SIZE_GB=5

# RPC Endpoints (optional - has defaults)
BITCOIN_RPC_URL=https://blockstream.info/api
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
```

## Development Workflow

```bash
# Make code changes
# ...

# Rebuild affected service
docker compose build collector  # or dashboard

# Restart to apply changes
docker compose up -d collector

# View logs
docker compose logs -f collector

# Test changes
curl http://localhost:8000/status
# Then open http://localhost:3001 in your browser
```

## Data Management

```bash
# View data size
du -sh data/clickhouse/

# Backup database
tar -czf clickhouse-backup-$(date +%Y%m%d).tar.gz data/clickhouse/

# Complete cleanup (DELETES all collected data)
./scripts/cleanup.sh

# Start fresh
docker compose up -d
```

## Testing Queries

```bash
# Use ClickHouse client
docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data

# Inside client (clickhouse-client>)
SHOW TABLES;                                    # List tables
DESCRIBE bitcoin_blocks;                        # Show schema
SELECT count() FROM bitcoin_blocks;             # Count records
SELECT * FROM bitcoin_blocks LIMIT 5;           # Preview data
\q                                             # Exit client
```

## Performance Monitoring

```bash
# Docker resource usage
docker stats

# Database queries
docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data --query "SELECT query, query_duration_ms, formatReadableSize(memory_usage) AS memory FROM system.query_log WHERE type = 'QueryFinish' ORDER BY event_time DESC LIMIT 10"

# Disk usage
docker compose exec clickhouse du -sh /var/lib/clickhouse/
```

## Useful Aliases

Add to your `~/.bashrc` or `~/.zshrc`:

```bash
# Navigation
alias bda='cd ~/path/to/is459_labs/projects/blockchain-ingestion'

# Docker shortcuts
alias dcup='docker compose up -d'
alias dcdown='docker compose down'
alias dclogs='docker compose logs -f'
alias dcps='docker compose ps'

# ClickHouse client
alias ch='docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data'

# Quick queries
alias btccount='docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data --query "SELECT count() FROM bitcoin_blocks"'
alias solcount='docker compose exec clickhouse clickhouse-client --password clickhouse_password --database blockchain_data --query "SELECT count() FROM solana_blocks"'
```

## Next Steps

1. Review [EXERCISES.md](EXERCISES.md) for hands-on practice
2. Explore [SAMPLE_QUERIES.md](SAMPLE_QUERIES.md) for query patterns
3. Read [ARCHITECTURE.md](ARCHITECTURE.md) for technical details
4. Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md) if issues arise

## Quick Links

- Main Documentation: [README.md](../README.md)
- Exercises: [EXERCISES.md](EXERCISES.md)
- Glossary: [GLOSSARY.md](GLOSSARY.md)
- Sample Queries: [SAMPLE_QUERIES.md](SAMPLE_QUERIES.md)
- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Troubleshooting: [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- Contributing: [CONTRIBUTING.md](../CONTRIBUTING.md)
