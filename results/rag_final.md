# RAG 最終版測試結果

## 檢索（前 3 名命中率 / MRR）

| 影片 | OCR 可讀度 | 畫面文字 | 設定 | 向量 | 混合 | 向量→關鍵字 |
|---|---|---|---|---|---|---|
| test_video | 55% | 不用（只用語音） | 不用補讀 | 100% / 0.94 | 100% / 0.92 | 100% / 0.87 |
| test_video | 55% | 不用（只用語音） | 正式版 | 95% / 0.89 | 95% / 0.86 | 95% / 0.80 |
| mit_prob_l01 | 87% | 用 | 正式版 | 90% / 0.79 | 95% / 0.82 | 95% / 0.80 |
| mit_1806_l01 | 50% | 不用（只用語音） | 不用補讀 | 72% / 0.73 | 78% / 0.71 | 83% / 0.74 |
| mit_1806_l01 | 50% | 不用（只用語音） | 正式版 | 78% / 0.65 | 83% / 0.72 | 78% / 0.81 |
| lecture2 | 70% | 用 | 正式版 | 93% / 0.83 | 87% / 0.74 | 90% / 0.74 |
| ntu_cs_12 | 56% | 不用（只用語音） | 不用補讀 | 92% / 0.74 | 96% / 0.73 | 100% / 0.74 |
| ntu_cs_12 | 56% | 不用（只用語音） | 正式版 | 88% / 0.73 | 96% / 0.70 | 96% / 0.76 |
| ntu_zhuangzi_01 | 90% | 用 | 正式版 | 86% / 0.76 | 91% / 0.76 | 91% / 0.78 |

**正式版平均**：vector Hit@3 88.4%、Hit@5 92.6%、MRR 0.774；hybrid (top10, w=1) Hit@3 91.1%、Hit@5 95.2%、MRR 0.767；vector→bm25 Hit@3 90.8%、Hit@5 95.2%、MRR 0.781

## Gemini 補讀截圖

- test_video：2/2 張讀到內容，共 2,616 token（逐張對照：results/test_video/frame_pick/vision.md）
- mit_1806_l01：20/20 張讀到內容，共 26,810 token（逐張對照：results/mit_1806_l01/frame_pick/vision.md）
- ntu_cs_12：19/20 張讀到內容，共 26,381 token（逐張對照：results/ntu_cs_12/frame_pick/vision.md）

## 回答品質

# 回答品質評估（2026-12-23 18:48）

- 資料庫：library\chroma_db（6 支影片）　生成模型：gemini-3.5-flash-lite　評審：同一個模型
- 重新排序：關　Gemini 讀前 5 段　不相關門檻：rerank < 0.02

## 有答案的題目

| 影片 | 題數 | 正確 | 部分正確 | 錯誤 | 錯誤拒答 | 檢索命中 | 引用正確 | 疑似亂編 |
|---|---|---|---|---|---|---|---|---|
| test_video | 20 | 80% | 0% | 5% | 15% | 60% | 71% | 6% |
| mit_prob_l01 | 20 | 95% | 0% | 0% | 5% | 95% | 100% | 0% |
| mit_1806_l01 | 18 | 83% | 0% | 0% | 17% | 83% | 87% | 0% |
| lecture2 | 30 | 93% | 0% | 0% | 7% | 93% | 96% | 0% |
| ntu_cs_12 | 25 | 96% | 0% | 0% | 4% | 100% | 100% | 0% |
| ntu_zhuangzi_01 | 22 | 100% | 0% | 0% | 0% | 91% | 91% | 0% |
| **全部** | 135 | 92% | 0% | 1% | 7% | 88% | 92% | 1% |

## 影片裡沒有答案的題目（應該拒答）

正確拒答：10/10（100%）


平均時間：檢索 325 ms，Gemini 2107 ms

## 沒答好的題目（請人工確認）

| 影片 | 問題 | 評分 | 檢索命中 | 回答 | 評審理由 |
|---|---|---|---|---|---|
| test_video | 101computing tutorial introduction | false_refusal | 否 | 影片內容未提及 101computing tutorial introduction。 |  |
| test_video | five take away one | false_refusal | 否 | 這支影片未涵蓋此問題。 |  |
| test_video | what happens to a statement that is not shifted to the right | false_refusal | 否 | 影片內容未提及未向右縮排的語句會發生什麼事。 |  |
| test_video | how does the lesson finish | wrong | 否 | 這堂課最後提到，使用這些規則就可以做出這樣的 passing tree，然後老師說休息10分鐘再繼續講。 | The answer describes a different lecture session involving passing trees and taking a break, which d |
| mit_prob_l01 | 機率的公理有哪些 | false_refusal | 否 | 影片中並未說明機率的公理有哪些。 |  |
| mit_1806_l01 | what shape is the set of solutions of one equation in three unknowns | false_refusal | 否 | The provided video parts do not cover the specific shape of the set of solutions for one equation in three unknowns. |  |
| mit_1806_l01 | 奇異矩陣是什麼情況 | false_refusal | 否 | 影片中未提及奇異矩陣的相關內容。 |  |
| mit_1806_l01 | 行向量的線性組合 | false_refusal | 是 | 影片內容主要在講述行向量的線性組合（Linear combination of columns）與列圖像（Row picture），並沒有專門探討「行向量的線性組合」這一特定主題的定義或推導過程。 |  |
| lecture2 | free food mailing list | false_refusal | 是 | 影片內容未提及免費食物郵件清單相關資訊。 |  |
| lecture2 | can the counting function use decimal numbers | false_refusal | 否 | 影片內容並未提及計數函數（counting function）是否可以使用小數。 |  |
| ntu_cs_12 | what are the four programming paradigms | false_refusal | 是 | The provided video parts do not cover the details of the four programming paradigms. |  |

說明：
- 正確／部分正確／錯誤：由 Gemini 評審對照「答案所在片段的逐字稿」判定。
- 錯誤拒答：影片裡有答案，系統卻說找不到。
- 檢索命中：Gemini 讀到的片段中包含答案所在片段。
- 引用正確：在有回答的題目中，附上的出處指到答案所在片段的比例。
- 疑似亂編：回答中有參考片段和讀到的片段都沒有的內容。
