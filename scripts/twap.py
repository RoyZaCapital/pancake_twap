from __future__ import annotations

import sys
import time
from decimal import Decimal
from pathlib import Path

import typer
from web3 import Web3

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
sys.path.append(str(PROJECT_ROOT))

from bsc_trader.config import load_settings
from bsc_trader.web3_client import create_web3, load_account
from bsc_trader.twap import TwapParams, twap_token_to_token, twap_bnb_to_token, twap_token_to_bnb

app = typer.Typer(add_completion=False, no_args_is_help=True)


def to_wei_amount(amount: Decimal, decimals: int) -> int:
    return int((amount * (Decimal(10) ** decimals)).quantize(Decimal(1)))


@app.command()
def token2token(
    token_in: str = typer.Option(..., help="输入代币地址"),
    token_out: str = typer.Option(..., help="输出代币地址"),
    total_amount_in: str = typer.Option(..., help="总输入数量（token_in 单位）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals（默认18）"),
    slices: int = typer.Option(5, help="切片数量"),
    interval_sec: int = typer.Option(30, help="每次下单间隔秒数"),
    slippage_bps: int = typer.Option(80, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    total_dec = Decimal(total_amount_in)
    total_wei = to_wei_amount(total_dec, decimals)
    params = TwapParams(total_amount_wei=total_wei, slices=slices, interval_sec=interval_sec, slippage_bps=slippage_bps)
    twap_token_to_token(web3, settings, account, address, token_in, token_out, params)


@app.command()
def bnb2token(
    token_out: str = typer.Option(..., help="输出代币地址"),
    total_amount_in: str = typer.Option(..., help="总输入 BNB 数量（单位BNB）"),
    slices: int = typer.Option(4, help="切片数量"),
    interval_sec: int = typer.Option(60, help="间隔秒数"),
    slippage_bps: int = typer.Option(80, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    _, address = load_account(web3, settings.private_key, settings.wallet_address)
    total_dec = Decimal(total_amount_in)
    total_wei = int(total_dec * Decimal(10**18))
    params = TwapParams(total_amount_wei=total_wei, slices=slices, interval_sec=interval_sec, slippage_bps=slippage_bps)
    twap_bnb_to_token(web3, settings, address, token_out, params)


@app.command()
def token2bnb(
    token_in: str = typer.Option(..., help="输入代币地址"),
    total_amount_in: str = typer.Option(..., help="总输入数量（token_in 单位）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals（默认18）"),
    slices: int = typer.Option(10, help="切片数量"),
    interval_sec: int = typer.Option(15, help="间隔秒数"),
    slippage_bps: int = typer.Option(80, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    _, address = load_account(web3, settings.private_key, settings.wallet_address)
    total_dec = Decimal(total_amount_in)
    total_wei = to_wei_amount(total_dec, decimals)
    params = TwapParams(total_amount_wei=total_wei, slices=slices, interval_sec=interval_sec, slippage_bps=slippage_bps)
    twap_token_to_bnb(web3, settings, address, token_in, params)


if __name__ == "__main__":
    app()


