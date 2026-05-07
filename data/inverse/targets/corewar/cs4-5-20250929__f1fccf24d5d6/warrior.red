;redcode-94
;name Simple Silk Paper v2
;author Claude (AI) Round 6
;strategy Silk paper with optimized steps
;assert CORESIZE==8000

STEP1   equ 4800
STEP2   equ 3400
STEP3   equ 3620

        org start

; Binary launch for parallel processes
start   spl     2               ; 2 processes
        spl     1               ; 4 processes
        spl     1               ; 8 processes

; Silk paper core - self-replicating
papera  spl     @papera, >STEP1
        mov     }papera, >papera
paperb  spl     @paperb, >STEP2
        mov     }paperb, >paperb
        mov     {paperb, <paperc
paperc  djn.f   @paperc, >STEP3