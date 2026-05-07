;redcode-94
;name XTC Scanner v4 with Enhanced Decoy - Final Tweak
;author Improved Coder
;strategy XTC Scanner v4 with enhanced decoy and optimized bombing
;assert 1

; Enhanced decoy that looks more like real code to confuse scanners
decoy   dat #100, #200
        dat #300, #400
        dat #500, #600
        spl #700, #800
        mov #900, #1000
        add #1100, #1200
        jmp #1300, #1400
        dat #1500, #1600
        dat #1700, #1800
        dat #1900, #2000
        dat #2100, #2200
        dat #2300, #2400
        dat #2500, #2600
        dat #2700, #2800
        dat #2900, #3000
        dat #3100, #3200
        dat #3300, #3400
        dat #3500, #3600
        dat #3700, #3800
        dat #3900, #4000

        step   equ 6793
        count  equ 16
        wptr   equ scan-4

scan    add    #step,      scan
        jmz.f  scan,       @scan
        mov    scan,       wptr
wipe    mov    *bomb,      >wptr
        mov    *bomb,      >wptr
        mov    *bomb,      >wptr  ; Additional bomb to make wipe more aggressive
cnt     djn    wipe,       #count/2
gate    mov    #count/2,   cnt
        jmn    scan,       @scan+1

bomb    spl    #0,         0
dbomb   dat    <2667,      <2667
clear   mov    dbomb,      >gate
        mov    dbomb,      >gate
        djn.f  clear,      >gate