# 回答品質評估（2026-12-24 18:47）

- 資料庫：library\chroma_db（6 支影片）　生成模型：gemini-3.5-flash-lite　評審：同一個模型
- 重新排序：關　Gemini 讀前 5 段　不相關門檻：rerank < 0.02

## 有答案的題目

| 影片 | 題數 | 正確 | 部分正確 | 錯誤 | 錯誤拒答 | 檢索命中 | 引用正確 | 疑似亂編 |
|---|---|---|---|---|---|---|---|---|
| test_video | 20 | 80% | 0% | 5% | 15% | 60% | 71% | 6% |
| mit_prob_l01 | 20 | 95% | 0% | 0% | 5% | 95% | 100% | 0% |
| mit_1806_l01 | 18 | 83% | 0% | 6% | 11% | 83% | 81% | 0% |
| lecture2 | 30 | 90% | 0% | 0% | 10% | 93% | 96% | 0% |
| ntu_cs_12 | 25 | 96% | 0% | 0% | 4% | 100% | 100% | 0% |
| ntu_zhuangzi_01 | 22 | 100% | 0% | 0% | 0% | 91% | 91% | 0% |
| **全部** | 135 | 91% | 0% | 1% | 7% | 88% | 91% | 1% |

## 影片裡沒有答案的題目（應該拒答）

正確拒答：10/10（100%）


平均時間：檢索 75 ms，Gemini 3782 ms

## 沒答好的題目（請人工確認）

| 影片 | 問題 | 評分 | 檢索命中 | 回答 | 評審理由 |
|---|---|---|---|---|---|
| test_video | 101computing tutorial introduction | false_refusal | 否 | 影片內容未提及 101computing tutorial introduction。 |  |
| test_video | five take away one | false_refusal | 否 | The video does not cover this. |  |
| test_video | what happens to a statement that is not shifted to the right | false_refusal | 否 | 影片內容未提及關於未向右縮排的陳述會發生什麼事。 |  |
| test_video | how does the lesson finish | wrong | 否 | 課程結束時提到，利用這些規則可以做出 passing tree，接著休息10分鐘再繼續。 | The system's answer describes a completely different lecture context about passing trees and taking  |
| mit_prob_l01 | 機率的公理有哪些 | false_refusal | 否 | 影片中未涵蓋此問題。影片內容主要討論離散與有限例子的機率計算，例如投擲四面骰的範例，並未列出機率的公理。 |  |
| mit_1806_l01 | what shape is the set of solutions of one equation in three unknowns | false_refusal | 否 | 影片中未涵蓋此問題的答案。 |  |
| mit_1806_l01 | 奇異矩陣是什麼情況 | false_refusal | 否 | 影片內容未涵蓋奇異矩陣的相關說明。 |  |
| mit_1806_l01 | 行向量的線性組合 | wrong | 是 | 行方程式是指我們一次看一個方程式，例如在二維情況下，每一個方程式的解都會在平面上形成一條直線。 | The question asks about linear combinations of column vectors, but the answer describes row equation |
| lecture2 | what does elif stand for | false_refusal | 是 | 影片內容未提及 elif 這個縮寫代表什麼意思，僅說明它是用於檢查下一個條件的關鍵字。 |  |
| lecture2 | free food mailing list | false_refusal | 是 | 影片內容未提及有關free food mailing list的資訊。 |  |
| lecture2 | can the counting function use decimal numbers | false_refusal | 否 | The provided video parts do not cover whether the counting function can use decimal numbers. |  |
| ntu_cs_12 | what are the four programming paradigms | false_refusal | 是 | 影片中並未提及四種程式範式（programming paradigms），僅提到程式語言大致可分成四大類以及不同的語言世代。 |  |

說明：
- 正確／部分正確／錯誤：由 Gemini 評審對照「答案所在片段的逐字稿」判定。
- 錯誤拒答：影片裡有答案，系統卻說找不到。
- 檢索命中：Gemini 讀到的片段中包含答案所在片段。
- 引用正確：在有回答的題目中，附上的出處指到答案所在片段的比例。
- 疑似亂編：回答中有參考片段和讀到的片段都沒有的內容。
