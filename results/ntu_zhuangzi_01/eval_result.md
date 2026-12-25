# 檢索方法比較（vector / bm25 / hybrid）

- 資料庫：results/ntu_zhuangzi_01/chroma_db　題目檔：4_evaluation/data/questions/ntu_zhuangzi_01.json
- all = 每種方法排完所有片段再合併；top10 = 各取前 10 名再合併（系統實際設定）；w = bm25_weight
- 題目數：22　片段數：123　向量模型：BAAI/bge-m3（cuda）
- RRF：k=60、vector_weight=1.0
- 重新排序模型：（沒有載入）

## ALL（22 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 68% | 91% | 95% | 0.805 | 81 |
| bm25 | 41% | 73% | 82% | 0.576 | 66 |
| hybrid (all, w=1) | 73% | 95% | 95% | 0.826 | 66 |
| hybrid (top10, w=1) | 73% | 95% | 95% | 0.826 | 54 |
| hybrid (top10, w=0.5) | 77% | 91% | 95% | 0.852 | 52 |
| hybrid (top10, w=0.3) | 82% | 91% | 95% | 0.875 | 53 |
| vector→bm25 (no translate) | 77% | 95% | 95% | 0.848 | 50 |
| vector→bm25 | 73% | 95% | 95% | 0.826 | 49 |
| vector→bm25 (w=0.5) | 77% | 91% | 95% | 0.852 | 51 |
| hybrid + translate | 59% | 91% | 95% | 0.739 | 56 |

## keyword（10 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 70% | 90% | 100% | 0.820 | 109 |
| bm25 | 60% | 100% | 100% | 0.767 | 67 |
| hybrid (all, w=1) | 70% | 100% | 100% | 0.817 | 62 |
| hybrid (top10, w=1) | 70% | 100% | 100% | 0.817 | 56 |
| hybrid (top10, w=0.5) | 80% | 90% | 100% | 0.875 | 52 |
| hybrid (top10, w=0.3) | 80% | 90% | 100% | 0.875 | 51 |
| vector→bm25 (no translate) | 70% | 100% | 100% | 0.817 | 48 |
| vector→bm25 | 70% | 100% | 100% | 0.817 | 49 |
| vector→bm25 (w=0.5) | 80% | 90% | 100% | 0.875 | 51 |
| hybrid + translate | 70% | 100% | 100% | 0.817 | 56 |

## paraphrase（8 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 62% | 100% | 100% | 0.812 | 60 |
| bm25 | 38% | 75% | 100% | 0.625 | 77 |
| hybrid (all, w=1) | 75% | 100% | 100% | 0.875 | 75 |
| hybrid (top10, w=1) | 75% | 100% | 100% | 0.875 | 54 |
| hybrid (top10, w=0.5) | 75% | 100% | 100% | 0.875 | 54 |
| hybrid (top10, w=0.3) | 88% | 100% | 100% | 0.938 | 56 |
| vector→bm25 (no translate) | 88% | 100% | 100% | 0.938 | 51 |
| vector→bm25 | 88% | 100% | 100% | 0.938 | 49 |
| vector→bm25 (w=0.5) | 75% | 100% | 100% | 0.875 | 53 |
| hybrid + translate | 75% | 100% | 100% | 0.875 | 59 |

## english（4 題）

| 方法 | Hit@1 | Hit@3 | Hit@5 | MRR | 平均時間 (ms) |
|---|---|---|---|---|---|
| vector | 75% | 75% | 75% | 0.753 | 55 |
| bm25 | 0% | 0% | 0% | 0.000 | 40 |
| hybrid (all, w=1) | 75% | 75% | 75% | 0.753 | 58 |
| hybrid (top10, w=1) | 75% | 75% | 75% | 0.750 | 46 |
| hybrid (top10, w=0.5) | 75% | 75% | 75% | 0.750 | 48 |
| hybrid (top10, w=0.3) | 75% | 75% | 75% | 0.750 | 50 |
| vector→bm25 (no translate) | 75% | 75% | 75% | 0.750 | 49 |
| vector→bm25 | 50% | 75% | 75% | 0.625 | 52 |
| vector→bm25 (w=0.5) | 75% | 75% | 75% | 0.750 | 49 |
| hybrid + translate | 0% | 50% | 75% | 0.271 | 49 |

## 每題正確片段的名次（越小越好，- = 沒找到）

| 類型 | 問題 | vector | bm25 | hybrid (all, w=1) | hybrid (top10, w=1) | hybrid (top10, w=0.5) | hybrid (top10, w=0.3) | vector→bm25 (no translate) | vector→bm25 | vector→bm25 (w=0.5) | hybrid + translate |
|---|---|---|---|---|---|---|---|---|---|---|---|
| keyword | 北冥有魚，其名為鯤 | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 鯤是什麼意思 | 2 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 大鵬要飛上九萬里 | 2 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 2 | 3 |
| keyword | 蜩與學鳩 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 朝菌不知晦朔 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 彭祖活了七百八十歲 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 宋榮子猶然笑之 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 列子御風而行 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| keyword | 至人無己，神人無功，聖人無名 | 5 | 1 | 3 | 3 | 4 | 4 | 3 | 3 | 4 | 3 |
| keyword | 乘天地之正，御六氣之辯 | 1 | 3 | 2 | 2 | 1 | 1 | 2 | 2 | 1 | 2 |
| paraphrase | 魚變成鳥代表什麼樣的改變 | 1 | 4 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | 為什麼大鳥起飛需要很強的風 | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | 要去越遠的地方就要準備越多東西 | 1 | 4 | 2 | 2 | 2 | 1 | 1 | 1 | 1 | 2 |
| paraphrase | 壽命很短的生物沒辦法理解時間 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | 全世界的人都批評他也不在意 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| paraphrase | 還要等待外在條件才能行動，所以不是最高境界 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| paraphrase | 別人得到你想要的東西，你也替他高興 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 | 1 |
| paraphrase | 冥這個字的意思 | 1 | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| english | why does the giant bird need such a strong wind to fly | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |
| english | what is the highest state described by Zhuangzi | 98 | - | 98 | - | - | - | - | - | - | - |
| english | the story of a huge fish that turns into a bird | 1 | - | 1 | 1 | 1 | 1 | 1 | 2 | 1 | 4 |
| english | does Zhuangzi think small birds are as good as the big one | 1 | - | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 3 |
