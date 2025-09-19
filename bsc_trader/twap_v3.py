from __future__ import annotations

import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Optional

from web3 import Web3

from .config import Settings
from .pancake_v3 import V3Config, exact_input_single_swap


WBNB_ADDRESS = Web3.to_checksum_address("0xBB4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c")


@dataclass
class TwapV3Params:
    total_amount_in_text: str
    decimals: int
    slices: int
    interval_sec: int
    slippage_bps: int


def _to_wei(amount_text: str, decimals: int) -> int:
    d = Decimal(amount_text)
    return int((d * (Decimal(10) ** decimals)).quantize(Decimal(1)))


def _split_amounts(total_wei: int, slices: int):
    base = total_wei // slices
    parts = [base] * slices
    remain = total_wei - base * slices
    if remain > 0:
        parts[-1] += remain
    return parts


def twap_token_to_token(
    web3: Web3,
    settings: Settings,
    account,
    address: str,
    v3cfg: V3Config,
    token_in: str,
    token_out: str,
    params: TwapV3Params,
):
    total_wei = _to_wei(params.total_amount_in_text, params.decimals)
    amounts = _split_amounts(total_wei, params.slices)
    for idx, amount in enumerate(amounts, 1):
        tx_hash = exact_input_single_swap(
            web3,
            settings,
            account,
            address,
            v3cfg,
            token_in,
            token_out,
            amount,
            params.slippage_bps,
            0,
        )
        yield idx, tx_hash
        if idx != len(amounts):
            time.sleep(params.interval_sec)


def twap_bnb_to_token(
    web3: Web3,
    settings: Settings,
    account,
    address: str,
    v3cfg: V3Config,
    token_out: str,
    params: TwapV3Params,
):
    total_wei = _to_wei(params.total_amount_in_text, 18)
    amounts = _split_amounts(total_wei, params.slices)
    for idx, amount in enumerate(amounts, 1):
        tx_hash = exact_input_single_swap(
            web3,
            settings,
            account,
            address,
            v3cfg,
            WBNB_ADDRESS,
            token_out,
            amount,
            params.slippage_bps,
            amount,
        )
        yield idx, tx_hash
        if idx != len(amounts):
            time.sleep(params.interval_sec)


def twap_token_to_bnb(
    web3: Web3,
    settings: Settings,
    account,
    address: str,
    v3cfg: V3Config,
    token_in: str,
    params: TwapV3Params,
):
    total_wei = _to_wei(params.total_amount_in_text, params.decimals)
    amounts = _split_amounts(total_wei, params.slices)
    for idx, amount in enumerate(amounts, 1):
        tx_hash = exact_input_single_swap(
            web3,
            settings,
            account,
            address,
            v3cfg,
            token_in,
            WBNB_ADDRESS,
            amount,
            params.slippage_bps,
            0,
        )
        yield idx, tx_hash
        if idx != len(amounts):
            time.sleep(params.interval_sec)


