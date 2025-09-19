from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import typer

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from bsc_trader.config import load_settings
from bsc_trader.web3_client import create_web3, load_account
from bsc_trader.pancake_v3 import V3Config
from bsc_trader.twap_v3 import (
    TwapV3Params,
    twap_token_to_token,
    twap_bnb_to_token,
    twap_token_to_bnb,
)

app = typer.Typer(add_completion=False, no_args_is_help=True)


def _build_v3cfg(settings) -> V3Config:
    if not (settings.v3_swap_router_address or settings.router_address):
        raise ValueError("请在 .env 中设置 V3_SWAP_ROUTER_ADDRESS 或 ROUTER_ADDRESS 为 V3 Router")
    if not settings.v3_quoter_address:
        raise ValueError("请在 .env 中设置 V3_QUOTER_ADDRESS（QuoterV2 地址）")
    return V3Config(
        router_address=settings.v3_swap_router_address or settings.router_address,
        quoter_address=settings.v3_quoter_address,
        fee_tier=settings.v3_fee_tier,
    )


@app.command()
def token2token(
    token_in: str = typer.Option(..., help="输入代币地址"),
    token_out: str = typer.Option(..., help="输出代币地址"),
    total_amount_in: str = typer.Option(..., help="总输入数量（token_in 单位）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals"),
    slices: int = typer.Option(5, help="切片数量"),
    interval_sec: int = typer.Option(30, help="每次间隔秒数"),
    slippage_bps: int = typer.Option(80, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    v3cfg = _build_v3cfg(settings)
    params = TwapV3Params(
        total_amount_in_text=total_amount_in,
        decimals=decimals,
        slices=slices,
        interval_sec=interval_sec,
        slippage_bps=slippage_bps,
    )
    for idx, tx_hash in twap_token_to_token(web3, settings, account, address, v3cfg, token_in, token_out, params):
        typer.echo(f"slice {idx}: {tx_hash}")


@app.command()
def bnb2token(
    token_out: str = typer.Option(..., help="输出代币地址"),
    total_amount_in: str = typer.Option(..., help="总输入 BNB"),
    slices: int = typer.Option(4, help="切片数量"),
    interval_sec: int = typer.Option(60, help="间隔秒数"),
    slippage_bps: int = typer.Option(80, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    v3cfg = _build_v3cfg(settings)
    params = TwapV3Params(
        total_amount_in_text=total_amount_in,
        decimals=18,
        slices=slices,
        interval_sec=interval_sec,
        slippage_bps=slippage_bps,
    )
    for idx, tx_hash in twap_bnb_to_token(web3, settings, account, address, v3cfg, token_out, params):
        typer.echo(f"slice {idx}: {tx_hash}")


@app.command()
def token2bnb(
    token_in: str = typer.Option(..., help="输入代币地址"),
    total_amount_in: str = typer.Option(..., help="总输入数量（token_in 单位）"),
    decimals: int = typer.Option(18, help="token_in 的 decimals"),
    slices: int = typer.Option(10, help="切片数量"),
    interval_sec: int = typer.Option(15, help="间隔秒数"),
    slippage_bps: int = typer.Option(80, help="滑点，基点 1/10000"),
):
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)
    v3cfg = _build_v3cfg(settings)
    params = TwapV3Params(
        total_amount_in_text=total_amount_in,
        decimals=decimals,
        slices=slices,
        interval_sec=interval_sec,
        slippage_bps=slippage_bps,
    )
    for idx, tx_hash in twap_token_to_bnb(web3, settings, account, address, v3cfg, token_in, params):
        typer.echo(f"slice {idx}: {tx_hash}")


if __name__ == "__main__":
    app()


