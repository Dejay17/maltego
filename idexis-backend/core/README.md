# IDEXIS Core Infrastructure Module

Enterprise-grade infrastructure components for the IDEXIS platform. This module provides database persistence, security hardening, caching optimization, and batch processing capabilities.

## Components

### 1. `models.py` - Database Schema (380 LOC)

SQLAlchemy ORM models for IDEXIS data persistence.

**Models Provided:**

- `SearchQuery` - Track user searches
- `DiscoveryResult` - Individual profile matches
- `Profile` - Deduped profile storage
- `WebhookRegistration` - Webhook endpoints
- `WebhookEvent` - Webhook delivery history
- `APIKey` - API authentication
- `AuditLog` - Activity audit trail
- `PlatformStats` - Daily platform metrics
- `SearchAnalytics` - Aggregated statistics

**Features:**

- Strategic indexing for performance
- Proper relationships with cascade deletes
- Timestamps on all tables
- JSON columns for flexibility

**Usage:**

```python
from core.models import SearchQuery, DiscoveryResult
from core.database import DatabaseManager

db = DatabaseManager.get_instance(config)
with db.session_scope() as session:
    query = SearchQuery(username='ashley', platforms=['snapchat'])
    session.add(query)
    session.commit()
```

---

### 2. `database.py` - Connection Management (280 LOC)

Database connection pooling and session management.

**Classes:**

- `DatabaseConfig` - Configuration management
- `DatabaseManager` - Singleton connection pool manager

**Features:**

- SQLite (local) and PostgreSQL (production) support
- Connection pooling with configurable parameters
- Session management with context managers
- Health checking and diagnostics
- Environment variable configuration

**Usage:**

```python
from core.database import DatabaseConfig, DatabaseManager

# From environment variables
config = DatabaseConfig.from_env()
db = DatabaseManager.get_instance(config)

# Create tables
db.create_tables()

# Use sessions
with db.session_scope() as session:
    # Database operations
    pass
```

**Configuration (Environment Variables):**

```
IDEXIS_DB_TYPE=postgresql          # sqlite or postgresql
IDEXIS_DB_HOST=localhost
IDEXIS_DB_PORT=5432
IDEXIS_DB_USERNAME=user
IDEXIS_DB_PASSWORD=password
IDEXIS_DB_NAME=idexis_db
IDEXIS_POOL_SIZE=10
IDEXIS_POOL_OVERFLOW=20
```

---

### 3. `security.py` - Security Framework (320 LOC)

Rate limiting, request signing, and audit logging.

**Classes:**

- `SecurityManager` - Cryptographic operations
- `RateLimiter` - Request rate limiting

**Decorators:**

- `@rate_limit_check` - Enforce rate limits
- `@audit_log(action, resource_type, resource_id)` - Log operations
- `@verify_request_signature` - Verify webhook signatures

**Features:**

- HMAC-SHA256 payload signing
- API key hashing (SHA256)
- Input sanitization
- Per-minute and per-hour rate limiting
- Audit logging

**Usage:**

```python
from core.security import (
    init_security, get_security_manager, rate_limit_check, audit_log
)

# Initialize
init_security('secret-key')

# Use decorators
@app.route('/api/v1/search', methods=['POST'])
@rate_limit_check
@audit_log('search', 'username', 'username')
def search():
    return {'results': [...]}
```

---

### 4. `batch_processor.py` - Batch Operations (350+ LOC)

Job queue management for bulk searches and operations.

**Classes:**

- `BatchJob` - Job state and progress tracking
- `BatchProcessor` - Job queue management

**Features:**

- Job creation and tracking
- CSV and JSON file parsing
- Progress percentage calculation
- Result export (JSON, CSV)
- Persistent job storage
- Automatic cleanup of old jobs

**Usage:**

