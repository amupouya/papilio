<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-db/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-db/main/assets/logo-light.webp" width="540" alt="Papilio DB">
  </picture>
  <h1>Papilio DB</h1>
  <p>ابزارهای تایپ‌دار دیتابیس رابطه‌ای با repository، session و امکانات بومی هر دیتابیس برای برنامه‌های ماژولار پایتون</p>
  <p>ساخته‌شده با <a href="https://www.sqlalchemy.org/">SQLAlchemy</a> و یکپارچه‌سازی اختیاری <a href="https://dishka.readthedocs.io/">Dishka</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-db/blob/main/CHANGELOG.md"><img alt="نسخهٔ مخزن 6.0.2" src="https://img.shields.io/badge/version-6.0.2-008E77"></a>
    <a href="https://pypi.org/project/papilio-db/"><img alt="نسخهٔ منتشرشده در PyPI" src="https://img.shields.io/pypi/v/papilio-db?color=008E77"></a>
    <a href="https://github.com/amupouya/papilio-db/actions/workflows/ci.yml"><img alt="وضعیت CI روی main" src="https://github.com/amupouya/papilio-db/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="کانال تلگرام Papilio" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-db/"><img alt="پایتون 3.13–3.14" src="https://img.shields.io/badge/Python-3.13%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-db/blob/main/LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-db/blob/main/docs/README.md">مستندات</a> ·
    <a href="https://github.com/amupouya/papilio-db/releases">انتشارها</a> ·
    <a href="https://github.com/amupouya/papilio-db/blob/main/CHANGELOG.md">تغییرات</a> ·
    <a href="https://github.com/amupouya/papilio-db/blob/main/README.md">English</a>
  </p>
</div>

مدل‌ها و repositoryها را در ماژول مربوط به هر قابلیت تعریف کنید. engine را در ورودی برنامه باز کنید و برای repositoryهایی که تراکنش مشترک دارند، همان سشن را پاس بدهید.

