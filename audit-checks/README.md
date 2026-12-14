# 一处错引会改变哪些结论？

[AVA #1142](https://github.com/antvis/AVA/pull/1142) · [受测提交 6df760d](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/README.md) · [随包数据](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/agent-benchmark/sample.csv) · [核对脚本](check_claim.py)

## 先核对论文中的 12%

Wang 等人的[引言](https://arxiv.org/html/2310.01444v3#S1.p5.1)提到 12%。取表 1 的 All 列，同为 Llama-7B 微调，点击成绩可查看原始单元格。

| 比较条件 | LTC | ReAct-Tuning | 差值 | 相对增幅 |
| --- | ---: | ---: | ---: | ---: |
| 三次最佳 | [91%](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.11.8) | [78%](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.9.8) | 13 个百分点 | 13 ÷ 78 ≈ 16.67% |
| 均值 | [90%](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.10.8) | [77%](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.8.8) | 13 个百分点 | 13 ÷ 77 ≈ 16.88% |

这两种算法都无法从表中整数复算出 12%。引述结果时，建议同时写出基线、统计量和两项成绩。

## 逐个改动引文，观察 AVA 的判断

Wang 表 1 另有两行转载自 Yao 等人的表 3，记录原版 ReAct 的成绩。每次只改转载表中的一个数，原始发表值保持不变。点击改动前的数字可查看转载位置。

以总成绩为例。若将转载的 71% 误写成 72%，直接相减会得到 19 个百分点。AVA 发现错引后留空该项。回到[原表](https://arxiv.org/html/2210.03629v3#S4.T4.fig1.1.1.4.8)复算，91 − 71 = 20 个百分点。微调基线独立于这处转载，仍相差 13 个百分点。

| 任务 | 原版 ReAct | 测试改动 | AVA 留空的差值 |
| --- | --- | --- | --- |
| All | 最佳 | [71](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.3.8) → 72 | 最佳对最佳 |
| All | 均值 | [57](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.2.8) → 58 | 均值对均值、最佳对均值 |
| Pick | 最佳 | [92](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.3.2) → 93 | 最佳对最佳 |
| Pick | 均值 | [65](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.2.2) → 66 | 均值对均值、最佳对均值 |
| Clean | 最佳 | [58](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.3.3) → 59 | 最佳对最佳 |
| Clean | 均值 | [39](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.2.3) → 40 | 均值对均值、最佳对均值 |
| Heat | 最佳 | [96](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.3.4) → 97 | 最佳对最佳 |
| Heat | 均值 | [83](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.2.4) → 84 | 均值对均值、最佳对均值 |
| Cool | 最佳 | [86](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.3.5) → 87 | 最佳对最佳 |
| Cool | 均值 | [76](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.2.5) → 77 | 均值对均值、最佳对均值 |
| Look | 最佳 | [78](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.3.6) → 79 | 最佳对最佳 |
| Look | 均值 | [55](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.2.6) → 56 | 均值对均值、最佳对均值 |
| Pick 2 | 最佳 | [41](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.3.7) → 42 | 最佳对最佳 |
| Pick 2 | 均值 | [24](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1.2.7) → 25 | 均值对均值、最佳对均值 |

共 14 次独立改动。[来源查询](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/queries/07-agent-baseline-source.sql)每次都只标记那一处错引。[差值查询](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/queries/08-agent-baseline-comparison.sql)将受影响的差值留空，并把对应任务标记为 `needs_review`。其他差值和两组微调对照的相对变化均保持不变。

## 验证范围

使用随包的 56 个原表数值，用 Python 独立复算 35 个差值和 14 个相对变化，逐项对照 AVA 实际执行的结果。运行时无需下载全文。外部全文检索和百万条引用评测另有复现步骤。

数据取自 [Yao 等人表 3](https://arxiv.org/html/2210.03629v3#S4.T4.fig1.1.1) 和 [Wang 等人表 1](https://arxiv.org/html/2310.01444v3#S4.T1.fig1.2.1)，均为 arXiv v3。数据按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 选行整理，上表箭头右侧的数值仅用于测试。[完整署名与提取说明](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/DATA_LICENSES.md)

在[案例目录](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/EVIDENCE.md#快速验收)安装 AVA 后，下载本页旁的 [check_claim.py](check_claim.py)，在案例目录执行以下命令。

```sh
python check_claim.py --revision 6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30 --ava-cli .ava-runtime/node_modules/@antv/ava/lib/cli/index.js --out report.md
```
