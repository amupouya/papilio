from typing import Protocol, cast
from uuid import uuid4

from anyio import run

from papilio_db.tortoise import transactions
from papilio_db.tortoise.context import open_context
from papilio_db.tortoise.context._native import SQLClient
from papilio_db.tortoise.dialects import mariadb, mysql, postgresql, sqlite
from papilio_db.tortoise.dialects._native import QueryBuilder, Table
from papilio_db.tortoise.orm import Model, col
from papilio_db.tortoise.repos import execute_pypika

TABLE = f"td_{uuid4().hex[:8]}"


class Entry(Model):
    number = col.Char(24, primary_key=True)
    amount = col.Int[int]()

    class Meta(Model.Meta):
        table = TABLE


class _Updates(Protocol):
    def update(self, table: Table) -> QueryBuilder: ...


def test_native_dialect_statements(tortoise_backend: tuple[str, str]) -> None:
    dialect, url = tortoise_backend

    async def exercise() -> None:
        async with open_context(db_url=url, modules={"shop": [__name__]}) as ctx:
            await ctx.generate_schemas()
            client = ctx.db()
            table = Entry.get_table()
            try:
                async with transactions.atomic() as db:
                    query = db.query_class
                    insert = query.into(table).columns(table.number, table.amount)
                    if dialect == "mariadb":
                        await mariadb.upsert(db, insert.insert("A", 10), table.amount)
                        await mariadb.upsert(db, insert.insert("A", 20), table.amount)
                    elif dialect == "mysql":
                        for amount in (10, 20):
                            stmt = mysql.upsert(
                                insert.insert("A", amount), table.amount
                            )
                            await execute_pypika(stmt, using_db=db)
                    elif dialect in {"sqlite", "postgresql"}:
                        execute = (
                            postgresql.returning
                            if dialect == "postgresql"
                            else sqlite.returning
                        )
                        rows = await execute(db, insert.insert("A", 10), table.amount)
                        assert rows == [{"amount": 10}]
                        update = (
                            cast(_Updates, query).update(table).set(table.amount, 20)
                        )
                        update = update.where(table.number == "A")
                        rows = await execute(db, update, table.amount)
                        assert rows == [{"amount": 20}]
                    elif dialect == "mssql":
                        sql = (
                            f"INSERT INTO [{TABLE}] ([number], [amount]) "
                            "OUTPUT INSERTED.[amount] VALUES (?, ?)"
                        )
                        client_queries = cast(SQLClient[object], db)
                        rows = await client_queries.execute_query_dict(sql, ["A", 20])
                        assert rows == [{"amount": 20}]
                    else:
                        sql = (
                            f'MERGE INTO "{TABLE}" target '
                            'USING (SELECT ? AS "number", ? AS "amount" FROM DUAL) src '
                            'ON (target."number" = src."number") '
                            "WHEN MATCHED THEN UPDATE "
                            'SET target."amount" = src."amount" '
                            'WHEN NOT MATCHED THEN INSERT ("number", "amount") '
                            'VALUES (src."number", src."amount")'
                        )
                        client_queries = cast(SQLClient[object], db)
                        await client_queries.execute_query(sql, ["A", 10])
                        await client_queries.execute_query(sql, ["A", 20])
                    saved = await Entry.get(number="A")
                    assert saved.amount == 20
            finally:
                quote = "`" if dialect in {"mysql", "mariadb"} else '"'
                await client.execute_script(f"DROP TABLE {quote}{TABLE}{quote}")

    run(exercise)
