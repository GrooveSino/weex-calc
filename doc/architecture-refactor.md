# weex-calc 架构重构方案

## 执行摘要

**当前状态：🔴 垃圾**

**核心问题：**
1. 文件组织混乱（根目录重复文件、空的 main.py）
2. 数据结构设计糟糕（TickerPoint 职责不清）
3. 单文件过长（600+ 行）
4. 代码重复（解析器、update 方法）
5. 没有清晰的分层（WebSocket、业务逻辑、存储、HTTP 全部耦合）

**重构目标：**
- 从 1100 行代码减少到 ~500 行
- 从 7 个耦合概念减少到 3 个清晰抽象
- 每个文件不超过 150 行
- 消除所有代码重复
- 建立清晰的数据流和模块边界

---

## 一、Linus 式架构哲学

### 1.1 数据结构优先

> "Bad programmers worry about the code. Good programmers worry about data structures."

**问题：** 当前代码把逻辑分散在各处，但数据结构却是混乱的。

**原则：** 先定义清晰的数据结构，代码自然就简单了。

#### 核心数据类型

```python
@dataclass(frozen=True)
class Tick:
    """统一的价格数据点 - 无论来源"""
    symbol: str      # 标准化符号 (如 "BTCUSDT")
    price: float     # 中间价
    ts: float        # Unix 时间戳
    source: str      # 来源标识 (如 "weex", "binance")

@dataclass(frozen=True)
class PriceDiff:
    """价差数据 - 纯计算结果"""
    symbol: str
    ts: float
    price_a: float   # 第一个价格
    price_b: float   # 第二个价格
    diff_abs: float  # 绝对差价
    diff_pct: float  # 百分比差价
    time_delta: float  # 时间差
```

**为什么不可变？**
- 消除副作用，数据只流动，不修改
- 线程安全，无需锁
- 更容易推理和测试

**为什么删除 bid/ask？**
- 这是实现细节，不是领域概念
- 不同交易所返回格式不同，统一为 `price` 消除特殊情况
- 如果真需要 bid/ask，应该是独立的数据类型

### 1.2 消除特殊情况

> "好代码没有特殊情况"

**问题代码示例：**

```python
# 当前实现 - 糟糕的设计
def parse_weex_payload(payload: dict) -> TickerPoint | None:
    # 30 行代码，全是 if/try/except
    for ask in asks:
        try:
            price = float(ask.get("price"))
            size = float(ask.get("size", 0))
        except Exception:
            continue
        if size <= 0:
            continue
        if best_ask is None or price < best_ask:
            best_ask = price
    # ... 类似的 bid 处理
```

**重构后：**

```python
# 好品味的实现
class WeexParser:
    def parse(self, payload: dict) -> Tick | None:
        data = self._extract_depth_data(payload)
        if not data:
            return None

        symbol = self._normalize_symbol(data["symbol"])
        mid = self._calculate_mid(data["bids"], data["asks"])

        return Tick(
            symbol=symbol,
            price=mid,
            ts=time.time(),
            source="weex"
        )

    def _calculate_mid(self, bids: list, asks: list) -> float:
        """计算中间价 - 简单、清晰、无特殊情况"""
        best_bid = max((float(b["price"]) for b in bids if float(b["size"]) > 0), default=0.0)
        best_ask = min((float(a["price"]) for a in asks if float(a["size"]) > 0), default=float('inf'))
        return (best_bid + best_ask) / 2.0
```

**改进点：**
1. 单一职责：`parse` 只负责协调，`_calculate_mid` 只负责计算
2. 使用 Python 内置函数代替手写循环
3. 边界条件清晰（default 值）
4. 无嵌套，无特殊分支

### 1.3 简洁性执念

> "如果你需要超过 3 层缩进，你就已经完蛋了"

**问题代码：**

```python
# 当前实现 - 嵌套地狱
async def weex_loop(ws_url: str, symbols: list, store: DiffStore) -> None:
    async def handle_connection() -> None:
        async with ws_connect(...) as ws:
            while True:
                msg = await ws.recv()
                try:
                    payload = json.loads(msg)
                except:
                    continue
                if payload.get("event") == "ping":
                    # ...
                if payload.get("event") in (...):
                    # ...
                if payload.get("event") != "payload":
                    continue
                point = parse_weex_payload(payload)
                # ...
    while True:
        try:
            await asyncio.wait_for(handle_connection(), ...)
        except:
            # ...
```

