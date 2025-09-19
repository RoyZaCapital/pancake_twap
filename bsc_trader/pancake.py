from __future__ import annotations

import time
from dataclasses import dataclass
from typing import List, Optional, Tuple

from eth_utils import to_wei
from web3 import Web3

from .config import Settings


WBNB_ADDRESS = Web3.to_checksum_address("0xBB4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c")
MAX_UINT256 = (1 << 256) - 1


@dataclass
class Quote:
    amounts: List[int]
    path: List[str]


def load_router(web3: Web3, router_address: str):
    import json
    from pathlib import Path

    abi_path = Path(__file__).parent / "abis" / "pancake_router_v2.json"
    with open(abi_path, "r", encoding="utf-8") as f:
        abi = json.load(f)
    return web3.eth.contract(address=Web3.to_checksum_address(router_address), abi=abi)


def erc20_contract(web3: Web3, token_address: str):
    erc20_abi = [
        {
            "constant": False,
            "inputs": [
                {"name": "_spender", "type": "address"},
                {"name": "_value", "type": "uint256"},
            ],
            "name": "approve",
            "outputs": [{"name": "", "type": "bool"}],
            "type": "function",
        },
        {
            "constant": True,
            "inputs": [{"name": "_owner", "type": "address"}],
            "name": "balanceOf",
            "outputs": [{"name": "balance", "type": "uint256"}],
            "type": "function",
        },
        {
            "constant": True,
            "inputs": [],
            "name": "decimals",
            "outputs": [{"name": "", "type": "uint8"}],
            "type": "function",
        },
        {
            "constant": True,
            "inputs": [
                {"name": "_owner", "type": "address"},
                {"name": "_spender", "type": "address"},
            ],
            "name": "allowance",
            "outputs": [{"name": "remaining", "type": "uint256"}],
            "type": "function",
        },
    ]
    return web3.eth.contract(address=Web3.to_checksum_address(token_address), abi=erc20_abi)


def build_path(token_in: str, token_out: str) -> List[str]:
    token_in = Web3.to_checksum_address(token_in)
    token_out = Web3.to_checksum_address(token_out)
    if token_in == token_out:
        raise ValueError("token_in 与 token_out 不能相同")
    # 简单路径：若两者都非 WBNB，走 token_in -> WBNB -> token_out
    if token_in != WBNB_ADDRESS and token_out != WBNB_ADDRESS:
        return [token_in, WBNB_ADDRESS, token_out]
    return [token_in, token_out]


def get_quote(web3: Web3, router, amount_in_wei: int, token_in: str, token_out: str) -> Quote:
    path = build_path(token_in, token_out)
    amounts = router.functions.getAmountsOut(amount_in_wei, path).call()
    return Quote(amounts=amounts, path=path)


def _deadline(seconds: int = 120) -> int:
    return int(time.time()) + seconds


def ensure_allowance(
    web3: Web3,
    token: str,
    owner: str,
    spender: str,
    amount_wei: int,
    private_key: str,
    chain_id: int,
    approve_max: bool = True,
    zero_first_for_safety: bool = True,
) -> Optional[str]:
    if token == Web3.to_checksum_address(WBNB_ADDRESS):
        return None
    erc20 = erc20_contract(web3, token)
    current = erc20.functions.allowance(owner, spender).call()
    # 若已足够，跳过
    if current >= amount_wei:
        return None
    desired = MAX_UINT256 if approve_max else int(amount_wei)

    # 某些代币（如 USDT）要求先把 allowance 设为 0 再设为新值
    if zero_first_for_safety and current > 0 and desired > current:
        nonce = web3.eth.get_transaction_count(owner, 'pending')
        tx0 = erc20.functions.approve(spender, 0).build_transaction(
            {
                "from": owner,
                "nonce": nonce,
                "chainId": chain_id,
                "gas": 70000,
                "maxFeePerGas": web3.to_wei(2, "gwei"),
                "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
            }
        )
        signed0 = web3.eth.account.sign_transaction(tx0, private_key)
        tx_hash0 = web3.eth.send_raw_transaction(signed0.rawTransaction)
        web3.eth.wait_for_transaction_receipt(tx_hash0)

    nonce = web3.eth.get_transaction_count(owner, 'pending')
    tx = erc20.functions.approve(spender, desired).build_transaction(
        {
            "from": owner,
            "nonce": nonce,
            "chainId": chain_id,
            "gas": 120000,
            "maxFeePerGas": web3.to_wei(2, "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
        }
    )
    signed = web3.eth.account.sign_transaction(tx, private_key)
    tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction)
    return tx_hash.hex()


