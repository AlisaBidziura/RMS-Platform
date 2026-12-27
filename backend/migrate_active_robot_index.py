
import asyncio

from sqlalchemy import text

from database import engine


INDEX_SQL = """
CREATE UNIQUE INDEX IF NOT EXISTS uq_tasks_active_robot
ON tasks ("robotId")
WHERE status IN (
    'Ожидает',
    'В работе',
    'Требует внимания'
)
"""


async def migrate():
    async with engine.begin() as connection:
        result = await connection.execute(
            text("""
                SELECT
                    "robotId",
                    COUNT(*) AS task_count,
                    GROUP_CONCAT(id) AS task_ids
                FROM tasks
                WHERE status IN (
                    'Ожидает',
                    'В работе',
                    'Требует внимания'
                )
                GROUP BY "robotId"
                HAVING COUNT(*) > 1
            """)
        )

        duplicates = result.fetchall()

        if duplicates:
            print(
                "Миграция остановлена: найдены роботы "
                "с несколькими активными задачами."
            )

            for row in duplicates:
                print(
                    f"Робот: {row.robotId}; "
                    f"Количество: {row.task_count}; "
                    f"Задачи: {row.task_ids}"
                )

            print(
                "Сначала необходимо согласовать, "
                "какую задачу оставить активной."
            )
            return

        await connection.execute(text(INDEX_SQL))

    print("Индекс uq_tasks_active_robot успешно создан.")


if __name__ == "__main__":
    asyncio.run(migrate())