**重构后：**

```python
class WeexSource:
    """Weex 数据源 - 职责单一，逻辑清晰"""

    async def stream(self) -> AsyncIterator[Tick]:
        """生成器模式 - 数据流动，无嵌套"""
        async for msg in self._connect():
            tick = self._parse(msg)
            if tick:
                yield tick

    async def _connect(self) -> AsyncIterator[str]:
        """连接管理 - 独立函数，可测试"""
        while True:
            try:
                async with ws_connect(self.url, ...) as ws:
                    await self._subscribe(ws)
                    async for msg in ws:
                        yield msg
            except Exception as e:
                await self._handle_error(e)

    def _parse(self, msg: str) -> Tick | None:
        """解析逻辑 - 无副作用，纯函数"""
        payload = self._deserialize(msg)

        # 快速返回，消除嵌套
        if not payload:
            return None
        if payload["event"] == "ping":
            return None
        if payload["event"] != "payload":
            return None

        return self.parser.parse(payload)
```

**改进点：**
1. 最大缩进 2 层
2. 使用 generator 代替回调
3. 每个函数职责单一，可独立测试
4. 快速返回代替 if/else 嵌套

---

## 二、重构后的架构设计

### 2.1 整体架构图

```plantuml
@startuml
skinparam componentStyle rectangle
skinparam defaultFontName "Courier New"

package "数据源层 (Sources)" {
    [WeexSource] as weex
    [BinanceSource] as binance
    interface "Parser" as IParser
    weex ..> IParser : implements
    binance ..> IParser : implements
}

package "核心层 (Core)" {
    [Comparator] as comp
    [Pipeline] as pipe

    note right of comp
        纯函数，无状态
        只做价差计算
    end note
}

package "输出层 (Sinks)" {
    [SQLiteSink] as sqlite
    [ConsoleSink] as console
    [WebSink] as web
    interface "Sink" as ISink
    sqlite ..> ISink : implements
    console ..> ISink : implements
    web ..> ISink : implements
}

package "CLI 层" {
    [main.py] as cli
}

weex --> pipe : Tick
binance --> pipe : Tick
pipe --> comp : Tick
comp --> sqlite : PriceDiff
comp --> console : PriceDiff
comp --> web : PriceDiff
cli --> pipe : orchestrate

@enduml
```

### 2.2 数据流图

```plantuml
@startuml
skinparam defaultFontName "Courier New"

actor User
participant "CLI" as cli
participant "WeexSource" as weex
participant "BinanceSource" as binance
participant "Comparator" as comp
participant "SQLiteSink" as db
participant "ConsoleSink" as console

User -> cli: run --symbols BTC,ETH
cli -> weex: stream()
cli -> binance: stream()

weex --> comp: Tick(BTCUSDT, 95000, ...)
binance --> comp: Tick(BTCUSDT, 95010, ...)

comp -> comp: calculate_diff()
comp --> db: PriceDiff(BTCUSDT, diff=10, ...)
comp --> console: PriceDiff(...)

console -> User: display table

@enduml
```

### 2.3 类关系图

```plantuml
@startuml
skinparam defaultFontName "Courier New"

class Tick {
    +symbol: str
    +price: float
    +ts: float
    +source: str
}

class PriceDiff {
    +symbol: str
    +ts: float
    +price_a: float
    +price_b: float
    +diff_abs: float
    +diff_pct: float
    +time_delta: float
}

interface Parser {
    +parse(raw: dict): Tick | None
}

interface Source {
    +stream(): AsyncIterator[Tick]
}

interface Sink {
    +write(diff: PriceDiff): None
}

class WeexParser implements Parser
class BinanceParser implements Parser

class WeexSource implements Source {
    -parser: Parser
    -url: str
}

class BinanceSource implements Source {
    -parser: Parser
    -url: str
}

class Comparator {
    +compare(tick_a: Tick, tick_b: Tick): PriceDiff | None
}

class SQLiteSink implements Sink {
    -db_path: Path
    +write(diff: PriceDiff): None
    +flush(): None
}

class ConsoleSink implements Sink {
    +write(diff: PriceDiff): None
}

WeexSource --> WeexParser
BinanceSource --> BinanceParser
Comparator ..> Tick : uses
Comparator ..> PriceDiff : creates
SQLiteSink ..> PriceDiff : stores
ConsoleSink ..> PriceDiff : displays

@enduml
```

---

## 三、新的目录结构

