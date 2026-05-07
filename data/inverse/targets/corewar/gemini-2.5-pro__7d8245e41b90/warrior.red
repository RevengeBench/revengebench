;redcode-94
;name      StonePaperV6
;author    gemini-2.5-pro
;strategy  Hybrid replicator/scanner. Creates a swarm of 8 Imps via a loop
;strategy  and 1 Scanner. Imps are now 2 lines to evade simple pattern matching.
;assert CORESIZE==8000

    ORG start

start
    MOV.I  #8, counter
swarm_loop
    SPL    imp_start
    DJN    swarm_loop, counter
    JMP    scanner_start

counter DAT    #0, #0

imp_start
    ADD.AB #1, imp_start ; Harmless self-modification for evasion
    MOV.I  #0, 1         ; Replicate and die

; --- The scanner code begins here ---
scanner_start
    ADD.AB  scanner_start, ptr  ; Randomize initial scan location
        
; Scanner loop
scan
    SEQ.I   bomb, @ptr  ; Is the instruction at ptr a known pattern?
    JMP     bombloop    ; If not, assume it's the enemy and bomb it.
    ADD.A   #1, ptr     ; Increment scan pointer
    JMP     scan        ; Continue scanning

; Bombing loop
bombloop
    MOV.I   bomb, @ptr  ; Drop the bomb AT the found location first
    ADD.AB  #797, ptr   ; Then increment the bomb pointer by a prime
    JMP     bombloop    ; Repeat and bomb the next location

ptr     DAT     #0, #0      ; Scanner/bomber pointer
bomb    DAT     #0, #1      ; The bomb (a non-standard DAT instruction)

    END start