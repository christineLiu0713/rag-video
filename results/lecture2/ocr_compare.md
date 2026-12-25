# OCR 模型比較（8 頁投影片，語言 en）

| 偵測模型 | 辨識模型 | 時間（含載入） | 可讀度 | 符號數 | 空格比例 |
|---|---|---|---|---|---|
| PP-OCRv4_mobile_det | en_PP-OCRv4_mobile_rec | 117.4 秒 | 72.0% | 286 | 15.8% |
| PP-OCRv5_mobile_det | en_PP-OCRv5_mobile_rec | 25.1 秒 | 76.8% | 346 | 18.7% |
| PP-OCRv5_server_det | PP-OCRv5_server_rec | 227.6 秒 | 75.0% | 308 | 15.5% |

可讀度 = 畫面上的字有多少也出現在逐字稿裡。

## frame_0001.jpg

**en_PP-OCRv4_mobile_rec**
```
Massachusetts
Institute ol
Technology
6.0001,Fall2016
Introduction to Computer Science
and Programming in Python.
Ana Bell
      Lecture 2:Branching and Iteration
MITOPENCOURSEWARE
BY-NC-SA
```
**en_PP-OCRv5_mobile_rec**
```
Title: Introduction to Computer Science
Massachusetts
Institute of
Technology
6.0001, Fall 2016
and Programming in Python
Ana Bell
       Lecture 2: Branching and Iteration
MITOPENCOURSEWARE
MASSACHUSETTS INSTITUTE OF TECHNOLOGY (cc)BY-NC-SA
```
**PP-OCRv5_server_rec**
```
Massachusetts
Institute of
Technology
6.0001,Fall2016
Introduction to Computer Science
and Programming in Python
Ana Bell
       Lecture 2: Branching and Iteration
MITOPENCOURSEWARE
MASSACHUSETTS INSTITUTE OF TECHNOLOGY (c)BY-NC-SA
```
## frame_0043.jpg

**en_PP-OCRv4_mobile_rec**
```
Title: STRINGSE
letters, special characters spaces, digits
enclose in quotation marks or single quotes
  hi = "hello there"
"concatenate strings
  name = "ana"
  greet = hi + name
  greeting = hi + " " + name
do some operations on a string as defined in Python docs
  silly = hi ++ name * 3
```
**en_PP-OCRv5_mobile_rec**
```
Title: STRINGS
letters, special characters, spaces, digits
enclose in quotation marks or single quotes
  hi = "hello there"
concatenate strings
  name = "ana"
  greet = hi + name
  greeting = hi + " " + name
do some operations on a string as defined in Python docs
  silly = hi +  " + name * 3
```
**PP-OCRv5_server_rec**
```
Title: STRINGS
letters, special characters, spaces,digits
enclose in quotation marks or single quotes
  hi = "hello there"
"concatenate strings
  name = "ana"
  greet = hi + name
  greeting=hi +""+name
do some operations on a string as defined in Python docs
  silly =hi +""+name *3
```
## frame_0168.jpg

