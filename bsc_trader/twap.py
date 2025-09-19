from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Callable, Optional

from web3 import Web3

from .config import Settings
from .pancake import (
    swap_exact_tokens_for_tokens,
    swap_exact_eth_for_tokens,
    swap_exact_tokens_for_eth,
)


@dataclass
class TwapParams:
    total_amount_wei: int
    slices: int
    interval_sec: int
    slippage_bps: int


def _run_twap(
    exec_once: Callable[[int], str],
    params: TwapParams,
    before_each: Optional[Callable[[int, int], None]] = None,
    after_each: Optional[Callable[[int, str], None]] = None,
):
    per_slice = params.total_amount_wei // params.slices
    rema = params.total_amount_wei - per_slice * (params.slices - 1)
    for i in range(params.slices):
        amount = per_slice if i < params.slices - 1 else rema
        if before_each:
            before_each(i + 1, amount)
        tx_hash = exec_once(amount)
        if after_each:
            after_each(i + 1, tx_hash)
        if i != params.slices - 1:
            time.sleep(params.interval_sec)


def twap_token_to_token(
    web3: Web3,
    settings: Settings,
    account,
    address: str,
    token_in: str,
    token_out: str,
    params: TwapParams,
) -> None:
    def do_once(amount_wei: int) -> str:
        return swap_exact_tokens_for_tokens(
            web3,
            settings,
            account,
            address,
            token_in,
            token_out,
            amount_wei,
            params.slippage_bps,
        )

    _run_twap(do_once, params)


def twap_bnb_to_token(
    web3: Web3,
    settings: Settings,
    address: str,
    token_out: str,
    params: TwapParams,
) -> None:
    def do_once(amount_wei: int) -> str:
        return swap_exact_eth_for_tokens(
            web3,
            settings,
            address,
            token_out,
            amount_wei,
            params.slippage_bps,
        )

    _run_twap(do_once, params)


def twap_token_to_bnb(
    web3: Web3,
    settings: Settings,
    address: str,
    token_in: str,
    params: TwapParams,
) -> None:
    def do_once(amount_wei: int) -> str:
        return swap_exact_tokens_for_eth(
            web3,
            settings,
            address,
            token_in,
            amount_wei,
            params.slippage_bps,
        )

    _run_twap(do_once, params)


