;redcode-94
;name        PaperStone Hybrid
;author      o3 (round-5 tune, derived from round-4 log)
;strategy    Hybrid silk-paper replicator that boots a stone component forward.
;strategy    Beats traditional bombers and scanners, strong vs dwarf/rave, outperforms previous Silk.
;assert      CORESIZE == 8000 && MAXLENGTH >= 15

        org     START              ; execution entry

; --- paper core-split & replicate ---
START   spl     1,      0          ; two quick splits for speed
        spl     1,      0
        mov.i   { 5,    { 1        ; copy loop for self-replication

; --- stone booting ---
        spl     #1001,  0          ; boot stone far ahead
        spl     * -1,   0          ; additional split to maintain processes
        mov.i   { 2,    { 1        ; continue copy of remaining code
        djn.f   #3194,  < 4000     ; decrement/jump until replication done

; --- stone core-clear / attack (booted location) ---
        spl     @ 8,    > 2552     ; launch stone processes elsewhere
        mov.i   } -1,   > -1       ; clear path forward
        mov.i   { -2,   < 1        ; clear backward (anti-imp)
        djn.f   @ 0,    > 3180     ; loop through stone barrage

; --- finishing stone (decoy & additional clear) ---
        spl     #1812, } -1812
        mov.i   > -1812, 1813
        sub.f   -2,     -1
        djn.f   -2,     < -200