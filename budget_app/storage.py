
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
        """CSV를 검증하고 정상 행은 저장하며 실패 행은 별도 기록한다."""
        imported = []
        rejected = []

        report = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "errors": [],
            "rejected_file": str(
                self.data_dir / "import_rejected.csv"
            ),
        }

        required_fields = [
            "date",
            "type",
            "category",
            "amount",
            "memo",
            "tags",
        ]

        rejected_fields = [
            "line_number",
            *required_fields,
            "extra_columns",
            "error",
        ]

        with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames != required_fields:
                raise ValueError("CSV 헤더 형식이 올바르지 않습니다.")

            try:
                for row in reader:
                    report["total"] += 1
                    line_number = reader.line_num

                    try:
                        if None in row:
                            raise ValueError(
                                "헤더에 정의되지 않은 추가 열이 있습니다."
                            )

                        missing_fields = [
                            field
                            for field in required_fields
                            if row.get(field) is None
                        ]

                        if missing_fields:
                            raise ValueError(
                                f"필수 열이 누락되었습니다: "
                                f"{', '.join(missing_fields)}"
                            )

                        amount_text = row["amount"].strip()

                        if not amount_text:
                            raise ValueError("금액이 비어 있습니다.")

                        transaction = Transaction(
                            id=Transaction.generate_id(),
                            date=row["date"].strip(),
                            type=row["type"].strip(),
                            category=row["category"].strip(),
                            amount=int(amount_text),
                            memo=row["memo"].strip(),
                            tags=[
                                tag.strip()
                                for tag in row["tags"].split(",")
                                if tag.strip()
                            ],
                        )

                        imported.append(transaction)
                        report["success"] += 1

                    except (ValueError, TypeError, KeyError) as error:
                        report["failed"] += 1
                        error_message = str(error)

                        report["errors"].append(
                            f"{line_number}행: {error_message}"
                        )

                        rejected.append({
                            "line_number": line_number,
                            **{
                                field: row.get(field) or ""
                                for field in required_fields
                            },
                            "extra_columns": ",".join(
                                str(value)
                                for value in row.get(None, [])
                            ),
                            "error": error_message,
                        })

            except csv.Error as error:
                raise ValueError(
                    f"CSV 파일을 읽는 중 오류가 발생했습니다: {error}"
                ) from error

        # 실패한 행을 별도 CSV 파일로 기록한다.
        rejected_path = Path(report["rejected_file"])
        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8-sig",
                newline="",
                dir=self.data_dir,
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)

                writer = csv.DictWriter(
                    temp_file,
                    fieldnames=rejected_fields,
                )
                writer.writeheader()
                writer.writerows(rejected)

            os.replace(temp_path, rejected_path)

        except Exception:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()
            raise

        # 정상 행만 기존 거래 데이터에 추가하여 저장한다.
        if imported:
            existing = list(self.iter_transactions())
            existing.extend(imported)
            self.save_transactions(existing)

        return report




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