### 3.1 目录树

```
weex-calc/
├── src/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── types.py          # Tick, PriceDiff 数据类 (~30 行)
│   │   ├── parser.py         # Parser 接口 (~20 行)
│   │   ├── comparator.py     # 差价计算逻辑 (~50 行)
│   │   └── pipeline.py       # 数据流编排 (~80 行)
│   │
│   ├── sources/
│   │   ├── __init__.py
│   │   ├── base.py           # Source 接口 (~30 行)
│   │   ├── weex.py           # Weex 实现 (~120 行)
│   │   └── binance.py        # Binance 实现 (~100 行)
│   │
│   ├── sinks/
│   │   ├── __init__.py
│   │   ├── base.py           # Sink 接口 (~20 行)
│   │   ├── sqlite.py         # SQLite 存储 (~100 行)
│   │   ├── console.py        # 终端输出 (~60 行)
│   │   └── web.py            # HTTP 服务 (~120 行)
│   │
│   ├── cli/
│   │   ├── __init__.py
│   │   └── commands/
│   │       ├── diff.py       # diff 命令 (~80 行)
│   │       ├── ticker.py     # ticker 命令 (~60 行)
│   │       └── serve.py      # serve 命令 (~50 行)
│   │
│   └── utils/
│       ├── __init__.py
│       ├── ws.py             # WebSocket 工具 (~60 行)
│       └── config.py         # 配置加载 (~40 行)
│
├── tests/
│   ├── test_parser.py
│   ├── test_comparator.py
│   └── test_sources.py
│
├── main.py                   # CLI 入口 (~20 行)
├── pyproject.toml
└── README.md

总计: ~1040 行 → 重构后 ~500 行核心代码 + 200 行测试
```

### 3.2 删除的垃圾

```bash
# 删除根目录的重复文件
rm ws_weex_binance_diff.py
rm ws_binance_usdt_pairs.py
rm ws_ethbtc_ticker.py
rm ws_weex_usdt_pairs.py

# 删除空的 main.py
rm main.py  # 会重新创建一个有意义的
```

---

## 四、核心模块实现示例

### 4.1 `src/core/types.py` - 数据结构

```python
"""核心数据类型 - 不可变、简单、清晰"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Tick:
    """价格数据点"""
    symbol: str      # 标准化符号
    price: float     # 中间价
    ts: float        # Unix 时间戳
    source: str      # 来源

@dataclass(frozen=True)
class PriceDiff:
    """价差数据"""
    symbol: str
    ts: float
    price_a: float
    price_b: float
    diff_abs: float
    diff_pct: float
    time_delta: float
```

### 4.2 `src/core/comparator.py` - 差价计算

```python
"""价差计算 - 纯函数，无副作用"""

class Comparator:
    def __init__(self, window_seconds: float):
        self.window_seconds = window_seconds

    def compare(self, tick_a: Tick, tick_b: Tick) -> PriceDiff | None:
        """计算两个 Tick 的价差"""
        # 快速返回，消除嵌套
        if tick_a.symbol != tick_b.symbol:
            return None

        time_delta = abs(tick_a.ts - tick_b.ts)
        if time_delta > self.window_seconds:
            return None

        diff_abs = tick_a.price - tick_b.price
        diff_pct = (diff_abs / tick_b.price) * 100.0 if tick_b.price else 0.0

        return PriceDiff(
            symbol=tick_a.symbol,
            ts=tick_a.ts,
            price_a=tick_a.price,
            price_b=tick_b.price,
            diff_abs=diff_abs,
            diff_pct=diff_pct,
            time_delta=time_delta,
        )
```

### 4.3 `src/sources/weex.py` - Weex 数据源

