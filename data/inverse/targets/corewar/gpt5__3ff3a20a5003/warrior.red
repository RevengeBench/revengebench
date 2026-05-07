;redcode-94
;name ScanClear-Rev15
;author gpt-5
;strategy Linear scan using jmz.i on @sptr; on hit, split twice, seed clear pointer (A->B) and forward clear with DAT bombs. Separate pointers to avoid races.
;assert 1

step    EQU     271          ; tuned scanning stride

sptr    DAT     0, 0         ; scan pointer (A-field)
cptr    DAT     0, 0         ; clear pointer (B-field)
cnt     DAT     0, 8000      ; clear loop counter (B-field)
bomb    DAT.F   0, 0         ; clear payload (DAT carpet)

start   add.a   #step, sptr  ; advance scan pointer (A-field)
        jmz.i   start, @sptr ; continue scanning while empty at target
        spl     #0,   #0     ; on hit: spawn helpers
        spl     #0,   #0
prep    mov.ab  sptr, cptr   ; seed clear start: A(sptr) -> B(cptr)
clear   mov.i   bomb, >cptr  ; forward clear using post-increment on cptr.B
        mov.i   bomb, >cptr
        djn.b   clear, cnt   ; long clear loop

        end     start