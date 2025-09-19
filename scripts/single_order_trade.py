from __future__ import annotations

from decimal import Decimal
import sys
from pathlib import Path

# 确保可从脚本目录运行：把项目根目录加入 sys.path
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from bsc_trader.config import load_settings
from bsc_trader.web3_client import create_web3, load_account
from bsc_trader.pancake_v3 import V3Config, exact_input_single_swap


# ========= 在下方填写你的交易参数 =========
# 交易类型: "token2token" | "bnb2token" | "token2bnb"
TRADE_TYPE = "token2token"

# 当 TRADE_TYPE 为 token2token 或 token2bnb 时，需要提供 token_in 地址
TOKEN_IN = "0x55d398326f99059fF775485246999027B3197955"  # 例如：BUSD 合约地址

# 当 TRADE_TYPE 为 token2token 或 bnb2token 时，需要提供 token_out 地址
TOKEN_OUT = "0x90869b3a42E399951bd5F5fF278B8CC5ee1Dc0fE"  # 例如：USDT 合约地址

# 交易数量，字符串格式，避免浮点精度问题
# - token2token/token2bnb: 以 token_in 的单位填写
# - bnb2token: 以 BNB 为单位填写
AMOUNT_IN = "1"

# token_in 的 decimals（仅在 token2token/token2bnb 有效）。常见代币为 18。
TOKEN_IN_DECIMALS = 18

# 滑点，基点（bps），如 50 代表 0.50%
SLIPPAGE_BPS = 50
# ========================================


def to_wei_by_decimals(amount_text: str, decimals: int) -> int:
    amount_dec = Decimal(amount_text)
    scale = Decimal(10) ** decimals
    return int((amount_dec * scale).quantize(Decimal(1)))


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
        amount_in_wei = to_wei_by_decimals(AMOUNT_IN, TOKEN_IN_DECIMALS)
        tx_hash = exact_input_single_swap(
            web3,
            settings,
            account,
            address,
            v3cfg,
            TOKEN_IN,
            TOKEN_OUT,
            amount_in_wei,
            SLIPPAGE_BPS,
            0,
        )
        print(tx_hash)
        return

    if trade_type == "bnb2token":
        if not TOKEN_OUT:
            raise ValueError("bnb2token 需要提供 TOKEN_OUT")
        amount_in_wei = to_wei_by_decimals(AMOUNT_IN, 18)
        # BNB 作为 native，V3 exactInputSingle 通过 value 传入，tokenIn=WBNB
        tx_hash = exact_input_single_swap(
            web3,
            settings,
            account,
            address,
            v3cfg,
            "0xBB4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c",
            TOKEN_OUT,
            amount_in_wei,
            SLIPPAGE_BPS,
            amount_in_wei,
        )
        print(tx_hash)
        return

    if trade_type == "token2bnb":
        if not TOKEN_IN:
            raise ValueError("token2bnb 需要提供 TOKEN_IN")
        amount_in_wei = to_wei_by_decimals(AMOUNT_IN, TOKEN_IN_DECIMALS)
        # token -> BNB: 使用 tokenIn=TOKEN_IN, tokenOut=WBNB；收到 WBNB（如需 BNB，请自行 unwrap）
        tx_hash = exact_input_single_swap(
            web3,
            settings,
            account,
            address,
            v3cfg,
            TOKEN_IN,
            "0xBB4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c",
            amount_in_wei,
            SLIPPAGE_BPS,
            0,
        )
        print(tx_hash)
        return

    raise ValueError("TRADE_TYPE 仅支持 token2token | bnb2token | token2bnb")


if __name__ == "__main__":
    main()


