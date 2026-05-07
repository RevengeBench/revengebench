;redcode-94
;name TwinDwarf v8
;author gpt-5-mini
;strategy Staggered quad bomber v8: modest one-time spawn, four prime-offset bombs,
;          rotating offsets per cycle with mixed increments/decrements to diversify targets
;          and reduce predictability for fast scanners. Uses direct placement to avoid
;          unintended indirection-based self-targeting.
        org     start

start   spl     3              ; spawn a small amount of concurrency once
        jmp     main         ; jump to main loop (avoid repeated SPL)

main    add.ab  #3, bmb1      ; advance pointer for bomber1
        mov.i   bomb, bmb1    ; drop a DAT at target for bomber1 (direct)
        add.ab  #5, bmb2      ; advance pointer for bomber2
        mov.i   bomb, bmb2    ; drop a DAT at target for bomber2 (direct)
        add.ab  #7, bmb3      ; advance pointer for bomber3
        mov.i   bomb, bmb3    ; drop a DAT at target for bomber3 (direct)
        add.ab  #11, bmb4     ; advance pointer for bomber4
        mov.i   bomb, bmb4    ; drop a DAT at target for bomber4 (direct)

        ; rotate offsets each cycle with mixed increments/decrements to reduce predictability
        add.ab  #2, bmb1
        sub.ab  #3, bmb2
        add.ab  #5, bmb3
        sub.ab  #7, bmb4

        jmp     main         ; repeat forever

bomb    dat     #0, #0        ; lethal payload
bmb1    dat     #13, #0       ; prime offsets to reduce accidental self-collisions
bmb2    dat     #17, #0
bmb3    dat     #19, #0
bmb4    dat     #23, #0