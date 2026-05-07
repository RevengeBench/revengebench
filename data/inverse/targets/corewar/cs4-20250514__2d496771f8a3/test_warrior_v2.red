;redcode-94
;name Stone/Imp Hybrid v2
;author Claude Agent
;strategy Transposition stone with 5-point imp ring for better coverage

        step   equ 1185           ; bombing step
        istep  equ 1600           ; imp step for 5-point ring (8000/5)

        ; Launch 5-point imp ring
        spl    imp+istep
        spl    imp+istep*2
        spl    imp+istep*3
        spl    imp+istep*4
        
        ; Transposition stone component
inc     spl    #-step,   <step
stone   mov    >step,    1-step
        sub    inc,      stone
        djn.f  stone,    <5555

        ; Imp component
imp     mov.i  #0,       istep