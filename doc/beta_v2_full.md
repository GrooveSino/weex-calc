# Beta v2 全流程说明（从目标到方案）

本文面向非源码读者，系统解释：我们的目标 → 为什么要这样建模 → 关键机制 → 最终方案。

---

## 1. 目标与约束

目标：让 BTC/ETH 的组合敞口尽量接近 0（或略为正），便于自动下单和对冲。  
约束：交易执行有延迟（先下 BTC，5s 后才下 ETH），因此需要稳定、可解释且可控的对冲比例。

换句话说，我们需要一个稳定的“对冲比例”，让 ETH 的仓位可以抵消 BTC 的系统性波动。

---

## 2. 为什么要用线性关系（OLS）

在短时间尺度内，BTC 与 ETH 的收益率往往高度相关。  
如果能用 ETH 的收益率来解释 BTC 的收益率，就能得到一个对冲比例：

$$
r_{btc} = \alpha + \beta \cdot r_{eth} + \varepsilon
$$

此处：

- $\beta$ 是 **对冲比率**（核心输出）
- $\alpha$ 是 **偏移项**
- $\varepsilon$ 是 **残差**（解释不了的噪声）

这不是价格关系，而是**收益率关系**。  
因此“ETH 变动 1% → BTC 通常变动多少”才是正确含义。

---

## 3. 为什么会出现 ε

现实里联动不会完美线性，总会存在：

- 时间错位
- 流动性差异
- 独立冲击

这些“解释不了的部分”就是 $\varepsilon$。  
它不用于下单控制，但用于判断模型可信度（噪声越小，越可信）。

---

## 3.1 参数如何计算（公式、意义与用途）

基础公式（OLS 线性回归）：

$$
r_{btc} = \alpha + \beta \cdot r_{eth} + \varepsilon
$$

输入数据：

- 价格序列 $p_t$（BTC/ETH）
- 对数收益率 $r_t = \ln(p_t/p_{t-1})$

拟合阶段计算：

- $\beta = \frac{\operatorname{Cov}(r_{btc}, r_{eth})}{\operatorname{Var}(r_{eth})}$
- $\alpha = \overline{r_{btc}} - \beta \cdot \overline{r_{eth}}$
- $\varepsilon = r_{btc} - (\alpha + \beta \cdot r_{eth})$
- 残差标准差：$\sigma_{\varepsilon} = \operatorname{Std}(\varepsilon)$

每个量的意义与用途：

- **$\beta$（对冲比率）**  
  意义：ETH 变动 1% 时 BTC 的典型变动幅度。  
  用途：直接决定对冲仓位比例（核心输出）。
- **$\alpha$（均值偏移）**  
  意义：当 $r_{eth}=0$ 时，BTC 的平均偏移。  
  用途：判断是否存在系统性偏移（是否偏离纯联动）。**说明：当前不将 $\alpha$ 用于任何决策或权重计算，仅用于解释与展示。**
- **$\varepsilon$（残差）**  
  意义：联动关系无法解释的部分。  
  用途：衡量模型“解释力”的剩余误差（不用于直接下单）。
- **$\sigma_{\varepsilon}$（噪声强度）**  
  意义：残差的典型波动幅度。  
  用途：作为动态权重的噪声因子（噪声越大，权重越小）。

---

## 4. 计算流程总览

1) 取最近一段时间的 BTC/ETH 数据（多个窗口并行）  
2) 重采样与对齐  
3) 计算对数收益率  
4) 通过 OLS 计算 $\beta, \alpha, \varepsilon$  
5) 用历史 $\beta$ 判断稳定性  
6) 计算权重并融合多个窗口  
7) EMA 平滑输出最终 $\beta_{final}$

---

## 5. 重采样与对齐（为什么要做）

不同交易所或不同资产的 tick 时间不一致。  
为了让数学运算成立，需要对齐到统一时间刻度（当前为 **每 5 秒一个点**）。

**重采样的价值**：

- 让 BTC/ETH 共享时间轴
- 消除采样频率差异带来的偏差
- 让协方差、回归更稳定

---

## 6. 稳定性判断（是什么、为什么）

稳定性不是看“beta 是否大”，而是看 **beta 是否在短期内波动过大**：

