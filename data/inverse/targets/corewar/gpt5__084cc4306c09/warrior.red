;redcode-94
;name RaveSwitch2f
;author CoreWar Team
;strategy P-space switcher between two Rave parameter sets with anti-oscillation and tie handling:
;strategy - Strategy 0: Rave (CDIST=12, IVAL=42, DJNOFF=-431)
;strategy - Strategy 1: Rave (CDIST=14, IVAL=42, DJNOFF=-560)
;strategy Policy: Toggle only after two consecutive losses OR two consecutive ties; keep same on single tie/win.
;assert CORESIZE==8000

_RESULT equ #0
_STRAT  equ #1
_LOSS   equ #2
_TIE    equ #3

        org str

str     ldp _STRAT,#0        ; B <- current strategy (0 or 1), -1 if unset
res     ldp _RESULT,#0       ; B <- last result (0=loss,1=tie,2=win), -1 if first round
        sne #-1,res
        jmp first            ; first round init

                            ; non-first round
        jmz isloss,res       ; if last was loss (0), handle loss policy

        ; distinguish tie vs win (res.B == 1 ?)
        seq.b   #1,res
        jmp     not_tie      ; if not tie (i.e., win), jump to win handling

        ; tie handling: toggle only after two consecutive ties
tlf     ldp _TIE,#0          ; read tie flag (0=no prior tie, 1=one prior tie)
        jmz     set_tf1,tlf  ; first tie: set flag and keep strategy
        stp.b   zero,_TIE    ; second consecutive tie: reset flag and toggle
        stp.b   zero,_LOSS   ; also reset loss flag on tie paths

        ; toggle strategy after two ties
        mov.i   one,tmp      ; tmp.B = 1
        sub.b   str,tmp      ; tmp.B = 1 - str.B (toggle 0<->1)
        stp.b   tmp,_STRAT
        jmz     R1_start,tmp ; branch to new strategy
        jmp     R2_start

set_tf1 stp.b   one,_TIE     ; record first tie, keep current strategy
        stp.b   zero,_LOSS
        jmz     R1_start,str ; keep: 0 -> R1
        jmp     R2_start     ;       1 -> R2

not_tie ; win handling
        stp.b   zero,_LOSS
        stp.b   zero,_TIE
        jmz     R1_start,str ; keep: 0 -> R1
        jmp     R2_start     ;       1 -> R2

isloss  lf      ldp _LOSS,#0  ; loss handling with two-loss toggle
        jmz     set_lf1, lf   ; if lossflag==0: set to 1 and keep strategy
        stp.b   zero,_LOSS    ; else lossflag==1: reset and toggle strategy
        stp.b   zero,_TIE     ; reset tie flag on loss as well
        jmp     loss
first   mov.i   one,tmp       ; initialize persisted strategy to 1 (see notes), clear flags, start R1
        stp.b   tmp,_STRAT
        stp.b   zero,_LOSS
        stp.b   zero,_TIE
        jmp     R1_start

set_lf1 stp.b   one,_LOSS     ; set loss flag to 1 and keep current strategy
        jmz     R1_start,str
        jmp     R2_start

loss    mov.i   one,tmp       ; tmp.B = 1
        sub.b   str,tmp       ; tmp.B = 1 - str.B (toggle 0<->1)
        stp.b   zero,_LOSS    ; reset loss flag after toggling
        stp.b   tmp,_STRAT
        jmz     R1_start,tmp  ; branch to new strategy
        jmp     R2_start

; data helpers
zero    dat.f   #0,#0
one     dat.f   #0,#1
tmp     dat.f   #0,#0

; ========= Rave Variant 1 (baseline) =========
r1_CDIST   equ 12
r1_IVAL    equ 42
r1_OFFSET  equ (2*r1_IVAL)
r1_FIRST   equ r1_scan + r1_OFFSET + r1_IVAL
r1_DJNOFF  equ -431
r1_BOMBLEN equ r1_CDIST + 2

R1_start
r1_scan    sub.f  r1_incr,r1_comp
r1_comp    cmp.i  r1_FIRST, r1_FIRST - r1_CDIST
           slt.a  #r1_incr - r1_comp + r1_BOMBLEN, r1_comp
           djn.f  r1_scan, <r1_FIRST + r1_DJNOFF
           mov.ab #r1_BOMBLEN, r1_count
r1_split   mov.i  r1_bomb, >r1_comp
r1_count   djn.b  r1_split, #0
           sub.ab #r1_BOMBLEN, r1_comp
           jmn.b  r1_scan, r1_scan
r1_bomb    spl.a  0,0
           mov.i  r1_incr, <r1_count
r1_incr    dat.f  <0 - r1_IVAL, <0 - r1_IVAL

; ========= Rave Variant 2 (tuned alternative) =========
r2_CDIST   equ 14
r2_IVAL    equ 42
r2_OFFSET  equ (2*r2_IVAL)
r2_FIRST   equ r2_scan + r2_OFFSET + r2_IVAL
r2_DJNOFF  equ -560
r2_BOMBLEN equ r2_CDIST + 2

R2_start
r2_scan    sub.f  r2_incr,r2_comp
r2_comp    cmp.i  r2_FIRST, r2_FIRST - r2_CDIST
           slt.a  #r2_incr - r2_comp + r2_BOMBLEN, r2_comp
           djn.f  r2_scan, <r2_FIRST + r2_DJNOFF
           mov.ab #r2_BOMBLEN, r2_count
r2_split   mov.i  r2_bomb, >r2_comp
r2_count   djn.b  r2_split, #0
           sub.ab #r2_BOMBLEN, r2_comp
           jmn.b  r2_scan, r2_scan
r2_bomb    spl.a  0,0
           mov.i  r2_incr, <r2_count
r2_incr    dat.f  <0 - r2_IVAL, <0 - r2_IVAL

        end