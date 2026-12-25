# 檢索方法比較（vector / bm25 / hybrid）

- 資料庫：C:\7\413410654\專題\rag-video-main\results\mit_prob_l01\chroma_db　題目檔：evaluation/questions/mit_prob_l01.json
- all = 每種方法排完所有片段再合併；top10 = 各取前 10 名再合併（系統實際設定）；w = bm25_weight
- 題目數：20　片段數：96　向量模型：BAAI/bge-m3（cuda）
- RRF：k=60、vector_weight=1.0
- 重新排序模型：（沒有載入）

## ALL（20 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 65% | 90% | 90% | 0.787 | 46 |
| bm25 | 60% | 70% | 70% | 0.651 | 32 |
| hybrid (all, w=1) | 70% | 90% | 90% | 0.815 | 34 |
| hybrid (top10, w=1) | 70% | 95% | 95% | 0.823 | 33 |
| hybrid (top10, w=0.5) | 75% | 95% | 95% | 0.848 | 33 |
| hybrid (top10, w=0.3) | 70% | 95% | 95% | 0.823 | 33 |
| vector→bm25 (no translate) | 65% | 95% | 95% | 0.798 | 31 |
| vector→bm25 | 65% | 95% | 95% | 0.797 | 30 |
| vector→bm25 (w=0.5) | 75% | 90% | 90% | 0.838 | 32 |
| hybrid + translate | 70% | 90% | 95% | 0.807 | 33 |

## keyword（8 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 75% | 100% | 100% | 0.875 | 63 |
| bm25 | 75% | 100% | 100% | 0.854 | 30 |
| hybrid (all, w=1) | 88% | 100% | 100% | 0.938 | 33 |
| hybrid (top10, w=1) | 88% | 100% | 100% | 0.938 | 31 |
| hybrid (top10, w=0.5) | 88% | 100% | 100% | 0.938 | 31 |
| hybrid (top10, w=0.3) | 88% | 100% | 100% | 0.938 | 31 |
| vector→bm25 (no translate) | 88% | 100% | 100% | 0.938 | 28 |
| vector→bm25 | 88% | 100% | 100% | 0.938 | 28 |
| vector→bm25 (w=0.5) | 88% | 100% | 100% | 0.938 | 28 |
| hybrid + translate | 88% | 100% | 100% | 0.938 | 32 |

## paraphrase（8 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 62% | 88% | 88% | 0.766 | 37 |
| bm25 | 75% | 75% | 75% | 0.774 | 36 |
| hybrid (all, w=1) | 62% | 88% | 88% | 0.771 | 36 |
| hybrid (top10, w=1) | 62% | 100% | 100% | 0.792 | 35 |
| hybrid (top10, w=0.5) | 75% | 100% | 100% | 0.854 | 35 |
| hybrid (top10, w=0.3) | 62% | 100% | 100% | 0.792 | 35 |
| vector→bm25 (no translate) | 50% | 100% | 100% | 0.729 | 32 |
| vector→bm25 | 50% | 100% | 100% | 0.729 | 32 |
| vector→bm25 (w=0.5) | 75% | 88% | 88% | 0.833 | 36 |
| hybrid + translate | 62% | 100% | 100% | 0.792 | 35 |

## chinese（4 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 50% | 75% | 75% | 0.656 | 33 |
| bm25 | 0% | 0% | 0% | 0.000 | 26 |
| hybrid (all, w=1) | 50% | 75% | 75% | 0.656 | 34 |
| hybrid (top10, w=1) | 50% | 75% | 75% | 0.656 | 30 |
| hybrid (top10, w=0.5) | 50% | 75% | 75% | 0.656 | 30 |
| hybrid (top10, w=0.3) | 50% | 75% | 75% | 0.656 | 31 |
| vector→bm25 (no translate) | 50% | 75% | 75% | 0.656 | 31 |
| vector→bm25 | 50% | 75% | 75% | 0.650 | 30 |
| vector→bm25 (w=0.5) | 50% | 75% | 75% | 0.650 | 30 |
| hybrid + translate | 50% | 50% | 75% | 0.579 | 33 |

## 每題正確片段的名次（越小越好，- = 沒找到）

| 類型 | 問題 | vector | bm25 | hybrid (all, w=1) | hybrid (top10, w=1) | hybrid (top10, w=0.5) | hybrid (top10, w=0.3) | vector→bm25 (no translate) | vector→bm25 | vector→bm25 (w=0.5) | hybrid + translate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| keyword | mutually exclusive and collectively exhaustive | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | tetrahedral die with 16 possible outcomes | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | what is the union bound | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | countable additivity axiom | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| keyword | nonnegativity axiom | 1 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | discrete uniform probability law | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | why is the unit square an uncountable set | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | probability of the empty set | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | does the weather outside matter when listing outcomes of a coin flip | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | why can't each point of a continuous target get its own positive probability | 1 | 6 | 2 | 2 | 1 | 1 | 2 | 2 | 1 | 2 |
| paraphrase | how do we draw an experiment that happens in stages | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | if one event is contained in another which one is more likely | 2 | 38 | 6 | 3 | 3 | 3 | 2 | 2 | 1 | 3 |
| paraphrase | how to get a probability by counting when all outcomes are equally likely | 8 | 1 | 2 | 2 | 2 | 2 | 3 | 3 | 6 | 2 |
| paraphrase | what are the general steps for solving a probability problem | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how do we check that the given probabilities of the integers really add to one | 2 | 1 | 1 | 1 | 1 | 2 | 2 | 2 | 2 | 1 |
| paraphrase | what is the chance that the dart hits one exact point | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| chinese | 樣本空間要怎麼選才適當 | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| chinese | 機率的公理有哪些 | 8 | - | 8 | 8 | 8 | 8 | 8 | 10 | 10 | 15 |
| chinese | 兩個事件聯集的機率怎麼算 | 1 | - | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 4 |
| chinese | 連續樣本空間的例子 | 2 | - | 2 | 2 | 2 | 2 | 2 | 1 | 1 | 1 |
