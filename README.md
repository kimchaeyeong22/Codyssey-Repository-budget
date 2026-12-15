# Python 가계부 프로젝트

## 1. 프로젝트 소개

Python 표준 라이브러리를 활용하여 구현한 콘솔 기반 개인 가계부 프로그램입니다.

수입과 지출 내역을 기록하고, 월별 거래 내역과 예산을 관리할 수 있습니다. JSONL 형식으로 데이터를 저장하며 CSV 파일 가져오기와 내보내기 기능도 제공합니다.

## 2. 개발 환경

- Python 3.10 이상
- Python 표준 라이브러리
- Windows PowerShell

## 3. 프로젝트 구조

```text
python-budget-app/
├── budget_app/
│   ├── __init__.py
│   ├── __main__.py
│   ├── models.py
│   ├── storage.py
│   ├── services.py
│   ├── cli.py
│   ├── decorators.py
│   └── utils.py
├── data/
├── screenshots/
└── README.md
```

## 4. 주요 기능

### 거래 내역 관리
- 수입 및 지출 내역 추가
- 거래 내역 전체 조회
- 거래 내역 검색
- 기존 거래 내역 수정
- 거래 내역 삭제

### 통계 및 예산 관리
- 월별 수입과 지출 요약
- 카테고리별 예산 등록
- 예산과 실제 지출 비교
- 예산 초과 여부 확인

### 카테고리 관리
- 카테고리 추가
- 카테고리 목록 조회
- 카테고리 삭제

### CSV 파일 관리
- 거래 내역 CSV 내보내기
- CSV 파일에서 거래 내역 가져오기
- UTF-8 인코딩 지원

## 5. 데이터 저장 방식

거래 내역은 JSONL 형식으로 저장합니다.

JSONL은 한 줄마다 하나의 JSON 객체를 저장하는 방식입니다.

이 방식은 거래 데이터를 한 건씩 순차적으로 읽고 기록할 수 있어 데이터가 많아져도 효율적으로 처리할 수 있습니다.

## 6. 실행 방법

프로젝트 최상위 폴더에서 다음 명령어를 실행합니다.

```powershell
python -m budget_app
```

각 명령어의 사용법은 `-help` 옵션으로 확인할 수 있습니다.

```powershell
python -m budget_app add -help
python -m budget_app list -help
python -m budget_app summary -help
python -m budget_app search -help
python -m budget_app update -help
python -m budget_app delete -help
```

## 7. CSV 사용 예시

CSV 내보내기:

```powershell
python -m budget_app export -file data/export.csv
```

CSV 가져오기:

```powershell
python -m budget_app import -file data/import.csv
```

CSV 파일은 다음 헤더 형식을 사용합니다.

```csv
date,type,category,amount,memo,tags
```

## 8. 구현 및 테스트

- Python dataclass를 활용한 거래 데이터 모델 구현
- 타입 힌트를 적용하여 코드 가독성 향상
- 기능별 모듈 분리
- JSONL 기반 데이터 저장 및 조회
- 예외 처리를 통한 잘못된 입력 대응
- CSV 가져오기 및 내보내기 테스트
- Python 파일 전체 문법 검사 완료

## 9. 프로젝트 목표

Python의 기본 문법과 객체지향 프로그래밍, 파일 입출력, JSON 데이터 처리, 모듈 분리, 예외 처리 등을 실제 가계부 프로그램 구현을 통해 학습하는 것을 목표로 합니다.