# OCR 模型比較（8 頁投影片，語言 en）

| 偵測模型 | 辨識模型 | 時間（含載入） | 可讀度 | 符號數 | 空格比例 |
|---|---|---|---|---|---|
| PP-OCRv4_mobile_det | en_PP-OCRv4_mobile_rec | 24.1 秒 | 47.2% | 12 | 16.9% |
| PP-OCRv5_mobile_det | en_PP-OCRv5_mobile_rec | 6.1 秒 | 53.8% | 32 | 20.6% |
| PP-OCRv5_server_det | PP-OCRv5_server_rec | 60.1 秒 | 68.4% | 36 | 14.5% |

可讀度 = 畫面上的字有多少也出現在逐字稿裡。

## frame_0001.jpg

**en_PP-OCRv4_mobile_rec**
```
Linear Algebra
Lecture #1
W.Gilbert Strang
PROFESSOROFMATHEMATICS
MASSACHUSETTS INSTITUTE OF TECHNOLOGY
```
**en_PP-OCRv5_mobile_rec**
```
Linear Algebra
Lecture #1
W. Gilbert Strang
PROFESSOR OF MATHEMATICS
MASSACHUSETTS INSTITUTE OF TECHNOLOGY
```
**PP-OCRv5_server_rec**
```
Linear Algebra
Lecture #1
W.Gilbert Strang
PROFESSOROFMATHEMATICS
MASSACHUSETTSINSTITUTEOFTECHNOLOGY
```
## frame_0048.jpg

**en_PP-OCRv4_mobile_rec**
```
tonsn unhnems
ture
```
**en_PP-OCRv5_mobile_rec**
```
tons,n unknams
sture
```
**PP-OCRv5_server_rec**
```
iture
```
## frame_0085.jpg

**en_PP-OCRv4_mobile_rec**
```
inear Algebra
tStrang
web.mit.edu
cture
```
**en_PP-OCRv5_mobile_rec**
```
Linear Algebra 2x-y=0
            +2y=3
cture1
```
**PP-OCRv5_server_rec**
```
Linear Algebra 2x-y=0
t Strang roduction to Lieas Al -x+2y=3
web.mit.edu
cture 1
```
## frame_0106.jpg

**en_PP-OCRv4_mobile_rec**
```
Hgebra Row picture
                =3
t.eu
```
**en_PP-OCRv5_mobile_rec**
```
.Algebra 2x-y=0 Row picture
it.edu/18.0l
```
**PP-OCRv5_server_rec**
```
Algebra 2x-y=0 how picture
             x+2y=3
nt.edu/i8.o
```
## frame_0123.jpg

**en_PP-OCRv4_mobile_rec**
```
ebra
```
**en_PP-OCRv5_mobile_rec**
```
ebra 2x-y=0 Row pictur/2x-y=0
       -x +2y=3
            X=1
```
**PP-OCRv5_server_rec**
```
ebra 2x-y=0 Row picture/2x-y=0
      -x+2y=3
```
## frame_0189.jpg

**en_PP-OCRv4_mobile_rec**
```
                pictur2x-y=0
/18.06
```
**en_PP-OCRv5_mobile_rec**
```
     2x-y=0 Row pictur/2x-y=0
18.06
        AX=
nknoms
```
**PP-OCRv5_server_rec**
```
       2x-y=0 Row picturg/2x-y=0
Alyebra -x+2y=3
/18.06
```
## frame_0285.jpg

**en_PP-OCRv4_mobile_rec**
```
ofaumns linear Conbinatien
```
**en_PP-OCRv5_mobile_rec**
```
         x=
ouns
linear Combination
of alumns
```
**PP-OCRv5_server_rec**
```
linear Combination
of alumns
```
## frame_0581.jpg

**en_PP-OCRv4_mobile_rec**
```
  Can I solve Ax=b for everg b
Dothe line combs.The crluuns
```
**en_PP-OCRv5_mobile_rec**
```
  Can I Solve Ax=b for every b?
Do the ling Combs. of The crlumns
```
**PP-OCRv5_server_rec**
```
  Can I solve Ax=b for every b?
Do the line Combs. he Gumns
```