
from unittest.mock import patch

from budget_app.storage import JSONLStorage


def test_rollback():
    storage = JSONLStorage("data/rollback_test")

    original_data = '{"marker": "original"}\n'

    storage.transactions_file.write_text(
        original_data,
        encoding="utf-8",
    )

    # 파일 교체 단계에서 강제로 오류 발생
    with patch(
        "budget_app.storage.os.replace",
        side_effect=OSError("강제 저장 오류"),
    ):
        try:
            storage.save_transactions([])
        except OSError:
            print("저장 오류 발생 확인")

    # 기존 파일이 유지되었는지 확인
    current_data = storage.transactions_file.read_text(
        encoding="utf-8"
    )

    assert current_data == original_data

    print("롤백 테스트 성공: 기존 데이터가 유지되었습니다.")


if __name__ == "__main__":
    test_rollback()
