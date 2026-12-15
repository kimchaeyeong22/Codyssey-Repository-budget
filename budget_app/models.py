
from dataclasses import dataclass, field
from datetime import date
from uuid import uuid4


@dataclass
class Transaction:
    id: str
    type: str
    date: str
    amount: int
    category: str
    memo: str = ""
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        if self.type not in ("income", "expense"):
            raise ValueError("거래 타입은 income 또는 expense여야 합니다.")

        if not isinstance(self.amount, int) or isinstance(self.amount, bool) or self.amount <= 0:
            raise ValueError("금액은 양의 정수여야 합니다.")

        try:
            date.fromisoformat(self.date)
        except ValueError:
            raise ValueError("날짜 형식은 YYYY-MM-DD여야 합니다.")

        if not self.category.strip():
            raise ValueError("카테고리는 비어 있을 수 없습니다.")

    @staticmethod
    def generate_id() -> str:
        return f"TX-{uuid4().hex[:12].upper()}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "date": self.date,
            "amount": self.amount,
            "category": self.category,
            "memo": self.memo,
            "tags": self.tags
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        return cls(
            id=data["id"],
            type=data["type"],
            date=data["date"],
            amount=data["amount"],
            category=data["category"],
            memo=data.get("memo", ""),
            tags=data.get("tags", [])
        )
