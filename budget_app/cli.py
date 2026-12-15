
import argparse
import sys

from .models import Transaction
from .storage import JSONLStorage
from .services import BudgetService
from .utils import (
    validate_date,
    validate_amount,
    validate_type,
    parse_tags
)


def print_transaction(transaction: Transaction) -> None:
    """거래 정보를 출력한다."""
    print(
        f"{transaction.id} | {transaction.date} | "
        f"{transaction.type} | {transaction.category} | "
        f"{transaction.amount} | {transaction.memo} | "
        f"{', '.join(transaction.tags)}"
    )


def handle_add(service: BudgetService) -> None:
    """대화형 거래 추가."""
    transaction_date = validate_date(
        input("날짜(YYYY-MM-DD): ").strip()
    )

    transaction_type = validate_type(
        input("타입(income/expense): ").strip()
    )

    category = input("카테고리: ").strip()

    amount = validate_amount(
        input("금액(양수): ").strip()
    )

    memo = input("메모(선택): ").strip()

    tags = parse_tags(
        input("태그(쉼표로 구분): ")
    )

    transaction = Transaction(
        id=Transaction.generate_id(),
        type=transaction_type,
        date=transaction_date,
        amount=amount,
        category=category,
        memo=memo,
        tags=tags
    )

    service.add_transaction(transaction)

    print(f"[저장 완료] id={transaction.id}")


def handle_list(
    service: BudgetService,
    limit: int
) -> None:
    """거래 목록 조회."""
    transactions = service.list_transactions(limit)

    if not transactions:
        print("등록된 거래가 없습니다.")
        return

    for transaction in transactions:
        print_transaction(transaction)


def handle_summary(args, service: BudgetService) -> None:
    """월별 수입, 지출, 잔액 요약."""
    summary = service.get_monthly_summary(args.month)

    print(f"===== {args.month} 가계부 요약 =====")
    print(f"총수입: {summary['income']:,}원")
    print(f"총지출: {summary['expense']:,}원")
    print(f"잔액: {summary['balance']:,}원")



def handle_search(args, service: BudgetService) -> None:
    """거래 검색."""
    transactions = service.search_transactions(
        start_date=args.start_date,
        end_date=args.end_date,
        category=args.category,
        transaction_type=args.type,
        keyword=args.q,
        tag=args.tag
    )

    results = list(transactions)

    if not results:
        print("검색 결과가 없습니다.")
        return

    for transaction in results:
        print_transaction(transaction)


def handle_update(args, service: BudgetService) -> None:
    """옵션 방식으로 거래 수정."""
    updated = service.update_transaction(
        transaction_id=args.id,
        new_date=validate_date(args.date) if args.date else None,
        new_type=validate_type(args.type) if args.type else None,
        new_category=args.category,
        new_amount=validate_amount(args.amount) if args.amount else None,
        new_memo=args.memo,
        new_tags=parse_tags(args.tags) if args.tags is not None else None
    )

    if updated:
        print(f"[수정 완료] id={args.id}")
    else:
        print(f"[오류] 해당 거래 ID가 없습니다: {args.id}")


def handle_delete(args, service: BudgetService) -> None:
    """거래 삭제."""
    deleted = service.delete_transaction(args.id)

    if deleted:
        print(f"[삭제 완료] id={args.id}")
    else:
        print(f"[오류] 해당 거래 ID가 없습니다: {args.id}")


def handle_export(args, storage: JSONLStorage) -> None:
    """거래 내역을 CSV 파일로 내보낸다."""
    storage.export_transactions_csv(args.file)
    print(f"[내보내기 완료] 파일: {args.file}")




def handle_import(args, storage: JSONLStorage) -> None:
    """CSV 가져오기 결과와 실패 행 파일 위치를 출력한다."""
    report = storage.import_transactions_csv(args.file)

    print("===== CSV 가져오기 결과 =====")
    print(f"전체 행 수: {report['total']}건")
    print(f"가져오기 성공: {report['success']}건")
    print(f"가져오기 실패: {report['failed']}건")

    if report["errors"]:
        print("\n실패 내역:")
        for error in report["errors"]:
            print(f"- {error}")

        print(
            f"\n실패한 행의 상세 데이터: {report['rejected_file']}"
        )
    else:
        print("\n실패 내역: 없음")
        print("실패한 행이 없어 별도 기록할 데이터가 없습니다.")

    if report["success"] > 0:
        print(
            f"\n정상 데이터 {report['success']}건을 저장했습니다."
        )
    else:
        print("\n저장할 정상 데이터가 없습니다.")




