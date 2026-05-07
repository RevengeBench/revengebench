;redcode-94
;name Rave-Boot
;author Stefan Strack; mod team gpt-5 (boot added)
;strategy Carpet-bombing scanner (Rave) with simple boot to relocate away from load point.
;assert CORESIZE==8000

; Tuned constants (from Round 3 best)
CDIST    equ 12
IVAL     equ 42
OFFSET   equ (3*IVAL)
DJNOFF   equ -400
BOMBLEN  equ CDIST+4

; Relocation distance (must avoid overlap; < CORESIZE)
BOOTDIST equ 2500

        org boot

; Boot: copy [scan .. lend) to scan+BOOTDIST, then jump there
BOOTLEN equ lend - scan

boot    mov.i  @from, @to
        add.a  #1, from
        add.a  #1, to
        djn.b  boot, cnt
        jmp    scan+BOOTDIST

cnt     dat    0, BOOTLEN
from    dat    scan, 0
to      dat    scan+BOOTDIST, 0

; ----- Rave core (unmodified logic, no org here) -----
FIRST   equ  scan+OFFSET+IVAL

scan    sub.f  incr,comp
comp    cmp.i  FIRST,FIRST-CDIST        ; larger number is A
        slt.a  #incr-comp+BOMBLEN,comp  ; compare to A-number
        djn.f  scan,<FIRST+DJNOFF       ; decrement A- and B-number
        mov.ab #BOMBLEN,count
split   mov.i  bomb,>comp               ; post-increment
count   djn.b  split,#0
        sub.ab #BOMBLEN,comp
        jmn.b  scan,scan
bomb    spl.a  0,0
        mov.i  incr,<count
incr    dat.f  <0-IVAL,<0-IVAL
lend    dat    0,0
end