def swap_exact_tokens_for_tokens(
    web3: Web3,
    settings: Settings,
    account,
    address: str,
    token_in: str,
    token_out: str,
    amount_in_wei: int,
    slippage_bps: int = 50,
) -> str:
    router = load_router(web3, settings.router_address)
    quote = get_quote(web3, router, amount_in_wei, token_in, token_out)
    amount_out_wei = quote.amounts[-1]
    min_out = int(amount_out_wei * (10_000 - slippage_bps) / 10_000)

    approve_tx = ensure_allowance(
        web3,
        Web3.to_checksum_address(token_in),
        address,
        settings.router_address,
        amount_in_wei,
        settings.private_key,
        settings.chain_id,
    )
    if approve_tx:
        web3.eth.wait_for_transaction_receipt(approve_tx)

    nonce = web3.eth.get_transaction_count(address, 'pending')
    tx = router.functions.swapExactTokensForTokens(
        amount_in_wei, min_out, quote.path, address, _deadline()
    ).build_transaction(
        {
            "from": address,
            "nonce": nonce,
            "chainId": settings.chain_id,
            "gas": 350000,
            "maxFeePerGas": web3.to_wei(2, "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
        }
    )
    signed = web3.eth.account.sign_transaction(tx, settings.private_key)
    tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction)
    return tx_hash.hex()


def swap_exact_eth_for_tokens(
    web3: Web3,
    settings: Settings,
    address: str,
    token_out: str,
    amount_in_wei: int,
    slippage_bps: int = 50,
) -> str:
    router = load_router(web3, settings.router_address)
    path = [WBNB_ADDRESS, Web3.to_checksum_address(token_out)]
    amounts = router.functions.getAmountsOut(amount_in_wei, path).call()
    min_out = int(amounts[-1] * (10_000 - slippage_bps) / 10_000)

    nonce = web3.eth.get_transaction_count(address, 'pending')
    tx = router.functions.swapExactETHForTokens(
        min_out, path, address, _deadline()
    ).build_transaction(
        {
            "from": address,
            "nonce": nonce,
            "chainId": settings.chain_id,
            "value": amount_in_wei,
            "gas": 350000,
            "maxFeePerGas": web3.to_wei(2, "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
        }
    )
    signed = web3.eth.account.sign_transaction(tx, settings.private_key)
    tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction)
    return tx_hash.hex()


def swap_exact_tokens_for_eth(
    web3: Web3,
    settings: Settings,
    address: str,
    token_in: str,
    amount_in_wei: int,
    slippage_bps: int = 50,
) -> str:
    router = load_router(web3, settings.router_address)
    path = [Web3.to_checksum_address(token_in), WBNB_ADDRESS]
    amounts = router.functions.getAmountsOut(amount_in_wei, path).call()
    min_out = int(amounts[-1] * (10_000 - slippage_bps) / 10_000)

    approve_tx = ensure_allowance(
        web3,
        Web3.to_checksum_address(token_in),
        address,
        settings.router_address,
        amount_in_wei,
        settings.private_key,
        settings.chain_id,
    )
    if approve_tx:
        web3.eth.wait_for_transaction_receipt(approve_tx)

    nonce = web3.eth.get_transaction_count(address, 'pending')
    tx = router.functions.swapExactTokensForETH(
        amount_in_wei, min_out, path, address, _deadline()
    ).build_transaction(
        {
            "from": address,
            "nonce": nonce,
            "chainId": settings.chain_id,
            "gas": 350000,
            "maxFeePerGas": web3.to_wei(2, "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
        }
    )
    signed = web3.eth.account.sign_transaction(tx, settings.private_key)
    tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction)
    return tx_hash.hex()


