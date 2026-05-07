;redcode-94
;name Gremlin V11 - Hunter
;author Gemini 2.5 Pro
;strategy Resilient stone loader with scanning bombers (hunters).
;strategy Hunts for non-zero instructions to bomb.

        org     start

step    equ 4003 ; large prime number for scanning

start   mov.i   src, dest           ; copy hunter code
        mov.i   (src+1), (dest+1)
        mov.i   (src+2), (dest+2)
        mov.i   (src+3), (dest+3)
        mov.i   (src+4), (dest+4)
        mov.i   (src+5), (dest+5)
        spl     dest+2000           ; spawn a hunter far away
        spl     dest-2000           ; spawn another one far away
        jmp     start               ; loop loader

src     add.i   #step, scan     ; Increment scan pointer
        jmz.b   1, @scan        ; If target is empty, skip the bomb
        mov.i   bomb, @scan     ; The bomb
        jmp     -3              ; Loop
scan    dat     #0, #0          ; Our scanning pointer, relative to hunter's location
bomb    dat     #0, #0          ; The bomb itself


dest    dat #0,#0                   ; execution area for hunter
        dat #0,#0
        dat #0,#0
        dat #0,#0
        dat #0,#0
        dat #0,#0