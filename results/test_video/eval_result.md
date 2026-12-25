# 檢索方法比較（vector / bm25 / hybrid）

- 資料庫：results/test_video/chroma_db　題目檔：4_evaluation/data/questions/test_video.json
- all = 每種方法排完所有片段再合併；top10 = 各取前 10 名再合併（系統實際設定）；w = bm25_weight
- 題目數：20　片段數：4　向量模型：BAAI/bge-m3（cuda）
- RRF：k=60、vector_weight=1.0
- 重新排序模型：（沒有載入）

## ALL（20 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 80% | 95% | 100% | 0.887 | 123 |
| bm25 | 45% | 70% | 75% | 0.571 | 48 |
| hybrid (all, w=1) | 75% | 95% | 100% | 0.863 | 55 |
| hybrid (top10, w=1) | 75% | 95% | 100% | 0.863 | 58 |
| hybrid (top10, w=0.5) | 80% | 95% | 100% | 0.887 | 54 |
| hybrid (top10, w=0.3) | 80% | 95% | 100% | 0.887 | 56 |
| vector→bm25 (no translate) | 75% | 95% | 100% | 0.863 | 53 |
| vector→bm25 | 65% | 95% | 100% | 0.804 | 51 |
| vector→bm25 (w=0.5) | 75% | 95% | 100% | 0.863 | 51 |
| hybrid + translate | 65% | 95% | 100% | 0.804 | 49 |

## keyword（8 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 100% | 100% | 100% | 1.000 | 241 |
| bm25 | 75% | 88% | 100% | 0.844 | 59 |
| hybrid (all, w=1) | 88% | 100% | 100% | 0.938 | 65 |
| hybrid (top10, w=1) | 88% | 100% | 100% | 0.938 | 79 |
| hybrid (top10, w=0.5) | 100% | 100% | 100% | 1.000 | 72 |
| hybrid (top10, w=0.3) | 100% | 100% | 100% | 1.000 | 76 |
| vector→bm25 (no translate) | 88% | 100% | 100% | 0.938 | 67 |
| vector→bm25 | 88% | 100% | 100% | 0.938 | 63 |
| vector→bm25 (w=0.5) | 100% | 100% | 100% | 1.000 | 65 |
| hybrid + translate | 88% | 100% | 100% | 0.938 | 60 |

## paraphrase（8 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 62% | 88% | 100% | 0.781 | 43 |
| bm25 | 38% | 88% | 88% | 0.583 | 42 |
| hybrid (all, w=1) | 62% | 88% | 100% | 0.781 | 50 |
| hybrid (top10, w=1) | 62% | 88% | 100% | 0.781 | 44 |
| hybrid (top10, w=0.5) | 62% | 88% | 100% | 0.781 | 42 |
| hybrid (top10, w=0.3) | 62% | 88% | 100% | 0.781 | 44 |
| vector→bm25 (no translate) | 62% | 88% | 100% | 0.781 | 46 |
| vector→bm25 | 62% | 88% | 100% | 0.781 | 44 |
| vector→bm25 (w=0.5) | 62% | 88% | 100% | 0.781 | 41 |
| hybrid + translate | 62% | 88% | 100% | 0.781 | 42 |

## chinese（4 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 75% | 100% | 100% | 0.875 | 46 |
| bm25 | 0% | 0% | 0% | 0.000 | 40 |
| hybrid (all, w=1) | 75% | 100% | 100% | 0.875 | 47 |
| hybrid (top10, w=1) | 75% | 100% | 100% | 0.875 | 44 |
| hybrid (top10, w=0.5) | 75% | 100% | 100% | 0.875 | 42 |
| hybrid (top10, w=0.3) | 75% | 100% | 100% | 0.875 | 44 |
| vector→bm25 (no translate) | 75% | 100% | 100% | 0.875 | 41 |
| vector→bm25 | 25% | 100% | 100% | 0.583 | 41 |
| vector→bm25 (w=0.5) | 50% | 100% | 100% | 0.750 | 44 |
| hybrid + translate | 25% | 100% | 100% | 0.583 | 42 |

## 每題正確片段的名次（越小越好，- = 沒找到）

| 類型 | 問題 | vector | bm25 | hybrid (all, w=1) | hybrid (top10, w=1) | hybrid (top10, w=0.5) | hybrid (top10, w=0.3) | vector→bm25 (no translate) | vector→bm25 | vector→bm25 (w=0.5) | hybrid + translate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| keyword | what does i stand for in for i in range | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | why does range(1,5) print only four times | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | Line 9 is not indented | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | what does print(counter) output | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | which keyword starts the for loop on line five | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 101computing tutorial introduction | 1 | 4 | 2 | 2 | 1 | 1 | 2 | 2 | 1 | 2 |
| keyword | increment | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | five take away one | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how can I make the computer repeat some instructions many times | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | why did the message appear fewer times than I expected | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | what happens to a statement that is not shifted to the right | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | does renaming the loop variable change the result | 1 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how do I put several statements inside the loop body | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | what is displayed when the program is executed | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how does the loop variable change on each pass | 1 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how does the lesson finish | 4 | - | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| chinese | for 迴圈的用途是什麼 | 2 | - | 2 | 2 | 2 | 2 | 2 | 3 | 2 | 3 |
| chinese | 為什麼只印出四次而不是五次 | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| chinese | 沒有縮排的程式碼會執行幾次 | 1 | - | 1 | 1 | 1 | 1 | 1 | 2 | 1 | 2 |
| chinese | 變數名稱 i 代表什麼意思 | 1 | - | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 2 |
