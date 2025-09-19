from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import typer
from web3 import Web3

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
sys.path.append(str(PROJECT_ROOT))

from bsc_trader.config import load_settings
from bsc_trader.web3_client import create_web3, load_account
from bsc_trader.pancake import (
    swap_exact_tokens_for_tokens,
    swap_exact_eth_for_tokens,
    swap_exact_tokens_for_eth,
)

app = typer.Typer(add_completion=False, no_args_is_help=True)


def to_wei_amount(web3: Web3, amount: Decimal, decimals: int) -> int:
    scale = Decimal(10) ** decimals
    return int((amount * scale).quantize(Decimal(1)))


@app.command()
def token2token(
    token_in: str = typer.Option(..., help="输入代币地址"),
    token_out: str = typer.Option(..., help="输出代币地址"),
    amount_in: str = typer.Option(..., help="输入数量（以 token_in 的单位）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals（默认18）"),
    slippage_bps: int = typer.Option(50, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    amount_dec = Decimal(amount_in)
    amount_in_wei = to_wei_amount(web3, amount_dec, decimals)
    tx_hash = swap_exact_tokens_for_tokens(
        web3, settings, account, address, token_in, token_out, amount_in_wei, slippage_bps
    )
    typer.echo(tx_hash)


@app.command()
def bnb2token(
    token_out: str = typer.Option(..., help="输出代币地址"),
    amount_in: str = typer.Option(..., help="输入BNB数量（单位BNB）"),
    slippage_bps: int = typer.Option(50, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    _, address = load_account(web3, settings.private_key, settings.wallet_address)
    amount_dec = Decimal(amount_in)
    amount_in_wei = int(amount_dec * Decimal(10**18))
    tx_hash = swap_exact_eth_for_tokens(
        web3, settings, address, token_out, amount_in_wei, slippage_bps
    )
    typer.echo(tx_hash)


@app.command()
def token2bnb(
    token_in: str = typer.Option(..., help="输入代币地址"),
    amount_in: str = typer.Option(..., help="输入数量（以 token_in 的单位）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals（默认18）"),
    slippage_bps: int = typer.Option(50, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    _, address = load_account(web3, settings.private_key, settings.wallet_address)
    amount_dec = Decimal(amount_in)
    amount_in_wei = to_wei_amount(web3, amount_dec, decimals)
    tx_hash = swap_exact_tokens_for_eth(
        web3, settings, address, token_in, amount_in_wei, slippage_bps
    )
    typer.echo(tx_hash)


if __name__ == "__main__":
    app()