def handle_budget_add(args, service: BudgetService) -> None:
    """월별 카테고리 예산을 등록한다."""

    amount = validate_amount(args.amount)

    service.add_budget(
        month=args.month,
        category=args.category,
        amount=amount
    )

    print(
        f"[예산 등록 완료] {args.month} | "
        f"{args.category} | {amount:,}원"
    )


def handle_budget_list(args, service: BudgetService) -> None:
    """등록된 예산 목록을 조회한다."""

    budgets = service.list_budgets(args.month)

    if not budgets:
        print("등록된 예산이 없습니다.")
        return

    print(f"===== {args.month} 예산 목록 =====")

    for item in budgets:
        print(
            f"{item['category']} | "
            f"예산: {item['amount']:,}원"
        )

    
def handle_budget_compare(args, service: BudgetService) -> None:
    """예산과 실제 지출액을 비교한다."""

    results = service.compare_budget(args.month)

    if not results:
        print("비교할 예산이 없습니다.")
        return

    print(f"===== {args.month} 예산 비교 =====")

    
    for item in results:
        status = "초과" if item["exceeded"] else "정상"

        if item["budget"] > 0:
            usage_rate = item["spent"] / item["budget"] * 100
            usage_text = f"{usage_rate:.1f}%"
        else:
            usage_text = "계산 불가 (예산 0원)"

        print(f"카테고리: {item['category']}")
        print(f"예산: {item['budget']:,}원")
        print(f"실제 지출: {item['spent']:,}원")
        print(f"잔여 예산: {item['remaining']:,}원")
        print(f"사용률: {usage_text}")
        print(f"상태: {status}")
        print("-" * 30)




def handle_category(args, storage: JSONLStorage) -> None:
    """카테고리 관리."""
    categories = list(storage.iter_categories())

    if args.category_action == "add":
        name = input("카테고리명: ").strip()

        if not name:
            raise ValueError("카테고리명을 입력해야 합니다.")

        if any(item["name"] == name for item in categories):
            raise ValueError("이미 등록된 카테고리입니다.")

        categories.append({"name": name})
        storage.save_categories(categories)

        print(f"[저장 완료] category={name}")

    elif args.category_action == "list":
        if not categories:
            print("등록된 카테고리가 없습니다.")
            return

        for item in categories:
            print(f"- {item['name']}")

    elif args.category_action == "remove":
        name = args.name

        if not any(item["name"] == name for item in categories):
            raise ValueError("존재하지 않는 카테고리입니다.")

        in_use = any(
            transaction.category == name
            for transaction in storage.iter_transactions()
        )

        if in_use:
            raise ValueError(
                "거래에서 사용 중인 카테고리는 삭제할 수 없습니다."
            )

        categories = [
            item for item in categories
            if item["name"] != name
        ]

        storage.save_categories(categories)
        print(f"[삭제 완료] category={name}")


