from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import typer
from web3 import Web3

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from bsc_trader.config import load_settings
from bsc_trader.web3_client import create_web3, load_account
from bsc_trader.pancake_v3 import V3Config, exact_input_single_swap

app = typer.Typer(add_completion=False, no_args_is_help=True)


def to_wei(amount_text: str, decimals: int) -> int:
    d = Decimal(amount_text)
    return int((d * (Decimal(10) ** decimals)).quantize(Decimal(1)))


@app.command()
def token2token(
    token_in: str = typer.Option(..., help="输入代币地址"),
    token_out: str = typer.Option(..., help="输出代币地址"),
    amount_in: str = typer.Option(..., help="输入数量（单位 token_in）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals"),
    fee_tier: int = typer.Option(None, help="V3 池费率（500/2500/10000），默认取 .env"),
    slippage_bps: int = typer.Option(50, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    v3cfg = V3Config(
        router_address=settings.v3_swap_router_address or settings.router_address,
        quoter_address=settings.v3_quoter_address or "",
        fee_tier=fee_tier or settings.v3_fee_tier,
    )
    amount_in_wei = to_wei(amount_in, decimals)
    tx_hash = exact_input_single_swap(
        web3, settings, account, address, v3cfg, token_in, token_out, amount_in_wei, slippage_bps, 0
    )
    typer.echo(tx_hash)


@app.command()
def bnb2token(
    token_out: str = typer.Option(..., help="输出代币地址"),
    amount_in: str = typer.Option(..., help="输入BNB数量（单位BNB）"),
    fee_tier: int = typer.Option(None, help="V3 池费率（500/2500/10000），默认取 .env"),
    slippage_bps: int = typer.Option(50, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    v3cfg = V3Config(
        router_address=settings.v3_swap_router_address or settings.router_address,
        quoter_address=settings.v3_quoter_address or "",
        fee_tier=fee_tier or settings.v3_fee_tier,
    )
    amount_in_wei = to_wei(amount_in, 18)
    tx_hash = exact_input_single_swap(
        web3,
        settings,
        account,
        address,
        v3cfg,
        "0xBB4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c",
        token_out,
        amount_in_wei,
        slippage_bps,
        amount_in_wei,
    )
    typer.echo(tx_hash)


@app.command()
def token2bnb(
    token_in: str = typer.Option(..., help="输入代币地址"),
    amount_in: str = typer.Option(..., help="输入数量（单位 token_in）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals"),
    fee_tier: int = typer.Option(None, help="V3 池费率（500/2500/10000），默认取 .env"),
    slippage_bps: int = typer.Option(50, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    v3cfg = V3Config(
        router_address=settings.v3_swap_router_address or settings.router_address,
        quoter_address=settings.v3_quoter_address or "",
        fee_tier=fee_tier or settings.v3_fee_tier,
    )
    amount_in_wei = to_wei(amount_in, decimals)
    tx_hash = exact_input_single_swap(
        web3,
        settings,
        account,
        address,
        v3cfg,
        token_in,
        "0xBB4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c",
        amount_in_wei,
        slippage_bps,
        0,
    )
    typer.echo(tx_hash)


if __name__ == "__main__":
    app()