$$
\text{volatility} = \frac{\sigma(\beta_{t-2},\beta_{t-1},\beta_t)}{|\bar{\beta}|}
$$

当 volatility 超过阈值时，标记为“不稳定”。  
在动态权重中，不稳定窗口会 **降低权重**。

当前采用分窗口阈值（相对波动率）：

- 激进：0.08  
- 平衡：0.04  
- 保守：0.02

---

## 7. 权重机制（动态 vs 固定）

### 7.1 固定权重

预设权重，例如：2h / 1h / 0.5h = 0.6 / 0.3 / 0.1。  
优点：稳定，容易解释。  
缺点：对市场变化反应慢。

### 7.2 动态权重

动态权重的实际影响因子如下（与当前实现一致）：

- $\rho_i$：相关性
- $\rho_{floor}$：相关性门槛（低于门槛则削弱）
- $\sigma_{\varepsilon,i}$：残差标准差（噪声越大权重越小）
- $\varepsilon_{floor}$：残差下限（防止分母过小）
- $s_i$：稳定性标记（不稳定则降权）
- $k$：不稳定惩罚系数（默认 0.5）

对应的 all-in-one 公式：

$$
w_i =
\frac{\max(0, \rho_i - \rho_{floor})}{\max(\sigma_{\varepsilon,i}, \varepsilon_{floor})}
\cdot \left(s_i ? 1 : k\right)
$$

含义：  

- $\rho$ 高 → 更可信  
- 残差小 → 噪声小  
- 不稳定时再乘惩罚系数（例如 0.5）

默认门槛（可调）：

- $\rho_{floor} = 0.4$
- $\varepsilon_{floor} = 1e-6 （针对激进策略）$

---

## 8. 融合输出（beta_final）

多窗口 beta 融合为：

$$
\beta_{final} = \frac{\sum w_i \beta_i}{\sum w_i}
$$

同时计算融合后的可信度（与 beta_final 使用同一套权重）：

$$
\rho_{final} = \frac{\sum w_i \rho_i}{\sum w_i}
$$

---

## 9. EMA 平滑（避免下单抖动）

为了避免每秒波动造成下单失真，用 EMA 平滑：

$$
\beta_{ema} = \alpha \cdot \beta_{now} + (1-\alpha) \cdot \beta_{prev}
$$

最终下单使用的是 $\beta_{ema}$，而非瞬时值。

---

## 10. 下单顺序的含义

模型方向是：

$$
r_{btc} = \alpha + \beta \cdot r_{eth} + \varepsilon
$$

因此：

- **先建 BTC 仓位**  
- 再用 $\beta_{final}$ 计算 ETH 的反向对冲仓位  

示例：  

- BTC 多 10,000  
- $\beta_{final}=0.52$  
- ETH 空 ≈ 5,200

---

## 11. PlantUML：整体流程

```plantuml
@startuml beta-v2-flow
skinparam defaultFontName "Courier New"

start
:读取 BTC/ETH 数据;
:重采样并对齐;
:计算对数收益率;
:OLS 回归得到 α, β, ε;
:更新 β 历史;
:计算稳定性;
if (动态权重?) then (yes)
  :权重 = f(ρ, σ_ε);
  if (不稳定) then (yes)
    :权重乘惩罚系数;
  endif
else (no)
  :权重 = 固定权重;
endif
:融合得到 β_final;
:EMA 平滑 β_final;
:输出 + 写入数据库;
stop
@enduml
```

---

## 12. PlantUML：权重与融合

```plantuml
@startuml beta-v2-weights
skinparam defaultFontName "Courier New"

start
:获取每个窗口 β, ρ, ε;
if (动态权重) then (yes)
  :w_i = (ρ_i - ρ_floor) / σ_ε;
  if (不稳定) then (yes)
    :w_i *= penalty;
  endif
else (no)
  :w_i = 固定权重;
endif
:归一化权重;
:β_final = Σ w_i β_i;
:ρ_final = Σ w_i ρ_i;
stop
@enduml
```

---

## 13. 小结

- $\beta$ 是“对冲比例”  
- $\varepsilon$ 是“噪声指标”  
- 稳定性判断用的是 **beta 的相对波动率**  
- 动态权重让“可信窗口”占主导  
- EMA 平滑让下单更稳定  

这就是从目的出发，逐步推导出的 Beta v2 方案。
