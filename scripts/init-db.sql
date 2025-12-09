-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create database if not exists (handled by docker-compose)
-- This script runs after database creation

-- Verify pgvector is installed
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Create indexes that will be used by the application
-- (Tables will be created by Alembic migrations)
