# Beta v2 算法说明（面向非源码读者）

本文只解释“这套算法做了什么、为什么有意义、如何使用”，不依赖任何代码细节。

## 1. 解决的问题

你要做的是 BTC 与 ETH 的对冲，目标是让两者的联动风险尽可能接近中性，并且在自动下单时保持稳定可靠的对冲比例。

这套算法输出一个 **beta_final**：
- 含义：当 ETH 变动 1% 时，BTC 通常变动多少。
- 用途：作为对冲比率（Hedge Ratio）。

## 2. 数据与符号

- 价格：$p_t$
- 对数收益率：$r_t$

对数收益率定义：

$$
 r_t = \ln\left(\frac{p_t}{p_{t-1}}\right)
$$

在该公式中：
- $p_t$ 为时刻 t 的价格
- $r_t$ 为价格变动的“比例速度”

## 3. 线性关系与 OLS

用 ETH 的收益率解释 BTC 的收益率：

$$
 r_{btc} = \alpha + \beta \cdot r_{eth} + \varepsilon
$$

含义：
- $\alpha$：系统性偏移（均值偏移）
- $\beta$：对冲比（核心输出）
- $\varepsilon$：残差（无法解释的噪声）

算法用 OLS（Ordinary Least Squares，普通最小二乘）来估计 $\alpha$ 和 $\beta$。

## 4. Beta 的定义

Beta 也可以从协方差与方差直接计算：

$$
\beta = \frac{\operatorname{Cov}(r_{btc}, r_{eth})}{\operatorname{Var}(r_{eth})}
$$

含义：
- BTC 与 ETH 的联动强度与方向
- 用于“多 BTC / 空 ETH”时的对冲比例

## 5. 相关性与可信度

相关性系数：

$$
\rho = \frac{\operatorname{Cov}(r_{btc}, r_{eth})}{\sigma_{btc} \cdot \sigma_{eth}}
$$

解释：
- $\rho$ 越接近 1，联动越强
- 可信度使用融合后的相关性 $\rho_{final}$，用于评估“当前 beta 是否可信”

## 6. 稳定性判断

算法记录最近几次 $\beta$，计算其波动率（相对标准差）：

- 设 $\beta$ 最近序列为 $\{\beta_1, \beta_2, \beta_3\}$
- 计算 $\sigma_{\beta}$
- 若 $\sigma_{\beta}/|\bar{\beta}|$ 过大，视为不稳定

稳定性越高，说明 beta 在短时内变化较小，更适合自动下单。

## 7. 多窗口分层

算法同时计算 3 个窗口：
- 2h（偏稳）
- 1h（平衡）
- 0.5h（偏快）

每个窗口都有独立的 $\beta$、$\rho$、残差等指标。

## 8. 权重模式

有两种权重模式：

### 8.1 固定权重

使用预设权重，例如：
- 2h: 0.6
- 1h: 0.3
- 0.5h: 0.1

输出：

$$
\beta_{final} = \frac{\sum w_i \beta_i}{\sum w_i}
$$

### 8.2 动态权重

权重依据“相关性 + 残差”动态调整：

$$
 w_i \propto \frac{\max(0, \rho_i - \rho_{floor})}{\max(\sigma_{\varepsilon}, \varepsilon_{floor})}
$$

含义：
- 相关性越高，权重越高
- 残差越小，权重越高

这种方式更适合自动交易：能在噪声增大时自动降低风险窗口权重。

## 9. EMA 平滑

为了避免下单时 beta_final 波动过大，引入 EMA 平滑：

$$
\beta_{ema} = \alpha \cdot \beta_{now} + (1-\alpha) \cdot \beta_{prev}
$$

平滑后输出值为 **最终对冲指令的 beta**。

## 10. 输出内容解读

系统会同时显示：
- 原始 $\beta_{final}$
- EMA 平滑后的 $\beta_{final}$
- 可信度 $\rho_{final}$
- 各窗口 beta/corr/稳定性
- 最新 BTC/ETH 行情

示例对冲：

```text
若 beta_final = 0.55
BTC 多 10,000 USDT → ETH 空 5,500 USDT
```

## 11. 如何启动

```bash
python3 scripts/beta_v2.py --db-path data/weex_ticks.db
```

可选参数：
- `--host`：Web 监听地址（默认 `0.0.0.0`）
- `--port`：Web 端口（默认 `5888`）
- `--html`：Web 页面路径（默认 `web/beta_v2.html`）
- `--debug`：输出调试日志

启动后：
- TUI 在终端显示
- Web 在 `http://服务器IP:5888` 访问

---

如需加入更多“风控指标”（例如 β 的变化上限、强制刷新间隔、自动停用阈值），可以在权重与 EMA 模块上继续扩展。
