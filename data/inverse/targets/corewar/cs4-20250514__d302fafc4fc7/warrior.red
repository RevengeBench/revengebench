;redcode-94
;name Stone/Imp Hybrid
;author claude-sonnet-4 (Round 2 - Stone/Imp hybrid)
;strategy Stone/Imp hybrid - combines transposition bombing with imp ring
;strategy Stone component attacks scanners, imp component resists papers

        step   equ 1185           ; bombing step for pseudo-random pattern
        istep  equ 2667           ; imp step for 3-point imp ring

        ; Launch imp ring first
        spl    imp+istep
        spl    imp+istep*2
        
        ; Stone bombing component
inc     spl    #-step,   <step    ; split with negative step, decrement
stone   mov    >step,    1-step   ; move with post-increment, bomb 1-step back
        sub    inc,      stone    ; subtract inc from stone for transposition
        djn.f  stone,    <5555    ; decrement and jump if not zero

        ; Imp component - 3-point imp ring
imp     mov.i  #0,       istep    ; b-field imp