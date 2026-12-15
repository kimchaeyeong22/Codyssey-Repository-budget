
import logging
import time

from functools import wraps
from typing import Callable, ParamSpec, TypeVar


P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger(__name__)


def log_execution(func: Callable[P, R]) -> Callable[P, R]:
    """함수 실행 시작과 완료를 로그로 기록한다."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        logger.info("%s 실행 시작", func.__name__)

        try:
            result = func(*args, **kwargs)
            logger.info("%s 실행 완료", func.__name__)
            return result

        except Exception:
            logger.exception("%s 실행 중 오류 발생", func.__name__)
            raise

    return wrapper


def measure_time(func: Callable[P, R]) -> Callable[P, R]:
    """함수 실행 시간을 측정한다."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start_time = time.perf_counter()

        try:
            return func(*args, **kwargs)

        finally:
            elapsed = time.perf_counter() - start_time

            logger.info(
                "%s 실행 시간: %.6f초",
                func.__name__,
                elapsed
            )

    return wrapper


def handle_errors(func: Callable[P, R]) -> Callable[P, R | None]:
    """예외를 기록하고 호출자에게 전달한다."""

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R | None:
        try:
            return func(*args, **kwargs)

        except (ValueError, OSError, KeyError) as error:
            logger.error(
                "%s 오류: %s",
                func.__name__,
                error
            )
            return None

    return wrapper
