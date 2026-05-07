;redcode
;name MyWarrior
;strategy Advanced scanner/bomber with replication
start:
    ; Core scanning - look for opponents
    scan:
        ADD.ab #2667, 2      ; Jump by 1/3 of core size (for 8000 core)
        sne.x 2, @2         ; Check for non-zero values (scan)
        djn.f clear, {-2     ; If found, go to clear mode
        jmp scan              ; Continue scanning if nothing found
    
    ; Clear area where we found opponent
    clear:
        mov.i bomb, >2       ; Drop a bomb using predecrement
        mov.i bomb, }2       ; Drop another bomb using postincrement
        jmp scan             ; Return to scanning
    
    ; Bomb definition - DAT bombs that will stop enemy processes
    bomb: DAT >2667, >2667