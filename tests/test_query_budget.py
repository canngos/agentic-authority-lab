"""Large accepted inputs must not turn each reference into another database trip."""
import psycopg

from conftest import write


def test_full_size_draft_uses_a_bounded_number_of_queries(factory, monkeypatch, record_property):
    client, db = factory()
    product_ids = [f"P-BATCH-{index}" for index in range(100)]
    with db.transaction() as connection:
        with connection.cursor() as cursor:
            cursor.executemany("INSERT INTO products VALUES(%s,'T-A','SPEC-S',100,1,'Batch test')", [(product_id,) for product_id in product_ids])
            cursor.executemany("INSERT INTO inventory VALUES(%s,1)", [(product_id,) for product_id in product_ids])
    query_count = 0
    execute = psycopg.Connection.execute

    def counted(connection, *args, **kwargs):
        nonlocal query_count
        query_count += 1
        return execute(connection, *args, **kwargs)

    monkeypatch.setattr(psycopg.Connection, "execute", counted)
    result = write(client, "POST", "/v1/orders/O-A/drafts", {
        "delivery_location_id": "LOC-A",
        "lines": [{"requirement_id": "R-1", "product_id": product_id, "quantity": 1} for product_id in product_ids],
    })
    assert result.status_code == 201
    assert len(result.json()["data"]["lines"]) == 100
    assert result.json()["data"]["total_minor"] == 10000
    record_property("database_queries", query_count)
    assert query_count <= 40, f"100-line draft took {query_count} database queries"
