from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from src.legacy_refactor import Order, OrderItem, calculate_order_total, process_order


def test_calculate_order_total() -> None:
    order = Order(
        customer="Иван",
        email="ivan@example.com",
        items=(
            OrderItem(name="Книга", quantity=2, unit_price=Decimal("300.00")),
            OrderItem(name="Кружка", quantity=1, unit_price=Decimal("150.00")),
        ),
        discount_percent=Decimal("10"),
    )

    assert calculate_order_total(order) == Decimal("675.00")


def test_process_order_returns_completed_status() -> None:
    order = Order(
        customer="Анна",
        email="anna@example.com",
        items=(OrderItem(name="Товар", quantity=1, unit_price=Decimal("100.00")),),
    )

    assert process_order(order) == "completed"


@pytest.mark.parametrize("discount", [Decimal("-1"), Decimal("101")])
def test_rejects_invalid_discount(discount: Decimal) -> None:
    with pytest.raises(ValidationError):
        Order(
            customer="Анна",
            email="anna@example.com",
            items=(OrderItem(name="Товар", quantity=1, unit_price=Decimal("100.00")),),
            discount_percent=discount,
        )


def test_validates_email_and_order_total() -> None:
    with pytest.raises(ValidationError):
        Order(
            customer="Анна",
            email="not-an-email",
            items=(OrderItem(name="Товар", quantity=1, unit_price=Decimal("100")),),
        )

    with pytest.raises(ValidationError, match="Сумма заказа"):
        Order(
            customer="Анна",
            email="anna@example.com",
            items=(OrderItem(name="Товар", quantity=1, unit_price=Decimal("0")),),
        )


def test_rejects_invalid_order_item_and_status() -> None:
    with pytest.raises(ValidationError):
        OrderItem(name=" ", quantity=0, unit_price=Decimal("-1"))

    with pytest.raises(ValidationError):
        Order.model_validate(
            {
                "customer": "Анна",
                "email": "anna@example.com",
                "items": [
                    {"name": "Товар", "quantity": 1, "unit_price": Decimal("100")}
                ],
                "status": "unknown",
            }
        )


def test_loads_order_from_attributes_and_serializes_with_pydantic_v2() -> None:
    item = SimpleNamespace(name="Товар", quantity=2, unit_price=Decimal("15.25"))
    data = SimpleNamespace(
        customer=" Анна ",
        email="anna@example.com",
        items=[item],
        discount_percent=Decimal("0"),
        status="pending",
    )

    order = Order.model_validate(data, from_attributes=True)
    dumped = order.model_dump()

    assert order.customer == "Анна"
    assert calculate_order_total(order) == Decimal("30.50")
    assert dumped["total_amount"] == Decimal("30.50")
    assert '"total_amount":"30.50"' in order.model_dump_json()
