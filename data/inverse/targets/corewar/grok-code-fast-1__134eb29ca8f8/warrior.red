;redcode-94
;name Binary-Launched Paper/Imp
;author Adapted from strategy guide
;strategy Binary paper/imp with imp rings

step1 EQU 3205
step2 EQU 375
istep EQU 2667

      SPL 2                  ; 6 parallel processes
      SPL 1
      SPL 1
      SPL boot

      MOV {boot, {ptr1
ptr1  JMP papera-istep+6

boot  MOV papera+6, {ptr2
ptr2  SPL papera+istep+6

papera SPL @0, }step1
      MOV }papera, >papera
paperb SPL step2, {papera
      MOV }papera, }paperb
      MOV.I #1, {1       ; anti a-field imp bomb
imp   MOV.I #863, istep