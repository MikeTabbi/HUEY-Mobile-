"""
Async SQLAlchemy engine and session factory.
All database access goes through the async session.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

# Create the async engine
# echo=True logs SQL queries in development (disable in production)
engine = create_async_engine(
    settings.database_url,
    echo=settings.is_development,
    pool_size=20,          # Max connections in the pool
    max_overflow=10,       # Extra connections allowed beyond pool_size
    pool_pre_ping=True,    # Verify connections are alive before using them
)

# Session factory — creates new sessions for each request
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Don't expire objects after commit (avoids lazy load issues)
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides a database session.
    Usage: db: AsyncSession = Depends(get_db)
    
    The session is automatically closed when the request ends.
    """
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
