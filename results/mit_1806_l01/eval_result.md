# 檢索方法比較（vector / bm25 / hybrid）

- 資料庫：C:\7\413410654\專題\rag-video-main\results\mit_1806_l01\chroma_db　題目檔：evaluation/questions/mit_1806_l01.json
- all = 每種方法排完所有片段再合併；top10 = 各取前 10 名再合併（系統實際設定）；w = bm25_weight
- 題目數：18　片段數：55　向量模型：BAAI/bge-m3（cuda）
- RRF：k=60、vector_weight=1.0
- 重新排序模型：（沒有載入）

## ALL（18 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 50% | 78% | 78% | 0.645 | 46 |
| bm25 | 50% | 56% | 67% | 0.572 | 30 |
| hybrid (all, w=1) | 61% | 83% | 89% | 0.726 | 33 |
| hybrid (top10, w=1) | 61% | 83% | 89% | 0.720 | 32 |
| hybrid (top10, w=0.5) | 61% | 78% | 89% | 0.722 | 32 |
| hybrid (top10, w=0.3) | 56% | 78% | 89% | 0.691 | 33 |
| vector→bm25 (no translate) | 67% | 78% | 89% | 0.741 | 30 |
| vector→bm25 | 78% | 78% | 89% | 0.806 | 30 |
| vector→bm25 (w=0.5) | 61% | 78% | 83% | 0.718 | 30 |
| hybrid + translate | 67% | 78% | 83% | 0.738 | 33 |

## keyword（7 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 57% | 71% | 71% | 0.675 | 65 |
| bm25 | 57% | 71% | 86% | 0.702 | 31 |
| hybrid (all, w=1) | 71% | 86% | 86% | 0.782 | 32 |
| hybrid (top10, w=1) | 71% | 86% | 86% | 0.780 | 32 |
| hybrid (top10, w=0.5) | 71% | 71% | 86% | 0.762 | 32 |
| hybrid (top10, w=0.3) | 71% | 71% | 86% | 0.755 | 34 |
| vector→bm25 (no translate) | 71% | 71% | 86% | 0.750 | 30 |
| vector→bm25 | 71% | 71% | 86% | 0.750 | 30 |
| vector→bm25 (w=0.5) | 71% | 71% | 71% | 0.738 | 29 |
| hybrid + translate | 71% | 86% | 86% | 0.780 | 33 |

## paraphrase（7 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 43% | 71% | 71% | 0.578 | 35 |
| bm25 | 71% | 71% | 86% | 0.768 | 32 |
| hybrid (all, w=1) | 57% | 71% | 86% | 0.679 | 34 |
| hybrid (top10, w=1) | 57% | 71% | 86% | 0.667 | 34 |
| hybrid (top10, w=0.5) | 57% | 71% | 86% | 0.690 | 35 |
| hybrid (top10, w=0.3) | 43% | 71% | 86% | 0.618 | 35 |
| vector→bm25 (no translate) | 71% | 71% | 86% | 0.750 | 31 |
| vector→bm25 | 71% | 71% | 86% | 0.750 | 31 |
| vector→bm25 (w=0.5) | 43% | 71% | 86% | 0.607 | 31 |
| hybrid + translate | 57% | 71% | 86% | 0.667 | 34 |

## chinese（4 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 50% | 100% | 100% | 0.708 | 32 |
| bm25 | 0% | 0% | 0% | 0.000 | 24 |
| hybrid (all, w=1) | 50% | 100% | 100% | 0.708 | 32 |
| hybrid (top10, w=1) | 50% | 100% | 100% | 0.708 | 30 |
| hybrid (top10, w=0.5) | 50% | 100% | 100% | 0.708 | 28 |
| hybrid (top10, w=0.3) | 50% | 100% | 100% | 0.708 | 29 |
| vector→bm25 (no translate) | 50% | 100% | 100% | 0.708 | 28 |
| vector→bm25 | 100% | 100% | 100% | 1.000 | 29 |
| vector→bm25 (w=0.5) | 75% | 100% | 100% | 0.875 | 28 |
| hybrid + translate | 75% | 75% | 75% | 0.792 | 32 |

## 每題正確片段的名次（越小越好，- = 沒找到）

| 類型 | 問題 | vector | bm25 | hybrid (all, w=1) | hybrid (top10, w=1) | hybrid (top10, w=0.5) | hybrid (top10, w=0.3) | vector→bm25 (no translate) | vector→bm25 | vector→bm25 (w=0.5) | hybrid + translate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| keyword | fundamental problem of linear algebra | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | row picture where two lines meet | 12 | 6 | 7 | 8 | 12 | 12 | - | - | - | 8 |
| keyword | linear combination of the columns | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | column picture in three dimensions | 7 | 4 | 3 | 3 | 4 | 5 | 4 | 4 | 6 | 3 |
| keyword | non-singular invertible matrix | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | dot product of a row with x | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | nine vectors in nine-dimensional space | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | what shape is the set of solutions of one equation in three unknowns | 11 | 8 | 6 | 12 | 13 | 13 | - | - | - | 12 |
| paraphrase | when is it impossible to reach every right-hand side | 1 | 4 | 3 | 3 | 1 | 1 | 1 | 1 | 1 | 3 |
| paraphrase | how do you multiply a matrix by a vector | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | which point solves both equations in the two by two example | 3 | 1 | 1 | 1 | 1 | 2 | 1 | 1 | 2 | 1 |
| paraphrase | why is it hard to see three planes meeting | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | what happens if we keep the matrix but change the right-hand side | 2 | 1 | 1 | 1 | 2 | 2 | 1 | 1 | 2 | 1 |
| paraphrase | what do all combinations of the two columns fill | 8 | 1 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| chinese | 線性代數的基本問題是什麼 | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| chinese | 矩陣乘以向量怎麼算 | 2 | - | 2 | 2 | 2 | 2 | 2 | 1 | 1 | 1 |
| chinese | 奇異矩陣是什麼情況 | 3 | - | 3 | 3 | 3 | 3 | 3 | 1 | 2 | 6 |
| chinese | 行向量的線性組合 | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
