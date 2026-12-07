from fastapi.testclient import TestClient

from app.store import store

from .conftest import graphql
from .test_visible import CREATE, SERIES, transaction_input


def test_one_day_period_counts_its_expense_and_excludes_future_income(client: TestClient) -> None:
    response = graphql(client, "admin-empresa-a", SERIES, {
        "accountId": "account-a-bank",
        "fromDate": "2026-11-02",
        "toDate": "2026-11-02",
    })

    series = response["data"]["accountFinancialSeries"]
    assert series["openingBalance"] == "1500.00"
    assert series["closingBalance"] == "1400.00"
    assert series["points"] == [{
        "date": "2026-11-02", "totalIncome": "0.00", "totalExpense": "100.00",
        "net": "-100.00", "balance": "1400.00",
    }]


def test_company_cannot_write_to_another_company_account(client: TestClient) -> None:
    operation = transaction_input()
    operation["accountId"] = "account-b-private"
    before = store.list_transactions(operation["accountId"])

    response = graphql(client, "admin-empresa-a", CREATE, {"input": operation})

    assert response["data"] is None
    assert response["errors"][0]["message"] == "Cuenta no disponible"
    assert store.list_transactions(operation["accountId"]) == before


def test_idempotency_compares_normalized_values_and_accepts_a_new_key(client: TestClient) -> None:
    def create(operation: dict[str, str]) -> str:
        response = graphql(client, "admin-empresa-a", CREATE, {"input": operation})
        return response["data"]["createTransaction"]["id"]

    first = create(transaction_input(key="deposito", amount="25"))
    retry = transaction_input(key=" deposito ", amount="25.00")
    retry["transactionType"] = "income"

    assert create(retry) == first
    second = create(transaction_input(key="otro-deposito", amount="25.0"))
    assert second != first
    assert [item.id for item in store.transactions if item.idempotency_key] == [first, second]