[مسیر یادگیری Papilio DB](https://github.com/amupouya/papilio-db/blob/main/docs/README.md) · [ساخت یک قابلیت با SQLAlchemy](https://github.com/amupouya/papilio-db/blob/main/docs/sqlalchemy.md) · [مدیریت تغییرات schema](https://github.com/amupouya/papilio-db/blob/main/docs/migrations.md)

## قابلیت‌های اصلی

| یکپارچه‌سازی | کاربرد |
| --- | --- |
| [**SQLite**](#اجرای-اولین-کوئری-با-sqlite) | مدل و رابطهٔ تایپ‌دار تعریف کنید، statementهای native را اجرا کنید و مدل را از عملیات نوشتن بگیرید. |
| [**PostgreSQL**](#ثبت-اولین-سفارش-با-postgresql) | تراکنش اتمیک بین repositoryها داشته باشید، upsert گروهی بزنید و از typeها و ابزارهای کوئری PostgreSQL استفاده کنید. |
| [**MySQL**][mysql] | از مدل‌های تایپ‌دار، ستون‌های مخصوص MySQL و ابزارهای `ON DUPLICATE KEY UPDATE` استفاده کنید. |
| [**MariaDB**][mariadb] | از همان API مربوط به repository همراه با statementهای native و upsert مخصوص MariaDB استفاده کنید. |
| [**SQL Server**][mssql] | با درایور غیرهمگام ODBC متصل شوید و از typeهای SQL Server و `OUTPUT` استفاده کنید. |
| [**Oracle**][oracle] | با درایور غیرهمگام thin متصل شوید و از typeهای Oracle و `RETURNING INTO` استفاده کنید. |
| [**Dishka**][extras] | engine و سشن دیتابیس را با scope مناسب به سرویس‌ها تزریق کنید. |

## اجرای اولین کوئری با SQLite

در محیط پایتون ۳.۱۳ یا ۳.۱۴، گزینهٔ SQLAlchemy و درایور SQLite را نصب کنید. این مثال دیتابیس را در حافظه باز می‌کند.

```bash
python -m pip install 'papilio-db[sqlalchemy]' aiosqlite
```

این مثال را با نام `local_orders.py` ذخیره کنید.

```python
from asyncio import run

from papilio_db.sqlalchemy import Engine
from papilio_db.sqlalchemy.dialects import sqlite
from papilio_db.sqlalchemy.orm import Mapped, Model, col


class Order(Model):
    __tablename__ = "orders"

    id: Mapped[int] = col.Int(primary_key=True)
    paid: Mapped[bool] = col.Bool()


class Orders(sqlite.IdRepo[Order]):
    pass


async def main() -> None:
    async with Engine("sqlite+aiosqlite://") as engine:
        async with engine.native.begin() as connection:
            await connection.run_sync(Model.metadata.create_all)

        async with engine.session_factory.begin() as db:
            orders = Orders(db)
            created = await orders.create(Order(paid=False))
            await orders.update_by_id(created.id, Order(paid=True))
            order = await orders.get_by_id(created.id)
            assert order is not None
            print(order.id, order.paid)


if __name__ == "__main__":
    run(main())
```

```console
$ python local_orders.py
1 True
```

[راهنمای سریع][quickstart] · [مدل و رابطهٔ تایپ‌دار][capabilities] · [یکپارچه‌سازی‌های اختیاری][extras]

## ثبت اولین سفارش با PostgreSQL

این مثال با repository مربوط به PostgreSQL، در یک تراکنش چند سفارش را upsert و یکی از آن‌ها را به‌روز می‌کند. گزینهٔ SQLAlchemy و درایور PostgreSQL را نصب کنید.

```bash
python -m pip install 'papilio-db[sqlalchemy]' asyncpg
```

PostgreSQL محلی را اجرا کنید و منتظر آماده‌شدنش بمانید. اگر نمونهٔ دیگری دارید، `PAPILIO_DB_URL` را روی URL درایور asyncpg آن تنظیم کنید.

```bash
docker run --rm -d --name papilio-db-postgres \
  -e POSTGRES_USER=papilio -e POSTGRES_PASSWORD=papilio -e POSTGRES_DB=papilio \
  -p 127.0.0.1:55432:5432 postgres:17-bookworm
```

این مثال را با نام `pg_orders.py` ذخیره کنید.

```python
from asyncio import run
from os import getenv

from papilio_db.sqlalchemy import Engine, transactions
from papilio_db.sqlalchemy.dialects import postgresql
from papilio_db.sqlalchemy.orm import Mapped, Model, col


class Order(Model):
    __tablename__ = "orders"

    id: Mapped[int] = col.Int(primary_key=True)
    paid: Mapped[bool] = col.Bool()


class Orders(postgresql.IdRepo[Order]):
    pass


async def main() -> None:
    url = getenv(
        "PAPILIO_DB_URL",
        "postgresql+asyncpg://papilio:papilio@127.0.0.1:55432/papilio",
    )
    async with Engine(url) as engine:
        async with engine.native.begin() as connection:
            await connection.run_sync(Model.metadata.create_all)

        async with engine.session() as db:
            orders = Orders(db)
            with transactions.use_session(db):
                async with transactions.atomic():
                    await orders.upsert_many(
                        [Order(id=42, paid=False), Order(id=43, paid=True)],
                        keys=[Order.id],
                        update=[Order.paid],
                    )
                    order = await orders.update_by_id(42, Order(paid=True))
                    assert order is not None
                    print(f"Order {order.id}: paid={order.paid}")


if __name__ == "__main__":
    run(main())
```

```console
$ python pg_orders.py
Order 42: paid=True
```

[تنظیم یکپارچه‌سازی][extras] · [سشن و تراکنش مشترک][capabilities]

## انتخاب دیتابیس

ابزارهای dialect برای [PostgreSQL][postgresql]، [SQLite][sqlite]، [MySQL][mysql]، [MariaDB][mariadb]، [SQL Server][mssql] و [Oracle][oracle] در دسترس‌اند. راهنمای هر دیتابیس نصب درایور، URL اتصال و [مثال مشترک repository][portable] را پوشش می‌دهد. [یکپارچه‌سازی‌های اختیاری][extras] · [قابلیت‌های دیتابیس][capabilities]

[Tortoise](https://github.com/amupouya/papilio-db/blob/main/docs/tortoise.md) و [یکپارچه‌سازی آزمایشی Oxyde](https://github.com/amupouya/papilio-db/blob/main/docs/oxyde.md) جداگانه قابل نصب‌اند.

## مجموعهٔ Papilio

| پروژه | کاربرد |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api/blob/main/README.fa.md) | ساخت API با FastAPI و Litestar، کنترلرها، اعتبارسنجی و پاسخ‌های استاندارد |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks/blob/main/README.fa.md) | تسک‌های پس‌زمینه، زمان‌بندی و مصرف رویدادها |
| [Papilio Tools](https://github.com/amupouya/papilio-tools/blob/main/README.fa.md) | خواندن و نوشتن فایل، تنظیمات، بومی‌سازی و کش |

[اطلاعیهٔ نسخه‌ها در تلگرام](https://t.me/papilio_framework)

## مجوز

Papilio DB با [مجوز MIT][license] منتشر می‌شود.

[تغییرات نسخه‌ها][changelog] · [مشارکت][contributing] · [گزارش مشکل][issues]

[quickstart]: https://github.com/amupouya/papilio-db/blob/main/docs/README.md
[extras]: https://github.com/amupouya/papilio-db/blob/main/docs/README.md#integrations-and-extras
[postgresql]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#postgresql
[sqlite]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#sqlite
[mysql]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#mysql
[mariadb]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#mariadb
[mssql]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#sql-server
[oracle]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#oracle
[portable]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#shared-repository-example
[capabilities]: https://github.com/amupouya/papilio-db/blob/main/CAPABILITIES.md
[changelog]: https://github.com/amupouya/papilio-db/blob/main/CHANGELOG.md
[contributing]: https://github.com/amupouya/papilio-db/blob/main/CONTRIBUTING.md
[issues]: https://github.com/amupouya/papilio-db/issues
[license]: https://github.com/amupouya/papilio-db/blob/main/LICENSE
