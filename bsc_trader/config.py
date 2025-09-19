from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


@dataclass
class Settings:
    rpc_url: str
    private_key: str
    wallet_address: Optional[str]
    router_address: str  # 当前主用路由（V2 或 V3/SmartRouter）
    chain_id: int = 56  # BSC mainnet
    v3_quoter_address: Optional[str] = None
    v3_fee_tier: int = 2500  # 默认 0.25%
    v2_router_address: str = "0x10ED43C718714eb63d5aA57B78B54704E256024E"
    v3_swap_router_address: Optional[str] = None


def load_settings() -> Settings:
    load_dotenv()

    rpc_url = os.getenv("BSC_RPC_URL", "").strip()
    private_key = os.getenv("PRIVATE_KEY", "").strip()
    wallet_address = os.getenv("WALLET_ADDRESS", "").strip() or None
    router_address = os.getenv(
        "ROUTER_ADDRESS",
        "0x10ED43C718714eb63d5aA57B78B54704E256024E",
    ).strip()
    v3_quoter_address = os.getenv("V3_QUOTER_ADDRESS", "").strip() or None
    v3_fee_tier_str = os.getenv("V3_FEE_TIER", "2500").strip()
    try:
        v3_fee_tier = int(v3_fee_tier_str)
    except Exception:
        v3_fee_tier = 2500
    v2_router_address = os.getenv(
        "V2_ROUTER_ADDRESS",
        "0x10ED43C718714eb63d5aA57B78B54704E256024E",
    ).strip()
    v3_swap_router_address = os.getenv("V3_SWAP_ROUTER_ADDRESS", "").strip() or None

    if not rpc_url:
        raise ValueError("BSC_RPC_URL 不能为空")
    if not private_key:
        raise ValueError("PRIVATE_KEY 不能为空")

    return Settings(
        rpc_url=rpc_url,
        private_key=private_key,
        wallet_address=wallet_address,
        router_address=router_address,
        v3_quoter_address=v3_quoter_address,
        v3_fee_tier=v3_fee_tier,
        v2_router_address=v2_router_address,
        v3_swap_router_address=v3_swap_router_address,
    )