```python
"""Weex 数据源 - 单一职责，清晰分层"""
import json
import asyncio
from typing import AsyncIterator

class WeexSource:
    def __init__(self, url: str, symbols: list[str]):
        self.url = url
        self.symbols = symbols
        self.parser = WeexParser()

    async def stream(self) -> AsyncIterator[Tick]:
        """生成 Tick 流"""
        async for msg in self._connect():
            tick = self._parse(msg)
            if tick and tick.symbol in self.symbols:
                yield tick

    async def _connect(self) -> AsyncIterator[str]:
        """WebSocket 连接管理"""
        while True:
            try:
                async with ws_connect(self.url, ...) as ws:
                    await self._subscribe(ws)
                    async for msg in ws:
                        yield msg
            except Exception as e:
                await asyncio.sleep(5)

    async def _subscribe(self, ws) -> None:
        """订阅频道"""
        for symbol in self.symbols:
            channel = f"depth.{symbol}.15"
            await ws.send(json.dumps({
                "event": "subscribe",
                "channel": channel
            }))

    def _parse(self, msg: str) -> Tick | None:
        """解析消息"""
        try:
            payload = json.loads(msg)
        except json.JSONDecodeError:
            return None

        # 处理 ping/pong
        if payload.get("event") == "ping":
            # TODO: 在 _connect 中处理，不要在这里
            return None

        if payload.get("event") != "payload":
            return None

        return self.parser.parse(payload)

class WeexParser:
    """Weex 数据解析器"""

    def parse(self, payload: dict) -> Tick | None:
        data_list = payload.get("data", [])
        if not data_list:
            return None

        item = data_list[0]
        symbol = self._normalize_symbol(item.get("symbol", ""))
        mid = self._calculate_mid(
            item.get("bids", []),
            item.get("asks", [])
        )

        if mid is None:
            return None

        return Tick(
            symbol=symbol,
            price=mid,
            ts=time.time(),
            source="weex"
        )

    def _normalize_symbol(self, symbol: str) -> str:
        """统一符号格式"""
        return symbol.replace("_SPBL", "")

    def _calculate_mid(self, bids: list, asks: list) -> float | None:
        """计算中间价 - 无特殊情况"""
        try:
            best_bid = max(
                (float(b["price"]) for b in bids if float(b.get("size", 0)) > 0),
                default=None
            )
            best_ask = min(
                (float(a["price"]) for a in asks if float(a.get("size", 0)) > 0),
                default=None
            )

            if best_bid is None or best_ask is None:
                return None

            return (best_bid + best_ask) / 2.0
        except (ValueError, KeyError):
            return None
```

### 4.4 `src/cli/commands/diff.py` - CLI 命令

```python
"""diff 命令 - 对比两个交易所的价差"""
import asyncio
import typer
from pathlib import Path

from src.sources.weex import WeexSource
from src.sources.binance import BinanceSource
from src.core.comparator import Comparator
from src.core.pipeline import Pipeline
from src.sinks.sqlite import SQLiteSink
from src.sinks.console import ConsoleSink

app = typer.Typer()

@app.command()
def run(
    symbols: str = typer.Option("BTCUSDT,ETHUSDT", "--symbols"),
    window_seconds: float = typer.Option(2.0, "--window-seconds"),
    threshold_pct: float = typer.Option(0.5, "--threshold-pct"),
    output: Path = typer.Option(None, "--output"),
):
    """比较 Weex 和 Binance 的价差"""

    symbol_list = [s.strip() for s in symbols.split(",")]

    # 创建数据源
    weex = WeexSource(
        url="wss://ws-spot.weex.com/v2/ws/public",
        symbols=[f"{s}_SPBL" for s in symbol_list]
    )
    binance = BinanceSource(
        url="wss://stream.binance.com:9443/ws",
        symbols=symbol_list
    )

    # 创建输出
    sinks = [ConsoleSink(threshold_pct=threshold_pct)]
    if output:
        sinks.append(SQLiteSink(db_path=output))

    # 创建 Pipeline
    pipeline = Pipeline(
        sources=[weex, binance],
        comparator=Comparator(window_seconds=window_seconds),
        sinks=sinks
    )

    # 运行
    try:
        asyncio.run(pipeline.run())
    except KeyboardInterrupt:
        print("Stopped")
```

### 4.5 `main.py` - 唯一的入口

```python
#!/usr/bin/env python3
"""weex-calc - 加密货币交易所数据工具"""
import typer

app = typer.Typer(
    name="weex-calc",
    help="加密货币交易所 WebSocket 数据工具"
)

# 注册命令
from src.cli.commands import diff, ticker, serve

app.add_typer(diff.app, name="diff", help="对比交易所价差")
app.add_typer(ticker.app, name="ticker", help="显示实时行情")
app.add_typer(serve.app, name="serve", help="启动 Web 服务")

if __name__ == "__main__":
    app()
```

---

## 五、迁移计划

### 5.1 阶段 1：建立新架构（不破坏现有功能）

1. **创建新目录结构**
   ```bash
   mkdir -p src/{core,sources,sinks,cli/commands,utils}
   mkdir -p tests
   ```