**en_PP-OCRv4_mobile_rec**
```
                /lectures/lec2_branch_loops.py
 2## EXAMPLE: strings wdir='C:/Users/Ana/Docunents/MIT/6/Fal116/1e
                <tures')
 4hi=hello there hello thereana
  5name=ana
  6greet=hi+ nane In [28]
 7print(greet) runfi1e(C:/Users/Ana/Docunents/HIT/6/Fa1116
 8greeting =hi+ +name /lectures/lec2_branch_loops.py",
 9print(greeting wdir='C:/Users/Ana/Docunents/M1T/6/Fal116/1e
10silly=hi+ +nane)3 <tures') he11o thereana
11print(silly) hello there ana
                In [29]:
14# EXAMPLEoutput runfile(*C:/Users/Ana/Docunents/MIT/6/Fa1116
15#es /lectures/1ec2_branch_1oops.py*,
 16#x=1 wdir='C:/Users/Ana/Docurents/MIT/6/Fa1116/1e
17#print(x) ctures')
18#x_str= strx) hell1o thereana hello there ana
19#printy fav nunber i5,xx=x hello there ana ana ana
In30
```
**en_PP-OCRv5_mobile_rec**
```
Title: 7print(greet) 9print(greeting)
                /lectures/lec2_branch_loops.py"
 2## EXAMPLE: strings wdir='C:/Users/Ana/Documents/MIT/6/Fal116/le
                ctures")
 4hi = "hello there" hello thereana
 Sname = "ana"
 6greet = hi + name In {28]:
                runfile(*C:/Users/Ana/Docunents/MIT/6/Fal116
 sgreeting = hi +  + name /lectures/lec2_branch_loops.py".
                wdir='C:/Users/Ana/Documents/MIT/6/Fall16/le
10βilly = hi + (""+ name)*3 ctures") hello thereana
11print(silly) hello there ana
                In {29]:
14## EXAMPLE: output runfile(*C:/Users/Ana/Documents/MIT/6/Fal116
                /lectures/lec2_branch_loops.py",
 16#x = 1 wdir='C:/Users/Ana/Docunents/MIT/6/Fal116/le
17#print(x) ctures")
18#x_str = str(x) 19#print("my fav number is", x, "", "x=", x) hello thereana hello there ana hello there ana ana ana
20#print("my fav number is", x_str + "," + "x=" + x_$:
                In [30]:
```
**PP-OCRv5_server_rec**
```
                /lectures/lec2branch loops.py
 2## EXAMPLE:strings wdir='C:/Users/Ana/Documents/MIT/6/Fall116/le
                ctures")
 4hi ="hello there" hello thereana
 5name="ana"
 6greet = hi + nae In [28]:
 7print(greet) runfile(C:/Users/Ana/Documents/HIT/6/Fall16
 8greeting=hi+ +name /lectures/lec2_branch_loops.py,
 9print(greeting) wdir='C:/Users/Ana/Documents/MiT/6/Fal116/le
10silly=hi+{"+name）*3 ctures") hello thereana
11print（silly） hello there ana
                In [29]：
14 EXAMPLE:output runFile(C:/Users/Ana/Documents/MIT/6/Fal116
                /lectures/lec2 branch loops.py
16=x=1 wdir='C:/Users/Ana/Docunents/MIT/6/Fall116/le
17#print(x) ctures")
18x_str=str(x） hello thereana
hello there ana
19#print("myfav number is,x,".，"x=",x) hello there ana ana ana
20print（"myfavnumber is,x_str+".+"x=”+x_
21#print（"myfavnumber ts+x_str+”+"x”+ In [30]:
```
## frame_0265.jpg

**en_PP-OCRv4_mobile_rec**
```
COMPARISON OPERATORS ON
int, float, string
" 1 and j are variable names.
comparisons below evaluate to a Boolean
i> j
i >= j
i<j
i<=j
i =- j > equality test, True if i is the same as j
i != j  inequality test, True if i not the same as j
```
**en_PP-OCRv5_mobile_rec**
```
COMPARISON OPERATORS ON
int, float, string
i and j are variable names
comparisons below evaluate to a Boolean
i > j
i >= j
i < j
i <= j
i == j  equality test, True if i is the same as j
i != j  inequality test, True if i not the same as j
```
**PP-OCRv5_server_rec**
```
Title: int, float, string
COMPARISON OPERATORS ON
i and j are variable names
comparisons below evaluate to a Boolear
$i>j
$i>=j
i<j
i<=j
i==j→equality test,True if i is the same as j
i!=j→inequality test,True ifi not the same as j
```
## frame_0315.jpg

**en_PP-OCRv4_mobile_rec**
```
Title: LOGIC OPERATORS ON booIs
" a and b are variable names (with Boolean values)
not a True if ais False
False if a is True
a and b Trueif bothare True
True if either or both are True
Aand B AorB
True True True True
True False False True
False True False True
False False False False
```
**en_PP-OCRv5_mobile_rec**
```
LOGIC OPERATORS ON bools
a and b are variable names (with Boolean values)
not a → True ifais False
False if a is True
a and b  True if both are True
a or b  True if either or both are True
A and B AorB
True True True True
True False False True
False True False True
False False False False
```
**PP-OCRv5_server_rec**
```
Title: LOGIC OPERATORS ON bools
a andb are variable names{with Boolean values
not a True if a is False
False if a is True
a and b  True if both are True
a or b True if either or both are True
A and B AorB
True True True True
True False False True
False True False True
False False False False
```
## frame_0401.jpg

