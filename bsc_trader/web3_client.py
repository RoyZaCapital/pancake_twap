from __future__ import annotations

from typing import Optional

from web3 import Web3
from web3.middleware import geth_poa_middleware


def create_web3(rpc_url: str) -> Web3:
    web3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 30}))
    # BSC 采用 PoSA，需要注入 geth POA 中间件
    web3.middleware_onion.inject(geth_poa_middleware, layer=0)
    if not web3.is_connected():
        raise RuntimeError("无法连接到 BSC RPC")
    return web3


def load_account(web3: Web3, private_key: str, wallet_address: Optional[str] = None):
    account = web3.eth.account.from_key(private_key)
    address = wallet_address or account.address
    if Web3.to_checksum_address(address) != account.address:
        # 如果传入了不同格式的地址，统一校验和
        address = Web3.to_checksum_address(address)
    return account, address