def create_parser() -> argparse.ArgumentParser:
    """명령어와 옵션을 정의한다."""
    parser = argparse.ArgumentParser(
        description="Python 콘솔 가계부",
        add_help=False
    )

    parser.add_argument(
        "-help",
        action="help",
        help="사용 방법 출력"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )


    # export
    export_parser = subparsers.add_parser(
        "export",
        add_help=False
    )
    export_parser.add_argument("-help", action="help")
    export_parser.add_argument(
        "-file",
        required=True,
        help="내보낼 CSV 파일 경로"
    )

    # import
    import_parser = subparsers.add_parser(
        "import",
        add_help=False
    )
    import_parser.add_argument("-help", action="help")
    import_parser.add_argument(
        "-file",
        required=True,
        help="가져올 CSV 파일 경로"
    )


    # add
    add_parser = subparsers.add_parser(
        "add",
        add_help=False
    )
    add_parser.add_argument("-help", action="help")

    # list
    list_parser = subparsers.add_parser(
        "list",
        add_help=False
    )
    list_parser.add_argument("-help", action="help")
    list_parser.add_argument(
        "-limit",
        type=int,
        default=10
    )


    # summary
    summary_parser = subparsers.add_parser(
        "summary",
        add_help=False
    )
    summary_parser.add_argument("-help", action="help")
    summary_parser.add_argument(
        "-month",
        required=True,
        help="조회할 월 (YYYY-MM)"
    )


    # search
    search_parser = subparsers.add_parser(
        "search",
        add_help=False
    )
    search_parser.add_argument("-help", action="help")
    search_parser.add_argument("-from", dest="start_date")
    search_parser.add_argument("-to", dest="end_date")
    search_parser.add_argument("-category")
    search_parser.add_argument("-type")
    search_parser.add_argument("-q")
    search_parser.add_argument("-tag")

    # update
    update_parser = subparsers.add_parser(
        "update",
        add_help=False
    )
    update_parser.add_argument("-help", action="help")
    update_parser.add_argument("-id", required=True)
    update_parser.add_argument("-date")
    update_parser.add_argument("-type")
    update_parser.add_argument("-category")
    update_parser.add_argument("-amount")
    update_parser.add_argument("-memo")
    update_parser.add_argument("-tags")

    # delete
    delete_parser = subparsers.add_parser(
        "delete",
        add_help=False
    )
    delete_parser.add_argument("-help", action="help")
    delete_parser.add_argument("-id", required=True)


    # budget
    budget_parser = subparsers.add_parser(
        "budget",
        add_help=False
    )
    budget_parser.add_argument("-help", action="help")

    budget_subparsers = budget_parser.add_subparsers(
        dest="budget_action",
        required=True
    )

    # budget add
    budget_add = budget_subparsers.add_parser(
        "add",
        add_help=False
    )
    budget_add.add_argument("-help", action="help")
    budget_add.add_argument("-month", required=True)
    budget_add.add_argument("-category", required=True)
    budget_add.add_argument("-amount", required=True)


    # budget list
    budget_list = budget_subparsers.add_parser(
        "list",
        add_help=False
    )
    budget_list.add_argument("-help", action="help")
    budget_list.add_argument(
        "-month",
        required=True,
        help="조회할 월 (YYYY-MM)"
    )


    # budget compare
    budget_compare = budget_subparsers.add_parser(
        "compare",
        add_help=False
    )
    budget_compare.add_argument("-help", action="help")
    budget_compare.add_argument(
        "-month",
        required=True,
        help="비교할 월 (YYYY-MM)"
    )


    # category
    category_parser = subparsers.add_parser(
        "category",
        add_help=False
    )
    category_parser.add_argument("-help", action="help")

    category_subparsers = category_parser.add_subparsers(
        dest="category_action",
        required=True
    )

    category_add = category_subparsers.add_parser(
        "add",
        add_help=False
    )
    category_add.add_argument("-help", action="help")

    category_list = category_subparsers.add_parser(
        "list",
        add_help=False
    )
    category_list.add_argument("-help", action="help")

    category_remove = category_subparsers.add_parser(
        "remove",
        add_help=False
    )
    category_remove.add_argument("-help", action="help")
    category_remove.add_argument("-name", required=True)

    return parser


def main() -> int:
    """프로그램 실행 진입점."""
    parser = create_parser()

    try:
        args = parser.parse_args()

        storage = JSONLStorage()
        service = BudgetService(storage)

        if args.command == "add":
            handle_add(service)

        elif args.command == "export":
            handle_export(args, storage)

        elif args.command == "import":
            handle_import(args, storage)

        elif args.command == "budget":
            if args.budget_action == "add":
                handle_budget_add(args, service)

            elif args.budget_action == "list":
                handle_budget_list(args, service)

            elif args.budget_action == "compare":
                handle_budget_compare(args, service)

        elif args.command == "list":
            handle_list(service, args.limit)

        elif args.command == "summary":
            handle_summary(args, service)

        elif args.command == "search":
            handle_search(args, service)

        elif args.command == "update":
            handle_update(args, service)

        elif args.command == "delete":
            handle_delete(args, service)

        elif args.command == "category":
            handle_category(args, storage)

        return 0

    except (ValueError, OSError, KeyError) as error:
        print(f"[오류] {error}")
        print("[힌트] 입력값과 저장 파일을 확인해 주세요.")
        return 1

    except KeyboardInterrupt:
        print("\n[취소] 사용자 요청으로 작업을 중단했습니다.")
        return 130


if __name__ == "__main__":
    sys.exit(main())