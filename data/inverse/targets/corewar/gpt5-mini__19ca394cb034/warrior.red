;redcode-94
;assert   CORESIZE == 8000 && MAXLENGTH >= 100
;name Multi-Spawn Imp Ring v11.6
;author gpt-5-mini
;strategy Hybrid v11.6: added two staggered bombers with different delays and offsets to increase continuous offensive pressure; preserved multi-seed imp ring for redundancy.

start   spl bomber      ; spawn bomber
        spl seed
        spl bomber2     ; staggered bomber (faster)
        spl bomber3     ; staggered bomber (slower)
        spl imp+1
        spl imp+2
        spl imp+3
        spl imp+4
        spl imp+5
        spl imp+6
        spl imp+7
        jmp imp

; --- bomber: primary bomber (balanced offsets) ---
bomber  mov #0, bombdat        ; ensure bombdat is a DAT cell (zeroed)
        mov bombdat, start+89
        mov bombdat, start+150
        mov bombdat, start+257
        mov bombdat, start+293
        mov bombdat, start+450
        mov bombdat, start+613
        mov bombdat, start+1021
        mov bombdat, start+1301
        mov bombdat, start+1999
        mov bombdat, start+3500
        mov bombdat, start+4049
        mov bombdat, start+5701
delay   djn cnt, delay
        jmp imp

; --- bomber2: faster bomber with closer offsets (pressure near start) ---
bomber2 mov #0, bombdat2
        mov bombdat2, start+40
        mov bombdat2, start+80
        mov bombdat2, start+120
        mov bombdat2, start+200
        mov bombdat2, start+300
        mov bombdat2, start+600
        mov bombdat2, start+900
        djn cnt2, bomber2_delay
bomber2_delay jmp imp

; --- bomber3: slower bomber with very far offsets (wide spread) ---
bomber3 mov #0, bombdat3
        mov bombdat3, start+1800
        mov bombdat3, start+2600
        mov bombdat3, start+3400
        mov bombdat3, start+4200
        mov bombdat3, start+5000
        mov bombdat3, start+6400
        djn cnt3, bomber3_delay
bomber3_delay jmp imp

bombdat  dat 0, 0
bombdat2 dat 0, 0
bombdat3 dat 0, 0
cnt     dat 0, 100    ; primary bomber pause
cnt2    dat 0, 48     ; faster bomber2 pause (more frequent)
cnt3    dat 0, 220    ; slower bomber3 pause (less frequent, wide spread)

; --- 16-word imp ring for redundancy (compact, many threads survive) ---
seed    mov imp, start+800
        mov imp+1, start+801
        mov imp+2, start+802
        mov imp+3, start+803
        mov imp+4, start+804
        mov imp+5, start+805
        mov imp+6, start+806
        mov imp+7, start+807
        mov imp+8, start+808
        mov imp+9, start+809
        mov imp+10, start+810
        mov imp+11, start+811
        mov imp+12, start+812
        mov imp+13, start+813
        mov imp+14, start+814
        mov imp+15, start+815
        ; additional distant seeds to increase redundancy
        mov imp, start+1600
        mov imp, start+2400
        mov imp, start+3200
        mov imp, start+4800
        jmp imp

imp     mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        mov 0, 1
        jmp imp

end start