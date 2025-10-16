#!/bin/bash

# Voryn Backend Startup Script

echo "🚀 Starting Voryn Backend..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Copying from env.example..."
    cp env.example .env
    echo "📝 Please edit .env with your configuration before running again."
    exit 1
fi

# Start services with docker-compose
echo "🐳 Starting Docker services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Run database migrations
echo "🗄️  Running database migrations..."
docker-compose exec -T api alembic upgrade head

# Seed database with sample data
echo "🌱 Seeding database with sample data..."
docker-compose exec -T api python seed_data.py

echo "✅ Voryn Backend is ready!"
echo ""
echo "📊 API Documentation: http://localhost:8000/docs"
echo "🔍 Flower (Celery): http://localhost:5555"
echo "📈 Metrics: http://localhost:8000/metrics"
echo ""
echo "👤 Default credentials:"
echo "   Admin: admin / admin123"
echo "   Analyst: analyst / analyst123"
echo ""
echo "🛑 To stop services: docker-compose down"