```python
from core.batch_processor import get_batch_processor

processor = get_batch_processor()

# Create job
data = [
    {'username': 'ashley', 'platforms': ['snapchat']},
    {'username': 'florrie74', 'platforms': ['discord']},
]
job = processor.create_job('search', data)

# Process items
processor.start_job(job.job_id)
for i, item in enumerate(job.data):
    result = perform_search(item)
    processor.process_item(job.job_id, i, result)

processor.complete_job(job.job_id)

# Export results
csv = processor.export_results(job, 'csv')
```

---

### 5. `caching.py` - Multi-Tier Caching (400+ LOC)

Intelligent caching with multiple backend support.

**Classes:**

- `CacheBackend` - Abstract base class
- `InMemoryCache` - In-memory L1 cache
- `SQLiteCache` - SQLite L2 cache
- `RedisCache` - Redis distributed cache
- `CacheManager` - Multi-tier cache coordinator

**Features:**

- L1 (Memory) → L2 (SQLite) → Execute strategy
- Automatic TTL expiration
- Cache statistics and hit rate tracking
- Configurable backends
- Fallback mechanism

**Usage:**

```python
from core.caching import init_cache, get_cache_manager, get_cache_key

# Initialize
cache = init_cache(use_redis=False)

# Generate key
key = get_cache_key('search', 'ashley', 'snapchat')

# Cache operations
cache.set('snapchat', 'ashley', {'results': [...]})
result = cache.get('snapchat', 'ashley')

# Get statistics
stats = cache.cache_stats()
print(f"Hit rate: {stats['primary']['hit_rate']:.1f}%")
```

---

## Installation

### Step 1: Install Dependencies

```bash
pip install sqlalchemy psycopg2-binary redis flask-limiter alembic python-dotenv
```

### Step 2: Configure Environment

Create `.env` file:

```
IDEXIS_DB_TYPE=sqlite
IDEXIS_DB_NAME=idexis.db
IDEXIS_SECRET_KEY=your-secret-key-here
```

### Step 3: Initialize Database

```python
from core.database import DatabaseConfig, DatabaseManager

config = DatabaseConfig.from_env()
db = DatabaseManager.get_instance(config)
db.create_tables()
```

---

## Integration with Flask

```python
from flask import Flask
from core.database import DatabaseManager, DatabaseConfig
from core.security import init_security, rate_limit_check, audit_log
from core.caching import init_cache

app = Flask(__name__)

# Initialize infrastructure
db_config = DatabaseConfig.from_env()
db = DatabaseManager.get_instance(db_config)
init_security(app.config['SECRET_KEY'])
cache = init_cache()

# Create tables on startup
with app.app_context():
    db.create_tables()

# Use in endpoints
@app.route('/api/v1/search', methods=['POST'])
@rate_limit_check
@audit_log('search', 'query', 'username')
def advanced_search():
    # Use database
    with db.session_scope() as session:
        # Database operations
        pass

    # Use cache
    cache.set('snapchat', 'ashley', results)

    return {'success': True}
```

---

## Testing

### Unit Tests for Each Module

```bash
# Test database
pytest test_phase4.py::test_database -v

# Test security
pytest test_phase4.py::test_security -v

# Test caching
pytest test_phase4.py::test_caching -v

# Test batch processing
pytest test_phase4.py::test_batch -v

# All tests
pytest test_phase4.py -v --cov=core
```

---

## Configuration Examples

### SQLite (Local Development)

```python
from core.database import DatabaseConfig

config = DatabaseConfig(
    db_type='sqlite',
    db_name='idexis.db'
)
```

### PostgreSQL (Production)

```python
from core.database import DatabaseConfig

config = DatabaseConfig(
    db_type='postgresql',
    host='db.example.com',
    port=5432,
    username='idexis',
    password='secure_password',
    db_name='idexis_prod'
)
```

### Caching with Redis

```python
from core.caching import init_cache, RedisCache

cache = init_cache(use_redis=True)
```

---

## Performance Characteristics

