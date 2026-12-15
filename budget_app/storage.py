
import csv
import json
import os
import tempfile

from pathlib import Path
from typing import Iterator, Iterable

from .models import Transaction


class JSONLStorage:
    """JSONL 파일 입출력을 담당하는 저장소 클래스."""

    def __init__(self, data_dir: str = "data") -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.transactions_file = self.data_dir / "transactions.jsonl"
        self.categories_file = self.data_dir / "categories.jsonl"
        self.budgets_file = self.data_dir / "budgets.jsonl"

        self._initialize_files()

    def _initialize_files(self) -> None:
        """저장 파일이 없으면 자동 생성한다."""
        for path in (
            self.transactions_file,
            self.categories_file,
            self.budgets_file
        ):
            path.touch(exist_ok=True)

    def _read_jsonl(self, path: Path) -> Iterator[dict]:
        """JSONL 파일을 한 줄씩 읽는 제너레이터."""
        with path.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError as error:
                    raise ValueError(
                        f"{path.name} 파일 {line_number}번째 줄의 "
                        "JSON 형식이 올바르지 않습니다."
                    ) from error

                if not isinstance(data, dict):
                    raise ValueError(
                        f"{path.name} 파일 {line_number}번째 줄은 "
                        "JSON 객체여야 합니다."
                    )

                yield data

    def iter_transactions(self) -> Iterator[Transaction]:
        """거래 데이터를 하나씩 읽어 반환한다."""
        for data in self._read_jsonl(self.transactions_file):
            yield Transaction.from_dict(data)


     
    def export_transactions_csv(self, file_path):
        """거래 내역을 CSV 파일로 내보냅니다."""
        with open(file_path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "date",
                    "type",
                    "category",
                    "amount",
                    "memo",
                    "tags",
                ],
            )

            writer.writeheader()

            for transaction in self.iter_transactions():
                writer.writerow({
                    "date": transaction.date,
                    "type": transaction.type,
                    "category": transaction.category,
                    "amount": transaction.amount,
                    "memo": transaction.memo,
                    "tags": ",".join(transaction.tags),
                })

    def import_transactions_csv(self, file_path):
        """CSV 파일의 거래 내역을 읽어 JSONL에 추가합니다."""
        imported = []

        with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            required_fields = [
                "date",
                "type",
                "category",
                "amount",
                "memo",
                "tags",
            ]

            if reader.fieldnames != required_fields:
                raise ValueError("CSV 헤더 형식이 올바르지 않습니다.")

            for row in reader:
                transaction = Transaction(
                    id=Transaction.generate_id(),
                    date=row["date"],
                    type=row["type"],
                    category=row["category"],
                    amount=int(row["amount"]),
                    memo=row["memo"],
                    tags=[
                        tag.strip()
                        for tag in row["tags"].split(",")
                        if tag.strip()
                    ],
                )
                imported.append(transaction)

        existing = list(self.iter_transactions())
        existing.extend(imported)
        self.save_transactions(existing)

        return len(imported)


    def append_transaction(self, transaction: Transaction) -> None:
        """새로운 거래를 파일에 추가한다."""
        with self.transactions_file.open(
            "a", encoding="utf-8"
        ) as file:
            file.write(
                json.dumps(
                    transaction.to_dict(),
                    ensure_ascii=False
                ) + "\n"
            )

    def save_transactions(
        self,
        transactions: Iterable[Transaction]
    ) -> None:
        """거래 목록을 임시 파일에 작성한 뒤 안전하게 교체한다."""
        self._write_jsonl(
            self.transactions_file,
            (transaction.to_dict() for transaction in transactions)
        )

    def iter_categories(self) -> Iterator[dict]:
        """카테고리 데이터를 하나씩 읽는다."""
        yield from self._read_jsonl(self.categories_file)

    def iter_budgets(self) -> Iterator[dict]:
        """예산 데이터를 하나씩 읽는다."""
        yield from self._read_jsonl(self.budgets_file)

    def save_categories(self, categories: Iterable[dict]) -> None:
        """카테고리 데이터를 안전하게 다시 저장한다."""
        self._write_jsonl(self.categories_file, categories)

    def save_budgets(self, budgets: Iterable[dict]) -> None:
        """예산 데이터를 안전하게 다시 저장한다."""
        self._write_jsonl(self.budgets_file, budgets)

    def _write_jsonl(
        self,
        path: Path,
        records: Iterable[dict]
    ) -> None:
        """임시 파일 작성 후 원자적으로 저장 파일을 교체한다."""
        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.data_dir,
                delete=False
            ) as temp_file:
                temp_path = Path(temp_file.name)

                for record in records:
                    temp_file.write(
                        json.dumps(
                            record,
                            ensure_ascii=False
                        ) + "\n"
                    )

            os.replace(temp_path, path)

        except Exception:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()
            raise
