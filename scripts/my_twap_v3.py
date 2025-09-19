from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path


# 确保可从脚本目录运行：把项目根目录加入 sys.path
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


# ========= 在下方填写你的 TWAP 参数 =========
# 交易类型: "token2token" | "bnb2token" | "token2bnb"
TRADE_TYPE = "token2token"

# 当 TRADE_TYPE 为 token2token 或 token2bnb 时，需要提供 token_in 地址
TOKEN_IN = "0x55d398326f99059fF775485246999027B3197955"

# 当 TRADE_TYPE 为 token2token 或 bnb2token 时，需要提供 token_out 地址
TOKEN_OUT = "0x90869b3a42E399951bd5F5fF278B8CC5ee1Dc0fE"

# 总输入数量（字符串，避免浮点精度问题）
# - token2token/token2bnb: 以 token_in 的单位填写
# - bnb2token: 以 BNB 为单位填写
TOTAL_AMOUNT_IN = "0.5"

# token_in 的 decimals（仅在 token2token/token2bnb 有效）。常见代币为 18。
TOKEN_IN_DECIMALS = 18

# TWAP 切片数量与间隔
SLICES = 5
INTERVAL_SEC = 2

# 滑点，基点（bps），如 80 代表 0.80%
SLIPPAGE_BPS = 50
# ===========================================


def main() -> None:
    settings = load_settings()
    web3 = create_web3(settings.rpc_url)
    account, address = load_account(web3, settings.private_key, settings.wallet_address)

    # 校验 V3 配置
    if not (settings.v3_swap_router_address or settings.router_address):
        raise ValueError("请在 .env 中设置 V3_SWAP_ROUTER_ADDRESS 或 ROUTER_ADDRESS 为 V3 Router")
    if not settings.v3_quoter_address:
        raise ValueError("请在 .env 中设置 V3_QUOTER_ADDRESS（QuoterV2 地址）")

    v3cfg = V3Config(
        router_address=settings.v3_swap_router_address or settings.router_address,
        quoter_address=settings.v3_quoter_address,
        fee_tier=settings.v3_fee_tier,
    )

    trade_type = TRADE_TYPE.lower().strip()
    if trade_type == "token2token":
        if not TOKEN_IN or not TOKEN_OUT:
            raise ValueError("token2token 需要提供 TOKEN_IN 与 TOKEN_OUT")
        params = TwapV3Params(
            total_amount_in_text=TOTAL_AMOUNT_IN,
            decimals=TOKEN_IN_DECIMALS,
            slices=SLICES,
            interval_sec=INTERVAL_SEC,
            slippage_bps=SLIPPAGE_BPS,
        )
        for idx, tx_hash in twap_token_to_token(
            web3, settings, account, address, v3cfg, TOKEN_IN, TOKEN_OUT, params
        ):
            print(f"slice {idx}: {tx_hash}")
        return

    if trade_type == "bnb2token":
        if not TOKEN_OUT:
            raise ValueError("bnb2token 需要提供 TOKEN_OUT")
        params = TwapV3Params(
            total_amount_in_text=TOTAL_AMOUNT_IN,
            decimals=18,
            slices=SLICES,
            interval_sec=INTERVAL_SEC,
            slippage_bps=SLIPPAGE_BPS,
        )
        for idx, tx_hash in twap_bnb_to_token(
            web3, settings, account, address, v3cfg, TOKEN_OUT, params
        ):
            print(f"slice {idx}: {tx_hash}")
        return

    if trade_type == "token2bnb":
        if not TOKEN_IN:
            raise ValueError("token2bnb 需要提供 TOKEN_IN")
        params = TwapV3Params(
            total_amount_in_text=TOTAL_AMOUNT_IN,
            decimals=TOKEN_IN_DECIMALS,
            slices=SLICES,
            interval_sec=INTERVAL_SEC,
            slippage_bps=SLIPPAGE_BPS,
        )
        for idx, tx_hash in twap_token_to_bnb(
            web3, settings, account, address, v3cfg, TOKEN_IN, params
        ):
            print(f"slice {idx}: {tx_hash}")
        return

    raise ValueError("TRADE_TYPE 仅支持 token2token | bnb2token | token2bnb")


if __name__ == "__main__":
    main()


