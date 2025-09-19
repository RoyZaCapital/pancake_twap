from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from web3 import Web3

from .config import Settings
from .pancake import load_router as load_v2_router, build_path as build_v2_path, ensure_allowance


WBNB_ADDRESS = Web3.to_checksum_address("0xBB4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c")


def _deadline(seconds: int = 120) -> int:
    return int(time.time()) + seconds


def _load_abi(name: str):
    abi_path = Path(__file__).parent / "abis" / "v3" / name
    with open(abi_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_router(web3: Web3, router_address: str):
    return web3.eth.contract(address=Web3.to_checksum_address(router_address), abi=_load_abi("ISwapRouter.json"))


def load_quoter(web3: Web3, quoter_address: str):
    return web3.eth.contract(address=Web3.to_checksum_address(quoter_address), abi=_load_abi("QuoterV2.json"))


@dataclass
class V3Config:
    router_address: str
    quoter_address: str
    fee_tier: int  # 500=0.05%, 2500=0.25%, 10000=1%


def exact_input_single_quote(
    web3: Web3,
    quoter,
    token_in: str,
    token_out: str,
    fee_tier: int,
    amount_in_wei: int,
) -> int:
    params = (
        Web3.to_checksum_address(token_in),
        Web3.to_checksum_address(token_out),
        fee_tier,
        Web3.to_checksum_address("0x0000000000000000000000000000000000000000"),
        amount_in_wei,
        0,
    )
    amount_out, _, _, _ = quoter.functions.quoteExactInputSingle(params).call({"value": 0})
    return int(amount_out)


def exact_input_single_swap(
    web3: Web3,
    settings: Settings,
    account,
    address: str,
    v3cfg: V3Config,
    token_in: str,
    token_out: str,
    amount_in_wei: int,
    slippage_bps: int = 50,
    value_wei: int = 0,
) -> str:
    router_addr = v3cfg.router_address or settings.v3_swap_router_address or settings.router_address
    router = load_router(web3, router_addr)
    quoter = load_quoter(web3, v3cfg.quoter_address)

    # 优先用 V3 Quoter 报价，失败则回退到 V2 getAmountsOut
    try:
        amount_out = exact_input_single_quote(web3, quoter, token_in, token_out, v3cfg.fee_tier, amount_in_wei)
    except Exception:
        v2_router = load_v2_router(web3, settings.v2_router_address)
        path = build_v2_path(token_in, token_out)
        amounts = v2_router.functions.getAmountsOut(amount_in_wei, path).call()
        amount_out = int(amounts[-1])
    min_out = int(amount_out * (10_000 - slippage_bps) / 10_000)

    params = (
        Web3.to_checksum_address(token_in),
        Web3.to_checksum_address(token_out),
        int(v3cfg.fee_tier),
        Web3.to_checksum_address(address),
        int(_deadline()),
        int(amount_in_wei),
        int(min_out),
        0,
    )

    # 处理授权（仅当 token_in 非 WBNB/native）
    if value_wei == 0:
        approve_tx = ensure_allowance(
            web3,
            Web3.to_checksum_address(token_in),
            address,
            v3cfg.router_address,
            amount_in_wei,
            settings.private_key,
            settings.chain_id,
            approve_max=True,
            zero_first_for_safety=True,
        )
        if approve_tx:
            web3.eth.wait_for_transaction_receipt(approve_tx)

    nonce = web3.eth.get_transaction_count(address, "pending")
    tx = router.functions.exactInputSingle(params).build_transaction(
        {
            "from": address,
            "nonce": nonce,
            "chainId": settings.chain_id,
            "value": int(value_wei),
            "gas": 500000,
            "maxFeePerGas": web3.to_wei(2, "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
        }
    )
    signed = web3.eth.account.sign_transaction(tx, settings.private_key)
    tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction)
    return tx_hash.hex()


