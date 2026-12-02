# SQL models and fields

A stored model is a SQLModel table. Input DTOs validate incoming data, and output schemas select its public fields.

## Entity shapes

| Entity | Built-in fields | Matching repository shape |
| --- | --- | --- |
| `Model` | Conversion tools only | `BackendRepo` |
| `IdModel` | `id` | `BackendIdRepo` |
| `TimedModel` | `created_at`, `updated_at` | `BackendTimedRepo` |
| `Record` | ID and timestamps | `BackendRecordRepo` |

Replace `Backend` with `PG`, `SQLite`, or the selected database name. `Versioned` separately provides `version_num`. Incrementing it and implementing optimistic concurrency are application responsibilities.

## Define a model in `domain/db.py`

```python
from papilio.infra.db.schema.fields import CharField, IntField, JSONField
from papilio.infra.db.models import IdModel


class Product(IdModel, table=True):
    __tablename__ = "products"

    sku: str = CharField(40, unique=True)
    title: str = CharField(200, index=True)
    quantity: int = IntField(default=0)
    attributes: dict = JSONField(default_factory=dict)
```

You can set the table name explicitly; otherwise Model derives it from the pluralized class name with a `tbl_` prefix. Use SQLAlchemy constraints and indexes in `__table_args__` for composite or specialized definitions.

## Choose a field helper

| Data | Helper |
| --- | --- |
| Identifier | `IDField` |
| Integer | `SmallIntField`, `IntField`, `BigIntField` |
| Boolean | `BoolField` |
| Approximate / exact decimal | `FloatField` / `NumericField` |
| Bounded / unbounded text | `CharField` / `TextField` |
| Date / time of day / timestamp | `DateField` / `TimeField` / `TimestampField` |
| JSON document | `JSONField` |
| Enum in text / native database enum | `EnumField` / `NativeEnumField` |
| Relationship key | `ForeignKeyField` |
| Computed column | `ComputedField` |

Pass options such as `nullable`, `unique`, `index`, `default`, `default_factory`, and `server_default` directly. `db_column` sets a different SQL column name. See the [field reference](../reference/models.md) for exact helper signatures and the lower-level escape hatch `sa_column_kwargs`.

Use `default_factory=list` or `dict` for independent mutable defaults. A Python default and SQL `server_default` have different jobs. `to_row()` includes explicitly supplied values by default; SQL/column defaults can supply omitted values.

Enum helpers store string member values and restore Python members when read.
For example, `Status.PENDING = "pending"` stores `"pending"`. Use
`EnumField(Status)` for a `VARCHAR` column and `NativeEnumField(Status)` to
select the database's native enum support. Length is inferred for text columns;
pass `length` to `EnumField` when the schema needs a wider column. Neither form
needs a callback. Existing databases using 1.x member-name storage require an
explicit [migration](../releases/2.0.0.md).

## Backend-specific fields

`PermutedBigIntField` in `papilio.infra.db.schema.postgresql` generates a
nonsequential BIGINT in any column. Choose primary_key/unique explicitly and
keep ordinary entities/repositories/outputs. See [PostgreSQL permuted fields](
permuted-fields.md) for the required extension, ranges and migration lifecycle.

PostgreSQL `JSONBField` and `ArrayField` live in `papilio.infra.db.dialects.postgresql`. Dialect tools express database-specific types and options; they are not automatically portable to SQLite or MySQL. Consult the [dialect reference](../reference/sql-tools.md) for array element types, index options and defaults.

## Serialization and partial updates

```python
product = Product(sku="BOOK", title="Notebook", quantity=2)
row = product.to_row()
full = product.to_dict()
patch = Product.patch(quantity=5)
changes = patch.to_changes()
assert changes == {"quantity": 5}
```

`patch()` deliberately creates an **unvalidated partial model**. Validate external input through a DTO first. `to_changes()` excludes the ID. An omitted field differs from an explicitly supplied `None`: the former is absent from the update, while the latter remains.

`from_dict`, `from_json` and `from_obj` validate their input. `carried` only decodes JSON. Database constraints remain necessary alongside input validation; concurrent requests can both pass an application-level precheck.
