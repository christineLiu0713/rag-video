# RAG 教學影片智慧搜尋

學生用問題搜尋教學影片，系統回答並附上影片時間和截圖；老師可以審核聽錯的字。

```
├─ 1_video/        影片處理：截圖、OCR、語音辨識、切片段、建資料庫
├─ 2_search_qa/    檢索與問答
├─ 5_review/       老師審核錯字
├─ settings.json   參數
└─ requirements.txt
```

以下是後端函式回傳的資料：

## 問答

`2_search_qa/code/rag.py`：`VideoRAG().ask(問題, videos=["lecture1"])`。`videos` 內填入要搜尋的影片，空白代表搜尋全部。

```json
{
  "status": "ok",
  "answer": "回答文字",
  "sources": [
    {"video": "lecture1", "start": 141.3, "end": 186.8, "time": "02:21-03:06", "image": "截圖的檔案路徑"}
  ]
}
```

| `status` | 狀態意思 |
|---|---|
| `ok` | 顯示回答和出處，點時間跳到影片的 `start` 秒 |
| `not_found` | 影片裡沒有答案，顯示 `answer`，沒有出處 |
| `error` | 多半是 Gemini 額度用完，請學生稍後再試 |
| `no_llm` | 後端沒有載入 Gemini，通知後端 |

- 回答約需 2～4 秒。
- 每一題獨立回答，目前不支援追問。

可以搜尋的影片列在處理後產生的 `library/videos.json`：

```json
{"videos": [{"name": "lecture1", "language": "en", "chunks": 65}]}
```

## 老師審核

`5_review/code/review.py`：`build_review("results/lecture1")` 
回傳可能聽錯的詞，並給出建議更改的詞，上傳者可以選擇改或不改。

```json
{
  "glossary_suggestions": [
    {"from": "南明", "to": "南冥", "count": 5, "auto": true,
     "examples": [{"start": 634.6, "text": "到遙遠的南明去了。"}]}
  ]
}
```

`auto` 是 `true` 表示系統會先自動改，老師按「不對」就不改。

老師決定後，程式執行：

```python
decide("lecture1", accept=[("南明", "南冥")], reject=[("難民", "南冥")])   # 自己輸入的字也放 accept
apply("lecture1")                                                         # 在 apply_review.py，更新影片文字和搜尋資料
```
`decide()` 會把結果做成兩張術語表，分為要改跟不要改。
`apply()` 會依照結果重建搜尋資料，可能要幾分鐘，畫面要顯示處理中。

## 在自己的電腦執行（Windows、Python 3.11）

```powershell
winget install Gyan.FFmpeg
py -3.11 -m pip install paddlepaddle==3.2.2 paddleocr==3.7.0

py -3.11 -m venv --system-site-packages venv
.\venv\Scripts\Activate.ps1
python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126
python -m pip install -r requirements.txt
```

取得 Gemini 金鑰後，存成 `gemini_key.txt`。

要先處理一支影片才能發問：

```powershell
python 1_video/code/pipeline.py 影片.mp4 --name lecture1 --lang en     # 中文用 zh
python 2_search_qa/code/answer.py -q "問題"
```

最新處理的影片放在 `output/`，處理下一支時才會移到 `results/<名稱>/`。審核和補讀只能用已經在 `results/` 的影片。

OCR讀不好的畫面，可以用 `1_video/run/run_read_frames.bat` 交給 Gemini 補讀。