**en_PP-OCRv4_mobile_rec**
```
Title: CONTROL FLOW - BRANCHING
fcondition>: 1f <condition>:
    <expressica> <expression>
    <expressioa> <expression>
                elif <condit ion>:
if <condition>: <exgression>
    <expressica> <exgression>
    <expressioa>
elset
else: <expression>
    <expressioa> <exgression>
    <expression>
    <condition>hasavalue True or False
    evaluate expressions in that block if<condition> is True
```
**en_PP-OCRv5_mobile_rec**
```
Title: CONTROL FLOW - BRANCHING
    condition>: if <condition>:
    <expression> <expression>
    <expression> <expression>
                elif <condition>:
if <condition>; <expression>
    <expression> <expression>
    <expression>
                else:
else: <expression>
    <expression> <expression>
    <expression>
   • <condition> has a value True or False
   evaluate expressions in that block if <condit ion> is True
```
**PP-OCRv5_server_rec**
```
Title: CONTROL FLOW -BRANCHING
                if <condition>:
    <expression> <expression>
    <expression> <expression>
                elif <condition>:
if <condition>: <expression>
    <expression> <expression>
    <exptession>
                else:
else: <expression>
    <expression> <expression>
    <expression>
    <condition>hasa value True or False
    evaluate expressions in that block if <condition> is True
```
## frame_0580.jpg

**en_PP-OCRv4_mobile_rec**
```
Title: while LOOPS
 CONTROL FLOW:
while <condition>:
    <expression>
     <expression>
 <condition> evaluates to a Boolean
- if <condition> is True, do all the steps inside the
while code block
check<condition> again
 -repeat until<condition> is False
```
**en_PP-OCRv5_mobile_rec**
```
Title: CONTROL FLOW: while LOOPS
while <condition>:
    <expression>
    <expression>
<condition> evaluates to a Boolean
if <condit ion> is True, do all the steps inside the
while code block
check <condition> again
repeat until <condition> is False
```
**PP-OCRv5_server_rec**
```
Title: CONTROL FLOW: while LOOPS
while <condition>:
     <expression>
    <expression>
<condition> evaluates to a Boolean
 if<condition> is True,do all the steps inside the
while code block
check<condition> again
 repeat until <condition> is False
```
## frame_0656.jpg

**en_PP-OCRv4_mobile_rec**
```
53#num =int(inputEnter a number:"))
54#if num % 2 z= 0
      print(nunber is even")
56#else:
       print(number is odd)
Go left or rsght?1
You got out of the Lost Forest!
61## EXAMPLE while Loops to/
62## Try exponding this code to show a sod face if yoi In [36]:
63## twice and flip the toble any more times than tho:
64## Hint: use a counter
66#n = input(You are in the Lost Forest\n***
67#while n == *right" or n == Right":
    n = input(*You Gre in the Lost Forest\n*****
69#print(\nVou got out of the Lost Forest!(n\o/")
73#n = 0
```
**en_PP-OCRv5_mobile_rec**
```
53#num = int(input("Enter a number: "))
54#if num % 2 == θ:
55#print("number is even")
 56#else:
       print("number is odd")
Go left or right? 1
You got out of the Lost Forest!
61## EXAMPLE: while Loops
62#w Try expanding this code to show a sad face if yoi 63## twice and flip the table any more times than tha: In [36]: |
64## Hint: use a counter
66#n = input("You are in the Lost Forest\n**********
67#while n == "right" or n == "Right":
68# n = input("You are in the Lost Forest\n*****
69#print("\nYou got out of the Lost Forest!\nlo/")
73#n = θ
```
**PP-OCRv5_server_rec**
```
53#num = int(input("Enter a number:"))
54#if num % 2== 0:
print（"number is even"）
56#else:
       print("number is odd")
Go left or right? 1
You got out of the Lost Forest!
61##EXAMPLE:while loops
62# Try expanding this code to show a sod foce if yoi In [36]:
63## twice and flip the toble any more times than tha
64# Hint:use a counter
66#n=input(You are in the Lost Forestn*.*.
67mhilen =="right”orn =="Right":
68n= input("You are in the Lost Forest\n*****
69#print（"\nYou got out of the Lost Forestfin\o/")
73n=0
```