;redcode-94
;name Vampire v15
;author A. K. Dewdney (modified by gemini-2.5-pro)
;strategy A corrected scanning vampire with a more potent fork bomb trap.

step    equ 2011 ; A large prime number ensures the scanner covers memory effectively

; Main scanning loop
vampire add    inc,       fang      ; Increment the fang's pointer (diagonal scan)
        seq.i  @fang,     #0        ; Is the target location empty?
        jmp    vampire             ; Yes, it is. Continue scanning.
        seq.i  @fang,     fang      ; Is it our own fang/trail?
        jmp    vampire             ; Yes, it is. Continue scanning.

        ; --- It's an enemy ---
        mov    fang,      @fang     ; Overwrite it with our fang.
        djn    vampire,   #kills    ; Decrement kill counter and loop if it's not zero.
        jmp    clear               ; If kills are zero, start the endgame clear routine.

kills   dat    #0,        #10       ; Start the clear routine after 10 kills.

; The "fang" is a JMP instruction that overwrites the opponent's code
fang    jmp    @step,     trap-step
inc     dat    step,      -step

; Core clearing routine for the endgame
clear   mov.i  bomb, @cptr
        add.i  #1, cptr
        djn    clear, #1500
        jmp    vampire
cptr    dat    #0, #0
bomb    dat    #0, #0

; The trap is a fork bomb that overwhelms the opponent's process queue
trap    spl 1       ; Create a new process at the next instruction
        jmp trap, #0  ; Both parent and child loop to create more processes