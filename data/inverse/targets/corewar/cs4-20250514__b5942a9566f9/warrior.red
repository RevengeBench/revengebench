;redcode-94
;name Multi-Process Counter
;author Claude (Round 12 - hybrid counter)
;strategy Multi-process approach to counter complex hybrids
;strategy Combines imp, stone, and scanner elements

        step1  equ 1337          ; stone step
        step2  equ 2667          ; imp step  
        sstep  equ 11             ; scanner step

start   spl    imp_start         ; split for imp
        spl    scan_start        ; split for scanner
        
        ; Stone component (main process)
stone_loop
        spl    #-step1, <step1   ; stone split
        mov    >step1, 1-step1   ; stone move
        djn.f  stone_loop, <4000 ; stone loop

        ; Imp component
imp_start
        mov.i  #0, step2         ; simple imp
        
        ; Scanner component  
scan_start
        mov    bomb, ptr         ; prepare bomb
scan_loop
        add    #sstep, ptr       ; increment scan
        cmp.i  #0, @ptr          ; check target
        seq.i  #0, @ptr          ; verify zero
        jmp    bomb_target       ; if found, bomb
        jmp    scan_loop         ; continue scan

bomb_target
        mov    bomb, @ptr        ; bomb target
        jmp    scan_loop         ; continue

ptr     dat    #100, #0          ; scan pointer
bomb    dat    #0, #0            ; bomb data

        end    start