"""
Script to create database tables
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.base import init_db
from app.core.logging import get_logger

logger = get_logger(__name__)


async def main():
    """Create all database tables"""
    try:
        logger.info("Creating database tables...")
        await init_db()
        logger.info("Database tables created successfully!")
    except Exception as e:
        logger.error(f"Failed to create tables: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
