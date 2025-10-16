# Voryn Backend

AI fiscal intelligence platform for developing nations, starting with African countries. Voryn helps governments uncover hidden or underreported revenue from corporations, especially in the oil, mining, and manufacturing sectors.

## Features

- **Data Ingestion**: Import and normalize trade, production, and tax data from multiple sources
- **Tax Gap Analysis**: Calculate expected vs reported taxes and identify anomalies
- **Company Management**: CRUD operations for companies and their fiscal data
- **Audit Reports**: Generate comprehensive reports for government audit purposes
- **RESTful API**: FastAPI-based API with automatic documentation
- **Background Processing**: Celery-based task queue for data processing
- **Authentication**: JWT-based authentication with role-based permissions
- **Monitoring**: Prometheus metrics and structured logging

## Tech Stack

- **Language**: Python 3.11
- **Framework**: FastAPI
- **Database**: PostgreSQL + SQLAlchemy + Alembic
- **Task Queue**: Celery + Redis
- **Authentication**: JWT with role-based permissions
- **Containerization**: Docker + docker-compose
- **Testing**: pytest
- **Documentation**: OpenAPI auto-docs

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)

### Using Docker Compose (Recommended)

1. **Clone and setup**:
   ```bash
   git clone <repository-url>
   cd VorynBackend
   cp env.example .env
   # Edit .env with your configuration
   ```

2. **Start services**:
   ```bash
   docker-compose up -d
   ```

3. **Run database migrations**:
   ```bash
   docker-compose exec api alembic upgrade head
   ```

4. **Seed with sample data**:
   ```bash
   docker-compose exec api python seed_data.py
   ```

5. **Access the API**:
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Flower (Celery monitoring): http://localhost:5555

### Local Development

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup database**:
   ```bash
   # Start PostgreSQL and Redis
   # Update .env with your database URLs
   ```

3. **Run migrations**:
   ```bash
   alembic upgrade head
   ```

4. **Seed data**:
   ```bash
   python seed_data.py
   ```

5. **Start services**:
   ```bash
   # Terminal 1: API server
   uvicorn app.main:app --reload
   
   # Terminal 2: Celery worker
   celery -A app.tasks.celery_app worker --loglevel=info
   
   # Terminal 3: Flower (optional)
   celery -A app.tasks.celery_app flower
   ```

## API Endpoints

### Authentication
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/register` - User registration
- `GET /api/v1/auth/me` - Get current user info

### Companies
- `GET /api/v1/companies/` - List companies (with filtering)
- `POST /api/v1/companies/` - Create company (admin only)
- `GET /api/v1/companies/{id}` - Get company details
- `PUT /api/v1/companies/{id}` - Update company (admin only)
- `DELETE /api/v1/companies/{id}` - Delete company (admin only)
- `GET /api/v1/companies/{id}/insights` - Get company insights

### Data Ingestion
- `POST /api/v1/companies/{id}/facts/trade` - Add trade data (admin only)
- `POST /api/v1/companies/{id}/facts/production` - Add production data (admin only)
- `POST /api/v1/companies/{id}/facts/tax` - Add tax data (admin only)

### Analysis
- `GET /api/v1/analysis/tax-gap` - Get tax gap analysis
- `GET /api/v1/analysis/tax-gap/summary` - Get tax gap summary
- `POST /api/v1/analysis/tax-gap/calculate` - Calculate tax gap (admin only)
- `POST /api/v1/analysis/tax-gap/recompute` - Recompute tax gaps (admin only)
- `GET /api/v1/analysis/tax-gap/anomalies` - Get tax gap anomalies
- `GET /api/v1/analysis/tax-gap/audit-report` - Generate audit report

### System
- `GET /health` - Health check
- `GET /metrics` - Prometheus metrics

## Default Credentials

After running the seed script:
- **Admin**: `admin` / `admin123`
- **Analyst**: `analyst` / `analyst123`

## Data Model

### Core Entities

- **Companies**: Corporate entities with sector classification
- **Countries**: Geographic regions with tax rate information
- **Trade Data**: Import/export values and volumes
- **Production Data**: Production volumes and values by sector
- **Tax Data**: Reported tax payments and revenue
- **Tax Rates**: Corporate tax rates by country and year
- **Tax Gaps**: Calculated differences between expected and reported taxes

### Key Relationships

- Companies belong to Countries
- Trade/Production/Tax data is linked to Companies and Years
- Tax Gaps are calculated from Trade/Production data and Tax Rates
- Users have role-based access (admin vs analyst)

## Tax Gap Calculation

The system calculates tax gaps using multiple methods:

1. **Trade-based**: Uses trade values with sector-specific profit margins
2. **Production-based**: Uses production values with sector-specific profit margins
3. **Averaged**: Combines multiple methods when available

Anomalies are flagged when the tax gap exceeds 20% of expected tax.

## Development

### Running Tests

```bash
pytest
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Code Quality

The project follows these practices:
- Type hints throughout
- Structured logging with context
- Comprehensive error handling
- Database transaction management
- Security best practices (JWT, password hashing)

## Production Deployment

### Environment Variables

Key configuration via environment variables:
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `SECRET_KEY`: JWT signing key (change in production)
- `LOG_LEVEL`: Logging level (INFO, DEBUG, etc.)

### Security Considerations

- Change default SECRET_KEY in production
- Use strong database passwords
- Configure CORS appropriately
- Enable HTTPS in production
- Regular security updates

### Monitoring

- Prometheus metrics at `/metrics`
- Structured JSON logging
- Health checks at `/health`
- Celery task monitoring via Flower

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

[Add your license here]

## Support

For questions or issues, please [create an issue](link-to-issues) or contact the development team.
