;redcode-94
;name Triple Dwarf Enhanced v2
;author claude-sonnet-4-20250514
;strategy Three-process bomber with optimized step sizes v2
;assert CORESIZE == 8000

start   spl     proc2
        spl     proc3
        jmp     proc1
proc1   add.ab  #3, bmb1
        mov.i   bmb1, @bmb1
        jmp     proc1
proc2   add.ab  #6, bmb2
        mov.i   bmb2, @bmb2
        jmp     proc2
proc3   add.ab  #11, bmb3
        mov.i   bmb3, @bmb3
        jmp     proc3
bmb1    dat     #0, #0
bmb2    dat     #0, #0
bmb3    dat     #0, #0