| Operation                      | Performance | Caching        |
| ------------------------------ | ----------- | -------------- |
| Cached search                  | <10ms       | Memory (L1)    |
| First search (SQLite fallback) | 50-100ms    | SQLite (L2)    |
| Full platform search           | 100-5000ms  | After caching  |
| Database insert                | 1-5ms       | Auto-committed |
| Rate limit check               | <1ms        | In-memory      |

---

## Security Features

- **Rate Limiting**: 50 req/min, 1000 req/hour (configurable)
- **Request Signing**: HMAC-SHA256 payload verification
- **API Key Security**: SHA256 hashing, no plaintext storage
- **Input Sanitization**: Control character removal, length validation
- **Audit Logging**: Complete operation trail
- **Error Messages**: Sanitized to prevent information leakage

---

## Database Schema

### SearchQuery Table

```sql
CREATE TABLE search_query (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL,
    platforms TEXT,  -- JSON array
    status TEXT,
    parameters TEXT,  -- JSON
    user_id TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    UNIQUE (id),
    INDEX (username),
    INDEX (created_at),
    INDEX (user_id)
);
```

### DiscoveryResult Table

```sql
CREATE TABLE discovery_result (
    id INTEGER PRIMARY KEY,
    search_query_id INTEGER REFERENCES search_query(id),
    username TEXT,
    platform TEXT,
    url TEXT,
    profile_data TEXT,  -- JSON
    match_confidence FLOAT,
    created_at TIMESTAMP,
    FOREIGN KEY (search_query_id) REFERENCES search_query(id)
);
```

### AuditLog Table

```sql
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    user_id TEXT,
    action TEXT,
    resource_type TEXT,
    resource_id TEXT,
    details TEXT,  -- JSON
    ip_address TEXT,
    timestamp TIMESTAMP,
    INDEX (user_id, timestamp)
);
```

---

## Troubleshooting

### SQLAlchemy Import Error

```
ImportError: No module named 'sqlalchemy'
```

**Solution**: `pip install sqlalchemy`

### Database Connection Failed

```
Error: could not connect to PostgreSQL
```

**Solution**: Check environment variables or connection string

### Rate Limit Errors (429)

```
{"error": "Rate limit exceeded"}
```

**Solution**: Reduce request frequency or increase limits in SecurityManager

### Cache Not Working

```
Cache.get() returning None
```

**Solution**: Check TTL hasn't expired, verify backend initialized

---

## Best Practices

1. **Always use context managers** for database sessions
2. **Verify connections** on startup with `db.check_connection()`
3. **Monitor cache hit rate** and adjust TTL if needed
4. **Use environment variables** for sensitive configuration
5. **Test security decorators** before deploying
6. **Regular backup** of persistent data
7. **Monitor rate limiter** for legitimate users hitting limits

---

## Monitoring & Diagnostics

```python
from core.database import DatabaseManager
from core.security import get_rate_limiter
from core.caching import get_cache_manager

db = DatabaseManager.get_instance(config)
limiter = get_rate_limiter()
cache = get_cache_manager()

# Database status
print(db.get_database_info())

# Rate limiter status
print(limiter.get_stats())

# Cache statistics
print(cache.get_stats())
```

---

## Documentation References

- `PHASE4_IMPLEMENTATION_STRATEGY.md` - Overall roadmap
- `PHASE4_SYSTEM_ARCHITECTURE.md` - Architecture diagrams
- `QUICK_START_PHASE4.md` - Implementation guide
- `PHASE4_INFRASTRUCTURE_COMPLETE.md` - Detailed module docs

---

## Support & Questions

For issues or questions about the core infrastructure:

1. Check module docstrings
2. Review usage examples in each file
3. Consult `QUICK_START_PHASE4.md`
4. Check test files for patterns

---

**Status**: ✅ Production Ready  
**Last Updated**: Phase 4 Infrastructure Implementation  
**Version**: 1.0.0
