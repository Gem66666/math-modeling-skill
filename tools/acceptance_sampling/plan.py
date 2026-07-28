from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from typing import Iterable


@dataclass(frozen=True)
class SingleSamplingPlan:
    sample_size: int
    accept_max: int
    reject_min: int
    acceptance_at_p0: float
    acceptance_at_p1: float
    producer_risk: float
    consumer_risk: float


@dataclass(frozen=True)
class SprtBoundaries:
    lower_likelihood_ratio: float
    upper_likelihood_ratio: float
    log_lower: float
    log_upper: float
    log_increment_defect: float
    log_increment_conforming: float


def _validate_probability(value: float, name: str) -> None:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} 必须位于 [0, 1]。")


def _validate_design(
    p0: float,
    p1: float,
    alpha: float,
    beta: float,
) -> None:
    for value, name in (
        (p0, "p0"),
        (p1, "p1"),
        (alpha, "alpha"),
        (beta, "beta"),
    ):
        _validate_probability(value, name)

    if not 0.0 < p0 < p1 < 1.0:
        raise ValueError("必须满足 0 < p0 < p1 < 1。")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha 必须位于 (0, 1)。")
    if not 0.0 < beta < 1.0:
        raise ValueError("beta 必须位于 (0, 1)。")


def binomial_probabilities(n: int, p: float) -> list[float]:
    """返回 X~Binomial(n,p) 从 0 到 n 的概率。"""
    if n < 0:
        raise ValueError("n 不能为负数。")
    _validate_probability(p, "p")

    if p == 0.0:
        return [1.0] + [0.0] * n
    if p == 1.0:
        return [0.0] * n + [1.0]

    probabilities = [(1.0 - p) ** n]
    ratio = p / (1.0 - p)
    for k in range(n):
        next_probability = (
            probabilities[-1] * (n - k) / (k + 1) * ratio
        )
        probabilities.append(next_probability)
    return probabilities


def cumulative(values: Iterable[float]) -> list[float]:
    total = 0.0
    output: list[float] = []
    for value in values:
        total += value
        output.append(min(max(total, 0.0), 1.0))
    return output


def binomial_cdf(accept_max: int, n: int, p: float) -> float:
    """计算 P(X<=accept_max)，其中 X~Binomial(n,p)。"""
    if accept_max < 0:
        return 0.0
    if accept_max >= n:
        return 1.0
    return cumulative(binomial_probabilities(n, p))[accept_max]


def find_single_sampling_plan(
    p0: float,
    p1: float,
    alpha: float,
    beta: float,
    max_sample_size: int = 5000,
) -> SingleSamplingPlan:
    """搜索最小 n 的二项一次接收抽样方案。"""
    _validate_design(p0, p1, alpha, beta)
    if max_sample_size < 1:
        raise ValueError("max_sample_size 必须为正整数。")

    for n in range(1, max_sample_size + 1):
        cdf_p0 = cumulative(binomial_probabilities(n, p0))
        cdf_p1 = cumulative(binomial_probabilities(n, p1))
        for accept_max, (accept_p0, accept_p1) in enumerate(
            zip(cdf_p0, cdf_p1, strict=True)
        ):
            if accept_p0 >= 1.0 - alpha and accept_p1 <= beta:
                return SingleSamplingPlan(
                    sample_size=n,
                    accept_max=accept_max,
                    reject_min=accept_max + 1,
                    acceptance_at_p0=accept_p0,
                    acceptance_at_p1=accept_p1,
                    producer_risk=1.0 - accept_p0,
                    consumer_risk=accept_p1,
                )

    raise ValueError(
        f"在样本量上限 {max_sample_size} 内未找到满足风险约束的方案。"
    )


def sprt_boundaries(
    p0: float,
    p1: float,
    alpha: float,
    beta: float,
) -> SprtBoundaries:
    """计算二项伯努利 SPRT 的近似似然比边界与单步增量。"""
    _validate_design(p0, p1, alpha, beta)

    lower = beta / (1.0 - alpha)
    upper = (1.0 - beta) / alpha
    return SprtBoundaries(
        lower_likelihood_ratio=lower,
        upper_likelihood_ratio=upper,
        log_lower=math.log(lower),
        log_upper=math.log(upper),
        log_increment_defect=math.log(p1 / p0),
        log_increment_conforming=math.log((1.0 - p1) / (1.0 - p0)),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="计算二项一次接收抽样方案或 SPRT 边界。"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    single = subparsers.add_parser(
        "single",
        help="搜索满足双方风险约束的最小一次抽样方案。",
    )
    sprt = subparsers.add_parser(
        "sprt",
        help="计算序贯概率比检验的近似边界。",
    )

    for subparser in (single, sprt):
        subparser.add_argument("--p0", type=float, required=True)
        subparser.add_argument("--p1", type=float, required=True)
        subparser.add_argument("--alpha", type=float, required=True)
        subparser.add_argument("--beta", type=float, required=True)

    single.add_argument("--max-sample-size", type=int, default=5000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.command == "single":
        result = find_single_sampling_plan(
            args.p0,
            args.p1,
            args.alpha,
            args.beta,
            args.max_sample_size,
        )
    else:
        result = sprt_boundaries(
            args.p0,
            args.p1,
            args.alpha,
            args.beta,
        )

    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