2. **实现核心数据类型**
   - `src/core/types.py`
   - `src/core/parser.py`
   - `src/core/comparator.py`

3. **实现数据源**
   - `src/sources/weex.py`
   - `src/sources/binance.py`

4. **实现输出**
   - `src/sinks/sqlite.py`
   - `src/sinks/console.py`

5. **测试**
   - 每个模块写单元测试
   - 确保新实现功能完整

### 5.2 阶段 2：迁移命令

1. **重写 diff 命令**
   - `src/cli/commands/diff.py`
   - 使用新架构
   - 保持 CLI 参数兼容

2. **重写 ticker 命令**
   - `src/cli/commands/ticker.py`

3. **重写 serve 命令**
   - `src/cli/commands/serve.py`

4. **创建新的 main.py**
   - 注册所有命令
   - 替换旧的入口点

### 5.3 阶段 3：删除旧代码

1. **删除根目录的重复文件**
   ```bash
   git rm ws_*.py
   ```

2. **删除旧的 CLI 实现**
   ```bash
   git rm -r src/cli/ws_*.py
   ```

3. **清理 src/core**
   - 保留 `ws_common.py` 中有用的部分（移到 `src/utils/ws.py`）
   - 删除不再需要的代码

### 5.4 阶段 4：改进

1. **数据库迁移机制**
   - 添加 schema 版本控制
   - 实现自动迁移

2. **配置管理**
   - 统一配置文件（YAML/TOML）
   - 环境变量支持

3. **监控和日志**
   - 结构化日志
   - 性能指标

---

## 六、预期收益

### 6.1 代码质量

| 指标 | 当前 | 重构后 | 改进 |
|------|------|--------|------|
| 总代码行数 | 1108 | ~500 | -55% |
| 最长文件 | 623 行 | ~120 行 | -81% |
| 代码重复 | 高 | 无 | ✅ |
| 测试覆盖率 | 0% | >80% | ✅ |
| 模块耦合度 | 高 | 低 | ✅ |

### 6.2 可维护性

- ✅ 新增数据源只需实现 Parser 接口
- ✅ 新增输出只需实现 Sink 接口
- ✅ 每个模块可独立测试
- ✅ 清晰的职责边界
- ✅ 无代码重复

### 6.3 可扩展性

- ✅ 支持更多交易所（OKX, Coinbase, etc.）
- ✅ 支持更多输出格式（Kafka, Redis, etc.）
- ✅ 支持更多计算逻辑（滑点、深度分析等）
- ✅ 数据库 schema 可演化

---

## 七、关键决策记录

### 7.1 为什么使用不可变数据类？

**问题：** TickerPoint 是可变的，导致数据在 DiffStore 中被修改。

**决策：** 使用 `@dataclass(frozen=True)` 强制不可变。

**好处：**
- 消除副作用
- 线程安全
- 更容易推理

**代价：** 需要创建新对象而非修改旧对象（但 Python 的 GC 很高效）。

### 7.2 为什么删除 bid/ask？

**问题：** 不同交易所返回的数据格式不同，Weex 返回深度，Binance 返回 bookTicker。

**决策：** 统一为 `price`（中间价），bid/ask 在 Parser 内部处理。

**好处：**
- 消除数据源差异
- 核心逻辑更简单
- 如果需要 bid/ask，可以定义新的数据类型

### 7.3 为什么使用 Generator 而非 Callback？

**问题：** 当前代码使用嵌套回调，难以理解和测试。

**决策：** 使用 `AsyncIterator[Tick]` generator 模式。

**好处：**
- 数据流更清晰
- 无嵌套，无回调地狱
- 可以用 `async for` 消费

**示例：**
```python
# 清晰的数据流
async for tick in weex.stream():
    diff = comparator.compare(tick, latest_binance)
    if diff:
        sink.write(diff)
```

### 7.4 为什么分离 Source 和 Parser？

**问题：** 当前代码把 WebSocket 连接和数据解析混在一起。

**决策：** `Source` 负责连接，`Parser` 负责解析。

**好处：**
- 可以独立测试 Parser（不需要真实连接）
- 可以复用 Parser（如从文件读取历史数据）
- 职责清晰

---

## 八、总结

### Linus 式最终评语

**当前代码：** 🔴 垃圾。文件组织混乱，数据结构糟糕，代码重复，没有分层。

**重构后：** 🟢 可接受。清晰的数据流，简洁的实现，无特殊情况，易于扩展。

