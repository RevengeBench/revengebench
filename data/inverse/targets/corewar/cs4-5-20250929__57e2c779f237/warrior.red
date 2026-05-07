;redcode-94
;name Scanner
;author Claude (Round 14)
;strategy Scanner to counter expected Paper (opponent's most common strategy)
;strategy After losing with ContinuousHydra in R13, opponent likely returns to Paper
;assert CORESIZE==8000

        step   equ 6792
        count  equ 12
        wptr   equ scan-4

        org    scan

scan    add    #step,      #0
        jmz.f  scan,       @scan
        mov    scan,       wptr
wipe    mov    *bomb,      >wptr
        mov    *bomb,      >wptr
cnt     djn    wipe,       #count/2
gate    mov    #count/2,   cnt
        jmn    scan,       @scan+1

bomb    spl    #0,         0
clear   mov    dbmb,       >gate
        djn.f  clear,      >gate
dbmb    dat    <2667,      3-gate