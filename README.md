## BSC Trader

一个用于在 BSC 链上通过 PancakeSwap 下单与执行 TWAP 策略的 Python 工具集。

### 功能
- 一次性下单（V3/V2）：支持 Token->Token、BNB->Token、Token->BNB
- TWAP 分批下单：按切片数量与时间间隔拆分大单

### 一键安装
```bash
bash scripts/install.sh
# 确保 $HOME/.local/bin 在 PATH 中
```

### 配置环境变量
复制 `.env.example` 为 `.env` 并填写：
```
BSC_RPC_URL=https://bsc-dataseed.binance.org
PRIVATE_KEY=0x你的私钥
WALLET_ADDRESS=0x与你私钥对应的地址
V3_SWAP_ROUTER_ADDRESS=0x1b81D678ffb9C0263b24A97847620C99d213eB14
V3_QUOTER_ADDRESS=0xB048Bbc1Ee6b733FFfCFb9e9CeF7375518e25997
V3_FEE_TIER=2500
```

### 快速使用（一次性下单 - V3）
```bash
bsc-order-v3 --help
bsc-order-v3 token2token --token-in 0x... --token-out 0x... --amount-in 1 --decimals 18 --slippage-bps 50
```

### 快速使用（TWAP - V3）
CLI 方式：
```bash
bsc-twap-v3 token2token --token-in 0x... --token-out 0x... \
  --total-amount-in 10 --decimals 18 --slices 5 --interval-sec 30 --slippage-bps 80
```

脚本方式（可直接编辑参数）：`scripts/my_twap_v3.py`
- 打开文件顶部，填写以下参数：
  - TRADE_TYPE: token2token | bnb2token | token2bnb
  - TOKEN_IN / TOKEN_OUT
  - TOTAL_AMOUNT_IN（字符串）
  - TOKEN_IN_DECIMALS（token2token/token2bnb 时）
  - SLICES、INTERVAL_SEC、SLIPPAGE_BPS
- 运行：
```bash
bsc-run /home/zeroalpha/bsc-trader/scripts/my_twap_v3.py
```

### 注意事项
- 首次交易会自动授权（approve），后续分批不会重复授权（额度不足时除外）。
- 卖出将收到 WBNB（如需原生 BNB 可另行 unwrap）。
- 生产前请用小额验证参数与流程。


