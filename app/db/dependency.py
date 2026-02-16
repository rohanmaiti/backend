from app.db.database import async_session

async def get_database_session():
    async with async_session() as session:
        yield session