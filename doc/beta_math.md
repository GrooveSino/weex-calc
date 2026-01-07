# Beta 计算原理说明

本文面向非源码读者，说明为什么需要 Beta、它的数学意义、数据处理方式与稳定性判断。

## 1. 问题：为什么要计算 Beta

Beta 用来衡量「两种资产之间的联动强度与方向」。在交易和对冲场景里，它可以回答：

- 当 ETH 变动 1%，BTC 通常会变动多少？
- 是否可以用一种资产对冲另一种资产的风险？
- 两者的联动是否稳定、是否值得信赖？

因此，Beta 不是单纯的“相关性”，而是带有 **方向与比例** 的衡量指标。

## 2. 直觉：Beta 表达“方向与比例”

> 解释：相关性只告诉你“同涨同跌”，但不会告诉“涨多少”。Beta 给出的是“联动的方向 + 幅度”，更贴近对冲和风险评估的实际需求。

## 3. 数学定义

我们计算的是 **BTC 相对 ETH 的 Beta**：

- 令 BTC 的对数收益率序列为 $r_{btc}$
- 令 ETH 的对数收益率序列为 $r_{eth}$

Beta 定义为：

```math
\beta = \frac{\mathrm{Cov}(r_{btc}, r_{eth})}{\mathrm{Var}(r_{eth})}
```

含义：当 ETH 上涨 1% 时，BTC 预期涨幅约为 `beta`%。

## 4. 数据处理流程

### 4.1 时间窗口

每次计算取最近 $window_{hours}$ 小时的数据：

```math
t \in [t_{now} - 3600 \cdot window_{hours},\ t_{now}]
```

> 解释：$window_{hours}$ 是“滚动窗口长度”，表示每次仅使用最近这段时间内的数据参与计算。

### 4.2 重采样与对齐

原始 tick 数据不对齐，因此按固定时间间隔 $\Delta t$ 重采样：

```math
\Delta t = 10\ \text{seconds}
```

对每个采样点，使用 **前向填充**，但只允许最大时间差：

```math
\text{if } (t_{sample} - t_{last}) \le \text{MAX\_FILL\_GAP},\ \text{use } p_{last}
```

否则该点视为缺失。

> 解释：tick 是交易所连续输出的“价格数据点”（时间戳 + 价格）。
> 前向填充表示：在采样时刻找不到新价格时，使用最近一次的历史价格，但仅在时间差不超过阈值时才允许。

### 4.3 对数收益率

价格序列 $p_t$ 转换为对数收益率：

```math
r_t = \ln\left(\frac{p_t}{p_{t-\Delta t}}\right)
```

### 4.4 Beta 与相关性

协方差、方差与相关性：

```math
\mathrm{Cov}(r_{btc}, r_{eth}) = \frac{1}{n-1}\sum (r_{btc}-\bar r_{btc})(r_{eth}-\bar r_{eth})
```

```math
\mathrm{Var}(r_{eth}) = \frac{1}{n-1}\sum (r_{eth}-\bar r_{eth})^2
```

```math
\rho = \frac{\mathrm{Cov}(r_{btc}, r_{eth})}{\sigma_{btc}\,\sigma_{eth}}
```

> 解释：$\mathrm{Cov}(r_{btc}, r_{eth})$ 描述两序列“同涨同跌”的共同强度；
> $\mathrm{Var}(r_{eth})$ 衡量 ETH 自身波动规模。两者之比得到“单位 ETH 波动对应的 BTC 反应强度”，
> 这正是 Beta 作为“方向与比例”的数学本质。

### 4.5 稳定性判断

最近 3 次 Beta 的相对波动：

```math
\text{volatility} = \frac{\sigma(\beta_{t-2},\beta_{t-1},\beta_t)}{|\overline{\beta}|}
```

若 `volatility < 0.2` 则视为稳定。

> 解释：稳定性算法取最近 3 次 Beta 计算值，求标准差并除以平均值的绝对值。
> 相对波动越小，说明 Beta 在短期内越稳定；超过阈值则标记为“波动”。

## 5. 结果判定

满足以下条件时认为可交易：

```math
\rho \ge 0.6 \quad \wedge \quad \text{beta\_stable} = \text{true} \quad \wedge \quad \mathrm{Var}(r_{eth}) > 0
```

## 6. PlantUML 流程图

```plantuml
@startuml beta-calc-flow
skinparam defaultFontName "Courier New"

start
:读取 ticks 表 (BTC/ETH);
:选择时间窗口 [now - window, now];
:重采样 (10s) + 前向填充;
if (有效数据点足够?) then (yes)
  :计算对数收益率 r_btc, r_eth;
  :计算协方差、方差、相关性;
  :计算 beta;
  :检查稳定性 (最近3次);
  if (相关性>=阈值 && 稳定 && 方差有效) then (ok)
    :beta_ok = true;
  else (no)
    :beta_ok = false;
  endif
else (no)
  :返回数据不足错误;
endif
stop
@enduml
```

## 7. 关键参数

- `RESAMPLE_INTERVAL = 10s`
- `MAX_FILL_GAP = 5s`
- `CORRELATION_THRESHOLD = 0.6`
- `BETA_STABILITY_THRESHOLD = 0.2`
- `MIN_DATA_MINUTES = 15`

这些参数的意义如下：

- `RESAMPLE_INTERVAL`：统一时间尺度，平衡精度与噪声
- `MAX_FILL_GAP`：避免使用过旧的历史价格
- `CORRELATION_THRESHOLD`：过滤联动过弱的阶段
- `BETA_STABILITY_THRESHOLD`：避免 Beta 大幅波动时误判
- `MIN_DATA_MINUTES`：保证统计量有足够样本量
