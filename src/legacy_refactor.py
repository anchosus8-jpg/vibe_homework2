"""Модуль расчёта и обработки заказов."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    model_validator,
)


def _money(value: Decimal) -> Decimal:
    """Округляет денежную сумму до копеек."""

    try:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValueError("Некорректная денежная сумма") from exc


class OrderItem(BaseModel):
    """Позиция в заказе."""

    model_config = ConfigDict(
        from_attributes=True,
        validate_assignment=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(ge=0)


def _calculate_total(order: Order) -> Decimal:
    subtotal = sum(
        (item.unit_price * item.quantity for item in order.items), Decimal("0")
    )
    discount_multiplier = Decimal("1") - order.discount_percent / Decimal("100")
    return _money(subtotal * discount_multiplier)


class Order(BaseModel):
    """Валидированная модель заказа клиента."""

    model_config = ConfigDict(
        from_attributes=True,
        validate_assignment=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    customer: str = Field(min_length=1)
    email: EmailStr
    items: tuple[OrderItem, ...] = Field(min_length=1)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    status: Literal["pending", "processing", "completed", "cancelled"] = "pending"

    @model_validator(mode="after")
    def validate_positive_total(self) -> Self:
        if _calculate_total(self) <= 0:
            raise ValueError("Сумма заказа должна быть больше нуля")
        return self

    @computed_field
    @property
    def total_amount(self) -> Decimal:
        return _calculate_total(self)


def calculate_order_total(order: Order) -> Decimal:
    """Возвращает итоговую сумму заказа после скидки."""

    return order.total_amount


def process_order(order: Order) -> str:
    """Проверяет и обрабатывает заказ."""

    calculate_order_total(order)
    return "completed"


# Совместимые псевдонимы для примера миграции со старого интерфейса.
def calculate_total(order: Order) -> Decimal:
    return calculate_order_total(order)


def process(order: Order) -> str:
    return process_order(order)