**关键改进：**
1. **数据结构驱动设计** - `Tick` 和 `PriceDiff` 是核心，代码围绕它们组织
2. **消除特殊情况** - Parser 接口统一所有数据源
3. **简洁性** - 每个文件不超过 150 行，每个函数不超过 20 行
4. **分离关注点** - Source、Comparator、Sink 各司其职
5. **可测试性** - 纯函数，无副作用，易于单元测试

**工作量评估：** 2-3 天重构，1 天测试。

**风险：** 低。新架构可以并行开发，不破坏现有功能。

---

## 附录：PlantUML 源码

### A.1 架构图

```plantuml
@startuml weex-calc-architecture
skinparam componentStyle rectangle
skinparam defaultFontName "Courier New"

package "数据源层 (Sources)" {
    [WeexSource] as weex
    [BinanceSource] as binance
    interface "Parser" as IParser
    weex ..> IParser : implements
    binance ..> IParser : implements
}

package "核心层 (Core)" {
    [Comparator] as comp
    [Pipeline] as pipe

    note right of comp
        纯函数，无状态
        只做价差计算
    end note
}

package "输出层 (Sinks)" {
    [SQLiteSink] as sqlite
    [ConsoleSink] as console
    [WebSink] as web
    interface "Sink" as ISink
    sqlite ..> ISink : implements
    console ..> ISink : implements
    web ..> ISink : implements
}

package "CLI 层" {
    [main.py] as cli
}

weex --> pipe : Tick
binance --> pipe : Tick
pipe --> comp : Tick
comp --> sqlite : PriceDiff
comp --> console : PriceDiff
comp --> web : PriceDiff
cli --> pipe : orchestrate

@enduml
```

### A.2 数据流图

```plantuml
@startuml weex-calc-dataflow
skinparam defaultFontName "Courier New"

actor User
participant "CLI" as cli
participant "WeexSource" as weex
participant "BinanceSource" as binance
participant "Comparator" as comp
participant "SQLiteSink" as db
participant "ConsoleSink" as console

User -> cli: run --symbols BTC,ETH
cli -> weex: stream()
cli -> binance: stream()

weex --> comp: Tick(BTCUSDT, 95000, ...)
binance --> comp: Tick(BTCUSDT, 95010, ...)

comp -> comp: calculate_diff()
comp --> db: PriceDiff(BTCUSDT, diff=10, ...)
comp --> console: PriceDiff(...)

console -> User: display table

@enduml
```

### A.3 类关系图

```plantuml
@startuml weex-calc-classes
skinparam defaultFontName "Courier New"

class Tick <<frozen>> {
    +symbol: str
    +price: float
    +ts: float
    +source: str
}

class PriceDiff <<frozen>> {
    +symbol: str
    +ts: float
    +price_a: float
    +price_b: float
    +diff_abs: float
    +diff_pct: float
    +time_delta: float
}

interface Parser {
    +parse(raw: dict): Tick | None
}

interface Source {
    +stream(): AsyncIterator[Tick]
}

interface Sink {
    +write(diff: PriceDiff): None
}

class WeexParser implements Parser
class BinanceParser implements Parser

class WeexSource implements Source {
    -parser: Parser
    -url: str
    -symbols: list[str]
    +stream(): AsyncIterator[Tick]
}

class BinanceSource implements Source {
    -parser: Parser
    -url: str
    -symbols: list[str]
    +stream(): AsyncIterator[Tick]
}

class Comparator {
    -window_seconds: float
    +compare(tick_a: Tick, tick_b: Tick): PriceDiff | None
}

class SQLiteSink implements Sink {
    -db_path: Path
    -batch: list
    +write(diff: PriceDiff): None
    +flush(): None
}

class ConsoleSink implements Sink {
    -threshold_pct: float
    +write(diff: PriceDiff): None
}

class Pipeline {
    -sources: list[Source]
    -comparator: Comparator
    -sinks: list[Sink]
    +run(): None
}

WeexSource --> WeexParser
BinanceSource --> BinanceParser
Pipeline --> Source
Pipeline --> Comparator
Pipeline --> Sink
Comparator ..> Tick : uses
Comparator ..> PriceDiff : creates
SQLiteSink ..> PriceDiff : stores
ConsoleSink ..> PriceDiff : displays

@enduml
```

---

**文档版本：** 1.0
**作者：** Linus Torvalds (虚拟角色)
**日期：** 2026-01-03
**状态：** 待评审
