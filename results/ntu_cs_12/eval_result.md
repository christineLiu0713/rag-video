# 檢索方法比較（vector / bm25 / hybrid）

- 資料庫：C:\7\413410654\專題\rag-video-main\results\ntu_cs_12\chroma_db　題目檔：evaluation/questions/ntu_cs_12.json
- all = 每種方法排完所有片段再合併；top10 = 各取前 10 名再合併（系統實際設定）；w = bm25_weight
- 題目數：25　片段數：122　向量模型：BAAI/bge-m3（cuda）
- RRF：k=60、vector_weight=1.0
- 重新排序模型：（沒有載入）

## ALL（25 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 56% | 88% | 100% | 0.730 | 43 |
| bm25 | 48% | 72% | 76% | 0.631 | 35 |
| hybrid (all, w=1) | 52% | 96% | 100% | 0.723 | 35 |
| hybrid (top10, w=1) | 48% | 96% | 100% | 0.697 | 32 |
| hybrid (top10, w=0.5) | 44% | 96% | 100% | 0.703 | 33 |
| hybrid (top10, w=0.3) | 40% | 96% | 100% | 0.683 | 32 |
| vector→bm25 (no translate) | 60% | 96% | 100% | 0.777 | 30 |
| vector→bm25 | 56% | 96% | 100% | 0.757 | 31 |
| vector→bm25 (w=0.5) | 56% | 100% | 100% | 0.767 | 31 |
| hybrid + translate | 44% | 96% | 100% | 0.683 | 32 |

## keyword（10 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 60% | 90% | 100% | 0.775 | 57 |
| bm25 | 70% | 80% | 80% | 0.779 | 34 |
| hybrid (all, w=1) | 60% | 100% | 100% | 0.783 | 34 |
| hybrid (top10, w=1) | 60% | 100% | 100% | 0.783 | 31 |
| hybrid (top10, w=0.5) | 60% | 100% | 100% | 0.800 | 31 |
| hybrid (top10, w=0.3) | 50% | 100% | 100% | 0.750 | 30 |
| vector→bm25 (no translate) | 60% | 100% | 100% | 0.783 | 30 |
| vector→bm25 | 60% | 100% | 100% | 0.783 | 30 |
| vector→bm25 (w=0.5) | 60% | 100% | 100% | 0.800 | 30 |
| hybrid + translate | 60% | 100% | 100% | 0.783 | 31 |

## paraphrase（10 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 40% | 80% | 100% | 0.617 | 34 |
| bm25 | 40% | 70% | 80% | 0.575 | 39 |
| hybrid (all, w=1) | 30% | 90% | 100% | 0.592 | 36 |
| hybrid (top10, w=1) | 30% | 90% | 100% | 0.592 | 33 |
| hybrid (top10, w=0.5) | 20% | 90% | 100% | 0.558 | 34 |
| hybrid (top10, w=0.3) | 20% | 90% | 100% | 0.558 | 34 |
| vector→bm25 (no translate) | 50% | 90% | 100% | 0.708 | 31 |
| vector→bm25 | 50% | 90% | 100% | 0.708 | 32 |
| vector→bm25 (w=0.5) | 40% | 100% | 100% | 0.667 | 31 |
| hybrid + translate | 30% | 90% | 100% | 0.592 | 33 |

## english（5 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 80% | 100% | 100% | 0.867 | 33 |
| bm25 | 20% | 60% | 60% | 0.447 | 29 |
| hybrid (all, w=1) | 80% | 100% | 100% | 0.867 | 34 |
| hybrid (top10, w=1) | 60% | 100% | 100% | 0.733 | 31 |
| hybrid (top10, w=0.5) | 60% | 100% | 100% | 0.800 | 33 |
| hybrid (top10, w=0.3) | 60% | 100% | 100% | 0.800 | 32 |
| vector→bm25 (no translate) | 80% | 100% | 100% | 0.900 | 30 |
| vector→bm25 | 60% | 100% | 100% | 0.800 | 30 |
| vector→bm25 (w=0.5) | 80% | 100% | 100% | 0.900 | 31 |
| hybrid + translate | 40% | 100% | 100% | 0.667 | 33 |

## 每題正確片段的名次（越小越好，- = 沒找到）

| 類型 | 問題 | vector | bm25 | hybrid (all, w=1) | hybrid (top10, w=1) | hybrid (top10, w=0.5) | hybrid (top10, w=0.3) | vector→bm25 (no translate) | vector→bm25 | vector→bm25 (w=0.5) | hybrid + translate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| keyword | assembler 是做什麼的 | 1 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | compiler 和 interpreter 有什麼不同 | 1 | 7 | 2 | 2 | 2 | 2 | 2 | 2 | 1 | 2 |
| keyword | 什麼是 portability 可攜性 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 第四代程式語言 SQL | 2 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 2 | 3 |
| keyword | 第一代 Machine Instruction | 4 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| keyword | declarative 和 prologue | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | Lisp 的括號 match | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| keyword | encapsulation 封裝 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 什麼是 l value | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | go to 指令 | 2 | 1 | 1 | 1 | 1 | 2 | 1 | 1 | 2 | 1 |
| paraphrase | 為什麼要發明組合語言 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |
| paraphrase | 翻譯一次之後就可以一直重複執行的方式 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | 為什麼驅動程式很難直接搬到別台電腦 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | 把整個程式看成一個函數的寫法 | 4 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | 只要把問題描述清楚電腦就會自己找答案 | 3 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | 用 n 乘上前一項來定義階乘 | 2 | 1 | 1 | 1 | 2 | 2 | 1 | 1 | 2 | 1 |
| paraphrase | 不准別人直接修改我類別裡面的資料 | 1 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | 同一個函式名稱在不同物件會執行不同的版本 | 4 | 2 | 3 | 3 | 2 | 2 | 4 | 4 | 3 | 3 |
| paraphrase | 為什麼老師不建議用跳躍指令 | 1 | 8 | 2 | 2 | 2 | 2 | 1 | 1 | 1 | 2 |
| paraphrase | 用很小的空間存機率值的例子 | 1 | 23 | 4 | 4 | 4 | 4 | 1 | 1 | 1 | 4 |
| english | what is the difference between a compiler and an interpreter | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| english | why is Java so portable | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 3 |
| english | what are the four programming paradigms | 1 | 8 | 1 | 3 | 2 | 2 | 1 | 1 | 1 | 1 |
| english | how to compute an average in functional programming | 3 | 9 | 3 | 3 | 2 | 2 | 2 | 2 | 2 | 2 |
| english | why should we avoid goto statements | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 1 | 2 |
