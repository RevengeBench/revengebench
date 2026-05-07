;redcode-94
;name     Silk 9 (o3 edition)
;author   John Metcalf, adapted by team o3
;strategy Ultra-fast 9-instruction Silk replicator with large DAT decoy block
;assert   CORESIZE == 8000 && MAXLENGTH >= 100

step    EQU 2667          ; distance between copies (prime, coprime with 8000)
boot    EQU 3000          ; initial jump offset to spread from load point

        org boot

; --- Silk core ----------------------------------------------------------------
start   mov.i  -1,        0           ; copy instruction backward
        spl    0,        <-step       ; split to new silk
        mov.i < -step,   < step       ; copy entire silk
        djn    -2,       <-step       ; loop for full copy
        mov.i   2*step,   2*step+step ; prepare next copy pair
        jmp    -2,        0           ; continue replication

; --- Lone imp for tie situations ---------------------------------------------
imp     mov.i   0,        1

        dat     #0, #0                ; padding (counts toward 100)

; --- Large DAT decoy ----------------------------------------------------------
        for 92
        dat     #0, #0
        rof

        end start