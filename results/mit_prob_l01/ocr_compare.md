# OCR 模型比較（8 頁投影片，語言 en）

| 偵測模型 | 辨識模型 | 時間（含載入） | 可讀度 | 符號數 | 空格比例 |
|---|---|---|---|---|---|
| PP-OCRv4_mobile_det | en_PP-OCRv4_mobile_rec | 26.6 秒 | 95.7% | 31 | 13.5% |
| PP-OCRv5_mobile_det | en_PP-OCRv5_mobile_rec | 8.9 秒 | 97.8% | 41 | 15.5% |
| PP-OCRv5_server_det | PP-OCRv5_server_rec | 100.0 秒 | 89.9% | 43 | 10.6% |

可讀度 = 畫面上的字有多少也出現在逐字稿裡。

## frame_0001.jpg

**en_PP-OCRv4_mobile_rec**
```
LECTURE 1: Probability models and axioms
Sample space
Probabillty laws
- Axioms
Properties that follow from the axioms
.Examples
Discrete
-Continuous
Discussion
-Countable additivity
-Mathematical subtleties
Interpretations of probabilities
```
**en_PP-OCRv5_mobile_rec**
```
LECTURE 1: Probability models and axioms
Sample space
Probability laws
- Axioms
— Properties that follow from the axioms
Examples
Discrete
- Continuous
Discussion
— Countable additivity
- Mathematical subtleties
Interpretations of probabilities
```
**PP-OCRv5_server_rec**
```
LECTURE 1: Probability models and axioms
Sample space
Probabillty laws
- Axioms
- Properties that follow from the axioms
Examples
Discrete
- Continuous
Discussion
Countable additivity
- Mathematical subtleties
Interpretations of probabilities
```
## frame_0038.jpg

**en_PP-OCRv4_mobile_rec**
```
Sample space
```
**en_PP-OCRv5_mobile_rec**
```
Sample space
```
**PP-OCRv5_server_rec**
```
Sample space
```
## frame_0099.jpg

**en_PP-OCRv4_mobile_rec**
```
Sample space
List set of possible outcomes,
List must be
-Mutually exclusive
Collectively exhaustive
-At the "right"granularity
```
**en_PP-OCRv5_mobile_rec**
```
Sample space
List (set) of possible outcomes, Ω
• List must be:
- Mutually exclusive
- Collectively exhaustive
- At the "right" granularity
```
**PP-OCRv5_server_rec**
```
Sample space
List (set) of possible outcomes, Ω
Listmustbe:
- Mutually exclusive
-Collectivelyexhaustive
Atthe"right"granularity
```
## frame_0151.jpg

**en_PP-OCRv4_mobile_rec**
```
Sample space: discrete/finite example
```
**en_PP-OCRv5_mobile_rec**
```
Sample space: discrete/finite example
```
**PP-OCRv5_server_rec**
```
Sample space:discrete/finite example
```
## frame_0281.jpg

**en_PP-OCRv4_mobile_rec**
```
Probability axioms
Event: a subset of the sample space
-Probability is assigned to events
```
**en_PP-OCRv5_mobile_rec**
```
Probability axioms
Event: a subset of the sample space
- Probability is assigned to events
```
**PP-OCRv5_server_rec**
```
Probability axioms
Event:a subset of the sample space
- Probability is assigned to events
```
## frame_0430.jpg

**en_PP-OCRv4_mobile_rec**
```
Some simple consequences of the axioms
Axioms
P(A) 0
PS=1
For disjoint events:
PAUB=PA+PB
```
**en_PP-OCRv5_mobile_rec**
```
Some simple consequences of the axioms
Axioms
P(A) ≥ 0
P(Ω) = 1
For disjoint events:
P(A ∪ B) = P(A) + P(B)
```
**PP-OCRv5_server_rec**
```
Some simple consequences of the axioms
Axioms
P(A)≥0
P(Ω2)=1
Fordisjoint events:
P(A∪B)=P(A)+P(B)
```
## frame_0824.jpg

**en_PP-OCRv4_mobile_rec**
```
Probability calculation: discrete/finite example
Two rolls of a tetrahedral die
 Y=Second
roll
                X= First roll
```
**en_PP-OCRv5_mobile_rec**
```
Probability calculation: discrete/finite example
Two rolls of a tetrahedral die
Y = Second
roll
                X = First roll
```
**PP-OCRv5_server_rec**
```
Probability calculation: discrete/finite example
Two rolls of a tetrahedral die
 Y =Second
roll
                X=First roll
```
## frame_0897.jpg

**en_PP-OCRv4_mobile_rec**
```
Discrete uniform law
-Assume 2 consists of n equally likely elements
-Assume A consists of  elements
       P(A)=
                prob=
```
**en_PP-OCRv5_mobile_rec**
```
Discrete uniform law
Assume Ω consists of n equally likely elements
- Assume A consists of k elements
      P(A)=
                prob =
```
**PP-OCRv5_server_rec**
```
Title: P(A)= prob =
Discrete uniform law
- Assume Ω consists of n equally likely elements
-Assume A consistsofkelements
```