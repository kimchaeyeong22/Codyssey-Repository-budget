
import re

from datetime import date


def validate_date(value: str) -> str:
    """날짜 형식이 YYYY-MM-DD인지 검증한다."""
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError(
            "날짜 형식이 올바르지 않습니다. 예: 2024-01-15"
        )

    return value


def validate_month(value: str) -> str:
    """월 형식이 YYYY-MM인지 검증한다."""
    if not re.fullmatch(r"\d{4}-\d{2}", value):
        raise ValueError(
            "월 형식이 올바르지 않습니다. 예: 2024-01"
        )

    try:
        date.fromisoformat(value + "-01")
    except ValueError:
        raise ValueError("존재하지 않는 월입니다.")

    return value


def validate_amount(value: str) -> int:
    """금액이 양의 정수인지 검증한다."""
    try:
        amount = int(value)
    except (ValueError, TypeError):
        raise ValueError("금액은 정수로 입력해야 합니다.")

    if amount <= 0:
        raise ValueError("금액은 0보다 커야 합니다.")

    return amount


def validate_type(value: str) -> str:
    """거래 타입을 검증한다."""
    transaction_type = value.strip().lower()

    if transaction_type not in ("income", "expense"):
        raise ValueError(
            "거래 타입은 income 또는 expense여야 합니다."
        )

    return transaction_type


def parse_tags(value: str) -> list[str]:
    """쉼표로 구분된 태그를 목록으로 변환한다."""
    if not value.strip():
        return []

    return list(dict.fromkeys(
        tag.strip()
        for tag in value.split(",")
        if tag.strip()
    ))
