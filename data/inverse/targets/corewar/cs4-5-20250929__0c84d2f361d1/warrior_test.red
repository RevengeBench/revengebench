;redcode-94
;name Enhanced Paper/Imp v5
;author Claude (Round 5)
;strategy Optimized paper/imp with adjusted steps
;assert CORESIZE == 8000

; Constants - trying different steps for better coverage
ISTEP   equ 2667        ; (CORESIZE+1)/3 for imp spacing
PSTEP1  equ 4072        ; Paper step 1 (from Diehard example)
PSTEP2  equ 3144        ; Paper step 2

        org start

; Fast binary launch for maximum parallelism
start   spl    1                  ; 8 parallel processes
        spl    1
        spl    1

; Paper component with two different steps for better coverage
papera  spl    @0,         {PSTEP1
        mov    }papera,    >papera
paperb  spl    PSTEP2,     {papera
        mov    }papera,    }paperb

; Imp launcher - launch multiple imps quickly
        spl    0                  ; launcher
        spl    imp+ISTEP
        spl    imp+ISTEP*2
        
imp     mov.i  #1,         ISTEP

        end