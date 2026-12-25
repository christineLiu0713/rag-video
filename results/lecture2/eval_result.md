# 檢索方法比較（vector / bm25 / hybrid）

- 資料庫：C:\7\413410654\專題\rag-video-main\results\lecture2\chroma_db　題目檔：evaluation/questions/lecture2.json
- all = 每種方法排完所有片段再合併；top10 = 各取前 10 名再合併（系統實際設定）；w = bm25_weight
- 題目數：30　片段數：65　向量模型：BAAI/bge-m3（cuda）
- RRF：k=60、vector_weight=1.0
- 重新排序模型：（沒有載入）

## ALL（30 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 73% | 93% | 97% | 0.835 | 41 |
| bm25 | 50% | 67% | 73% | 0.592 | 29 |
| hybrid (all, w=1) | 60% | 87% | 93% | 0.734 | 33 |
| hybrid (top10, w=1) | 60% | 87% | 97% | 0.739 | 32 |
| hybrid (top10, w=0.5) | 63% | 87% | 97% | 0.766 | 33 |
| hybrid (top10, w=0.3) | 67% | 87% | 97% | 0.783 | 33 |
| vector→bm25 (no translate) | 60% | 87% | 97% | 0.736 | 30 |
| vector→bm25 | 60% | 90% | 97% | 0.745 | 30 |
| vector→bm25 (w=0.5) | 63% | 90% | 97% | 0.780 | 30 |
| hybrid + translate | 60% | 90% | 97% | 0.741 | 32 |

## keyword（12 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 92% | 100% | 100% | 0.958 | 51 |
| bm25 | 83% | 83% | 92% | 0.868 | 28 |
| hybrid (all, w=1) | 83% | 100% | 100% | 0.889 | 31 |
| hybrid (top10, w=1) | 83% | 100% | 100% | 0.889 | 31 |
| hybrid (top10, w=0.5) | 92% | 100% | 100% | 0.958 | 32 |
| hybrid (top10, w=0.3) | 92% | 100% | 100% | 0.958 | 31 |
| vector→bm25 (no translate) | 83% | 100% | 100% | 0.889 | 29 |
| vector→bm25 | 83% | 100% | 100% | 0.889 | 29 |
| vector→bm25 (w=0.5) | 92% | 100% | 100% | 0.958 | 29 |
| hybrid + translate | 83% | 100% | 100% | 0.889 | 29 |

## paraphrase（12 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 50% | 92% | 92% | 0.691 | 34 |
| bm25 | 25% | 67% | 75% | 0.432 | 32 |
| hybrid (all, w=1) | 33% | 75% | 83% | 0.550 | 35 |
| hybrid (top10, w=1) | 33% | 75% | 92% | 0.562 | 34 |
| hybrid (top10, w=0.5) | 33% | 75% | 92% | 0.561 | 35 |
| hybrid (top10, w=0.3) | 33% | 75% | 92% | 0.561 | 35 |
| vector→bm25 (no translate) | 33% | 75% | 92% | 0.556 | 32 |
| vector→bm25 | 33% | 75% | 92% | 0.556 | 32 |
| vector→bm25 (w=0.5) | 33% | 75% | 92% | 0.575 | 32 |
| hybrid + translate | 33% | 75% | 92% | 0.562 | 34 |

## chinese（6 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 83% | 83% | 100% | 0.875 | 32 |
| bm25 | 33% | 33% | 33% | 0.361 | 28 |
| hybrid (all, w=1) | 67% | 83% | 100% | 0.792 | 32 |
| hybrid (top10, w=1) | 67% | 83% | 100% | 0.792 | 32 |
| hybrid (top10, w=0.5) | 67% | 83% | 100% | 0.792 | 30 |
| hybrid (top10, w=0.3) | 83% | 83% | 100% | 0.875 | 33 |
| vector→bm25 (no translate) | 67% | 83% | 100% | 0.792 | 30 |
| vector→bm25 | 67% | 100% | 100% | 0.833 | 29 |
| vector→bm25 (w=0.5) | 67% | 100% | 100% | 0.833 | 29 |
| hybrid + translate | 67% | 100% | 100% | 0.806 | 33 |

## 每題正確片段的名次（越小越好，- = 沒找到）

| 類型 | 問題 | vector | bm25 | hybrid (all, w=1) | hybrid (top10, w=1) | hybrid (top10, w=0.5) | hybrid (top10, w=0.3) | vector→bm25 (no translate) | vector→bm25 | vector→bm25 (w=0.5) | hybrid + translate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| keyword | what does elif stand for | 1 | 6 | 3 | 3 | 1 | 1 | 3 | 3 | 1 | 3 |
| keyword | Control-C stops an infinite loop | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | range(start, stop, step) default values | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | SyntaxError when using one equal sign | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | Legend of Zelda lost woods | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | break statement | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | concatenation operator plus does not add spaces | 2 | 4 | 3 | 3 | 2 | 2 | 3 | 3 | 2 | 3 |
| keyword | compare strings lexicographically | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | free food mailing list | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | mysum is 7 plus 8 plus 9 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | star operator repeats a string | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | input function prompt | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how do I glue two pieces of text together | 1 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | what happens if the loop condition never becomes false | 8 | 3 | 4 | 4 | 5 | 5 | 5 | 5 | 5 | 4 |
| paraphrase | how can a program choose between several alternatives | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | what kind of data does whatever the user types become | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how do I turn the user's text into a number | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| paraphrase | can I check whether a word is bigger than a number | 2 | 3 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | how do I leave a loop early | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | when should I repeat a fixed number of times versus until something happens | 1 | 23 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 |
| paraphrase | how are groups of statements marked in Python | 3 | 17 | 7 | 8 | 6 | 6 | 5 | 5 | 4 | 8 |
| paraphrase | difference between giving a variable a value and checking if two values are the same | 1 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | a strategy to get through a maze by keeping one hand on the wall | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | can the counting function use decimal numbers | 1 | - | 29 | 5 | 5 | 5 | 9 | 9 | 9 | 5 |
| chinese | elif 是什麼意思 | 1 | 6 | 2 | 2 | 2 | 1 | 2 | 2 | 2 | 2 |
| chinese | 無窮迴圈要怎麼停止 | 4 | - | 4 | 4 | 4 | 4 | 4 | 2 | 2 | 3 |
| chinese | 字串可以和數字比較大小嗎 | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| chinese | for 迴圈和 while 迴圈有什麼差別 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| chinese | break 會跳出哪一個迴圈 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| chinese | 怎麼讓使用者輸入資料 | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
