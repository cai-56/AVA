# 书目没有 DOI，先查哪一条？

[在副本中补一条](https://cai-56.github.io/AVA/#missing) · [原始书目](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/data/references.csv) · [核对脚本](check_claim.py)

给准备投稿的作者一个可操作的顺序。先回正文读已命中公告的引用，再查缺 DOI 且已在正文使用的书目。若只够查一条，可以先选正文引用次数最多的那条。次数衡量这次补查能覆盖多少处引用，不代表论文有问题。

## 从 58 条缩小到一条

AVA 的[待补清单](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/queries/03-missing-identifiers.sql)列出 58 条缺 DOI 的书目。用 `list_id` 和 `reference_id` 两列定位原记录，按 `body_xref_count` 统计结构化正文的引用标记。

| 论文 | 缺 DOI 的书目 | 正文能定位 | 正文未定位 |
| --- | ---: | ---: | ---: |
| 2013 年碗的大小研究 | 25 | 21 | 4 |
| 2019 年餐盘大小研究 | 5 | 5 | 0 |
| 2023 年餐具重量研究 | 28 | 25 | 3 |
| 合计 | 58 | 51 | 7 |

51 条可定位书目共对应 81 处标记。另 7 条需对照排版后的正文和参考文献，不能据此认定从未引用。

## 人工查原文

1. 查 Tal 等人的[第 8 条参考文献](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0288956#pone.0288956.ref008)。这条记录的 ID 是 `pone.0288956.ref008`。在该页 HTML 中数指向 `#pone.0288956.ref008` 的正文链接，共 8 个。一个书目条目可以在同一小节多次出现，不能按小节数代替引用次数。
2. 核对 Harrar 和 Spence 的题名、署名、期刊 *Flavour* 和年份 2013。[期刊文章页](https://link.springer.com/article/10.1186/2044-7248-2-21)与 [Crossref 元数据](https://api.crossref.org/works/10.1186/2044-7248-2-21)都给出 `10.1186/2044-7248-2-21`。只在副本中补入这一处。
3. 用相同的两条公告和相同的核查日，重跑[覆盖统计](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/queries/01-doi-coverage.sql)、[公告核对](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/queries/02-review-timeline.sql)和待补清单。

| 计数单位 | 原始样本 | 补录副本 |
| --- | ---: | ---: |
| 含可用 DOI 的书目 | 76 | 77 |
| 去重后的 DOI | 74 | 75 |
| 缺 DOI 的书目 | 58 | 57 |
| 其中能定位到正文的书目 | 51 | 50 |
| 这些书目对应的正文标记 | 81 | 73 |

独立核对时，134 条书目总数不变。一个新 DOI 让待补清单少 1 条书目，相关标记少 8 处。原有的公告结果逐字段不变。随包只有两条公告，仅凭这个样本无法判断补入文献的最新状态。补上 DOI 之后，还要读原文确认它能否支持稿件的说法。

## 用下载包重跑

按[快速验收](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/EVIDENCE.md#快速验收)装好 AVA。把本页旁的 [check_claim.py](check_claim.py) 保存到 `paper-citation-audit` 目录，在该目录运行以下命令。使用 Python 3 标准库，无需下载全文。

```sh
python check_claim.py --ava-cli .ava-runtime/node_modules/@antv/ava/lib/cli/index.js --doi-only
```

脚本使用已经人工核对的 DOI，不执行联网检索。检查输出中的 `original` 和 `supplemented`。脚本还会比较待补清单的其余每一行和两次核查的公告记录。原始样本和公告数据的[来源、署名与处理说明](https://github.com/cai-56/AVA/blob/6df760d5b3d17cdc3c7f0f23b2d99d80dd643a30/examples/industry-cases/paper-citation-audit/DATA_LICENSES.md)随包保留。
