
from datetime import date
from typing import Iterator

from .models import Transaction
from .storage import JSONLStorage


class BudgetService:
    """가계부 거래 관리 서비스를 담당한다."""

    def __init__(self, storage: JSONLStorage) -> None:
        self.storage = storage

    def _get_categories(self) -> set[str]:
        """등록된 카테고리 목록을 반환한다."""
        return {
            item["name"]
            for item in self.storage.iter_categories()
        }

    def add_transaction(
        self,
        transaction: Transaction
    ) -> None:
        """새로운 거래를 추가한다."""
        categories = self._get_categories()

        if transaction.category not in categories:
            raise ValueError(
                f"등록되지 않은 카테고리입니다: {transaction.category}"
            )

        existing_ids = {
            item.id
            for item in self.storage.iter_transactions()
        }

        if transaction.id in existing_ids:
            raise ValueError("이미 존재하는 거래 ID입니다.")

        self.storage.append_transaction(transaction)

    def list_transactions(
        self,
        limit: int = 10
    ) -> list[Transaction]:
        """최신순으로 거래 목록을 반환한다."""
        if limit <= 0:
            raise ValueError("조회 개수는 1 이상이어야 합니다.")

        transactions = sorted(
            self.storage.iter_transactions(),
            key=lambda item: (item.date, item.id),
            reverse=True
        )

        return transactions[:limit]

    def search_transactions(
        self,
        start_date: str | None = None,
        end_date: str | None = None,
        category: str | None = None,
        transaction_type: str | None = None,
        keyword: str | None = None,
        tag: str | None = None
    ) -> Iterator[Transaction]:
        """조건에 맞는 거래를 검색한다."""

        if start_date:
            date.fromisoformat(start_date)

        if end_date:
            date.fromisoformat(end_date)

        if start_date and end_date and start_date > end_date:
            raise ValueError("시작 날짜는 종료 날짜보다 늦을 수 없습니다.")

        if transaction_type and transaction_type not in (
            "income", "expense"
        ):
            raise ValueError("타입은 income 또는 expense여야 합니다.")

        transactions = sorted(
            self.storage.iter_transactions(),
            key=lambda item: (item.date, item.id),
            reverse=True
        )

        for item in transactions:
            if start_date and item.date < start_date:
                continue

            if end_date and item.date > end_date:
                continue

            if category and item.category != category:
                continue

            if transaction_type and item.type != transaction_type:
                continue

            if keyword and keyword.lower() not in item.memo.lower():
                continue

            if tag and tag not in item.tags:
                continue

            yield item

    def update_transaction(
        self,
        transaction_id: str,
        new_date: str | None = None,
        new_type: str | None = None,
        new_category: str | None = None,
        new_amount: int | None = None,
        new_memo: str | None = None,
        new_tags: list[str] | None = None
    ) -> bool:
        """기존 거래를 수정한다."""

        transactions = list(self.storage.iter_transactions())

        for index, item in enumerate(transactions):
            if item.id == transaction_id:
                updated = Transaction(
                    id=item.id,
                    type=new_type if new_type is not None else item.type,
                    date=new_date if new_date is not None else item.date,
                    amount=new_amount if new_amount is not None else item.amount,
                    category=(
                        new_category
                        if new_category is not None
                        else item.category
                    ),
                    memo=new_memo if new_memo is not None else item.memo,
                    tags=new_tags if new_tags is not None else item.tags
                )

                if updated.category not in self._get_categories():
                    raise ValueError("등록되지 않은 카테고리입니다.")

                transactions[index] = updated
                self.storage.save_transactions(transactions)
                return True

        return False

    def delete_transaction(self, transaction_id: str) -> bool:
        """거래를 삭제한다."""

        transactions = list(self.storage.iter_transactions())

        remaining = [
            item for item in transactions
            if item.id != transaction_id
        ]

        if len(transactions) == len(remaining):
            return False

        self.storage.save_transactions(remaining)
        return True

    
    def add_budget(
        self,
        month: str,
        category: str,
        amount: int
    ) -> None:
        """월별 카테고리 예산을 등록한다."""

        date.fromisoformat(f"{month}-01")

        if len(month) != 7:
            raise ValueError("월 형식은 YYYY-MM이어야 합니다.")

        if category not in self._get_categories():
            raise ValueError(f"등록되지 않은 카테고리입니다: {category}")

        if amount <= 0:
            raise ValueError("예산 금액은 1원 이상이어야 합니다.")

        budgets = list(self.storage.iter_budgets())

        for item in budgets:
            if item["month"] == month and item["category"] == category:
                raise ValueError("해당 월과 카테고리의 예산이 이미 등록되어 있습니다.")

        budgets.append({
            "month": month,
            "category": category,
            "amount": amount
        })

        self.storage.save_budgets(budgets)


    
    def list_budgets(self, month: str | None = None) -> list[dict]:
        """등록된 예산 목록을 조회한다."""

        budgets = list(self.storage.iter_budgets())

        if month is not None:
            date.fromisoformat(f"{month}-01")

            if len(month) != 7:
                raise ValueError("월 형식은 YYYY-MM이어야 합니다.")

            budgets = [
                item for item in budgets
                if item["month"] == month
            ]

        return sorted(
            budgets,
            key=lambda item: (item["month"], item["category"])
        )

    
    
    def compare_budget(self, month: str) -> list[dict]:
        """월별 예산과 실제 지출액을 비교한다."""

        budgets = self.list_budgets(month)
        transactions = list(self.storage.iter_transactions())

        results = []

        for budget in budgets:
            spent = sum(
                item.amount
                for item in transactions
                if item.date.startswith(month)
                and item.type == "expense"
                and item.category == budget["category"]
            )

            results.append({
                "month": month,
                "category": budget["category"],
                "budget": budget["amount"],
                "spent": spent,
                "remaining": budget["amount"] - spent,
                "exceeded": spent > budget["amount"]
            })

        return results



    def get_monthly_summary(self, month: str) -> dict[str, int]:
        """지정한 월의 수입, 지출, 잔액을 계산한다."""

        date.fromisoformat(f"{month}-01")

        if len(month) != 7:
            raise ValueError("월 형식은 YYYY-MM이어야 합니다.")

        income = 0
        expense = 0

        for item in self.storage.iter_transactions():
            if item.date.startswith(month):
                if item.type == "income":
                    income += item.amount
                elif item.type == "expense":
                    expense += item.amount

        return {
            "income": income,
            "expense": expense,
            "balance": income - expense
        }

