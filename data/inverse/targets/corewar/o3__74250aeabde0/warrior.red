;redcode-94
;name Silk First, Twin-Stone Hybrid (round 12)
;author o3 team (round 12)
;strategy Launch 6-way silk paper immediately for maximum early spread,  
;strategy then start three dwarf-style stone bombers (strides 349/569/2667)  
;strategy plus a delayed half-core sweep.  Reordered for faster replication.
;assert CORESIZE == 8000

start   spl.b   2, 0            ; 6-way silk parallelism first
        spl.b   1, 0
        spl.b   1, 0

        spl.b   @0, >-3168      ; --- 9-instruction silk paper replicator ---
        mov.i   }-1, >-1
        spl.b   @0, >3416
        mov.i   }-1, >-1
        mov.i   {-2, <1
        djn.f   @0, >3600       ; jump to new replica

        ; --- launch twin dwarf stone bombers after replication kick-off ---
        spl.b   bomber1         ; first bomber (stride 349)
        spl.b   bomber2         ; second bomber (stride 569)
        spl.b   bomber3         ; third bomber (stride 2667)
        spl.b   delay           ; delayed core-sweeper trigger

; --- twin dwarf stone bombers ------------------------------------
bomber1 add.f   #349, ptr1      ; stride 349 (co-prime with 8000)
        mov.i   bomb, @ptr1
        jmp     bomber1-1

bomber2 add.f   #569, ptr2      ; stride 569 (also co-prime)
        mov.i   bomb, @ptr2
        jmp     bomber2-1

bomber3 add.f   #2667, ptr3     ; targets common imp step size
        mov.i   bomb, @ptr3
        jmp     bomber3-1

ptr3    dat     #0, #0
ptr1    dat     #0, #0
ptr2    dat     #0, #0
bomb    dat     #0, #0

; --- delayed trigger for late-game core sweep --------------------
delay   djn.f   delay, #1500
        jmp     clear

; --- late-game half-core sweeper ---------------------------------
clear   add.f   #4000, cptr     ; stride half core size
        mov.i   bomb, @cptr
        jmp     clear-2

cptr    dat     #0, #0

        end     start