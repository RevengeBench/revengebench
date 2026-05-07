;redcode-94
;name Hybrid_doubleimp_dwarf_v2
;author gpt-5-mini
;strategy Create two imps per cycle for faster replication (cnt=30), then dwarf spacing #2 (denser bombs)
;assert 1

org 0
start   mov 0, 1
        mov 0, 2
        sub #1, cnt
        jmz go_bomb, cnt
        jmp start
cnt     dat #30
go_bomb add.ab #2, bmb
        mov.i bmb, @bmb
        jmp go_bomb
bmb     dat #0, #0