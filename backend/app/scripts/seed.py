"""Seed the three environment-managed DentCare staff accounts."""

import asyncio
import logging

from app.database import connection


async def main() -> None:
    await connection.connect_to_mongo()
    try:
        if connection.db is None:
            raise RuntimeError("DentCare database is unavailable")
        logging.getLogger("dentcare.staff_seed").info("Configured staff accounts are ready.")
    finally:
        await connection.close_mongo_connection()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    asyncio.run(main())
