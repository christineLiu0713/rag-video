# OCR 模型比較（8 頁投影片，語言 zh）

| 偵測模型 | 辨識模型 | 時間（含載入） | 可讀度 | 符號數 | 空格比例 |
|---|---|---|---|---|---|
| PP-OCRv4_mobile_det | PP-OCRv4_mobile_rec | 31.7 秒 | 63.0% | 55 | 13.8% |
| PP-OCRv5_mobile_det | PP-OCRv5_mobile_rec | 17.0 秒 | 61.4% | 51 | 13.5% |
| PP-OCRv5_server_det | PP-OCRv5_server_rec | 142.8 秒 | 62.1% | 60 | 14.7% |

可讀度 = 畫面上的字有多少也出現在逐字稿裡。

## frame_0003.jpg

**PP-OCRv4_mobile_rec**
```
National Taiwan n University
Opencourseware
臺大开放式課程
```
**PP-OCRv5_mobile_rec**
```
National Taiwan University
OpenCourseWare
臺大開放式課程
```
**PP-OCRv5_server_rec**
```
National Taiwan University
OpenCourseWare
臺大開放式課程
```
## frame_0031.jpg

**PP-OCRv4_mobile_rec**
```
Basic
CC++ enCourseWare
Java
```
**PP-OCRv5_mobile_rec**
```
Basic
enCourseWare
Java
```
**PP-OCRv5_server_rec**
```
ofMIs) basic
enCourseware
java
```
## frame_0336.jpg

**PP-OCRv4_mobile_rec**
```
OpenCourseWare NationalTaiwanUniversity
LISP 臺大開放式課程
ML Schema
Functional
                C++
Machine FORTRAN BASIC Smalltalk Visual Basic Java Object-orient
Languages COBOL ALGOL APL Pascal Imperative
GPSS Prolog
Declarative
1950 1960 1970 1980 1990 2000
```
**PP-OCRv5_mobile_rec**
```
Title: ML Schema
OpenCourseWare National Taiwan University
LISP 臺大開放式課程
Functional
                C++
MachineFORTRAN BASIC Smalltalk Visual Basic Java Object-orient
Languages COBOL ALGOL APL Pascal Imperative
GPSS Prolog
Declarative
1950 1960 1970 1980 1990 2000
```
**PP-OCRv5_server_rec**
```
Title: Languages COBOL ALGOL APL
OpenCourseware National Taiwan University
LISP 臺大開放式課程
ML Schema
Functional
                C++
Machine FORTRAN Basic Smalltalk Visual Basic Java Object-orient
Pascal Imperative
GPSS Prolog
Declarative
1950 1960 1970 1980 1990 2000
```
## frame_0570.jpg

**PP-OCRv4_mobile_rec**
```
Title: bits
OpenCourseware Falwan Univarslly
臺大用放政
ind_count Numbers))
```
**PP-OCRv5_mobile_rec**
```
OpenCourse
ind.count Numbers))
```
**PP-OCRv5_server_rec**
```
Lal Talwan Univarslly
OpenCourseware
臺大開放
ind_count Numbers))
```
## frame_0628.jpg

**PP-OCRv4_mobile_rec**
```
Title: nbers)) (fy)
Na:lonal Taiwan Univers
Dpencoursewa
臺大開放式課程
```
**PP-OCRv5_mobile_rec**
```
Title: nbers)) (fxy)
opencoursewa Natlonal Taiwan Univers
臺大開放式課程
```
**PP-OCRv5_server_rec**
```
Title: f(x,y) (fxy)
Natlonal Taiwan Univers 台大開放式課程 Opencoursewae
nbers))
```
## frame_0815.jpg

**PP-OCRv4_mobile_rec**
```
Title: Homogeneous array Heterogeneous array array[0..5,0..2] of integer;
Natlonal Taiwan University
臺大開放式課程
FORTRAN
INTEGER a（6,3）
Pascal a:
C/C++ int a[5][2];
                [251
Rating
```
**PP-OCRv5_mobile_rec**
```
Title: Homogeneous array Heterogeneous array array[0.、5,0..2] of inteqer; C/C++ int a[5}[2]；
Natlonal
臺大開放式課程
FORTRAN
          INTEGER a(6,3)
Pascal a:
                e[25]
```
**PP-OCRv5_server_rec**
```
Title: Homogeneous array Heterogeneous array array[0..5,0..2] of integer;
臺大開放式課程
FORTRAN
          INTEGER a(6,3)
pascal a:
c/c++ int a[5][2];
               c/c
                ne[25];
Rating;
```
## frame_0950.jpg

**PP-OCRv4_mobile_rec**
```
臺大開放式課程
if (B)S1
else S2;
while (B)
 switch (N)
 {case Cl:Sl:break;
   case C2:s2;break;
   case C3:s3;break;
```
**PP-OCRv5_mobile_rec**
```
Natlonal Taiwan University
臺大開放式課程
iE (B) S1
else S2;
while (B)
switch (N)
 {case cl: Sl;break;
   case c2: S2;break;
   case c3: s3;break;
```
**PP-OCRv5_server_rec**
```
Opeire Natlonal Taiwan University
臺大開放式課程
if (B) S1
else S2;
while (B)
 switch (N)
 { case C1: sl;break;
   case c2: s2;break;
   case C3: S3;break;
```
## frame_1483.jpg

**PP-OCRv4_mobile_rec**
```
                Na:ional  Tａiw a ｎ Uni versity
Opencourseware
臺大開放式課程
C= b+100
```
**PP-OCRv5_mobile_rec**
```
Title: 臺大開放式課程
National Taiwan University
OpenCourseWare
```
**PP-OCRv5_server_rec**
```
Title: 臺大開放式課程
National Taiwan University
OpenCourseWare
```