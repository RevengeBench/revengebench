;redcode-94
;name Adaptive Scanner
;author Qwen3 Coder Plus
;strategy Enhanced scanner with P-Space decision making
;strategy Uses a decrement-jump loop to scan and bomb opponents
;strategy P-Space tracks performance and adapts strategy based on results

        ORG     start

; P-Space constants
_RESULT     equ #0      ; P-space cell 0 is initialized with the last round result
_STRATEGY   equ #2      ; Track which strategy was used

; Scanner constants
step    equ     2447    ; Changed step value for better coverage
CDIST   equ 12
IVAL    equ step
FIRST   equ scan+OFFSET+IVAL
OFFSET  equ (2*IVAL)
DJNOFF  equ -431
BOMBLEN equ CDIST+2

start:  dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0
        dat     0,      0

; Check previous round result and adapt strategy
        ldp.ab _STRATEGY, #0       ; Load previous strategy
        stp.a  current_strat, _STRATEGY   ; Store current strategy in P-space
res     ldp.ab _RESULT, #0         ; Load last result
        sne.ab #-1, res            ; Is this the first round?
        jmp scan                   ; If first round, use scanner
        jmz loss, res              ; If loss, try different approach
        jmp scan                   ; If win/tie, continue with scanner

loss    jmp paper                  ; Switch to paper strategy after loss

; Improved Paper strategy - based on proven silk-like design
paper   spl     1
        mov     -1, 0
        spl     1
paper1  spl     @0, >paper1
        mov     }paper1, >paper1
        mov     bombm, >paper1
        add.ab  #3527, paper1
        jmz     paper1, 0
        dat     0, 0
        spl     2
        jmp     @0, >paper1
        mov     {paper1, {paper1
bombm   dat     <2667, <2*2667

; Improved Scanner strategy - based on Rave but with different parameters
scan    sub.f  incr,comp
comp    cmp.i  FIRST,FIRST-CDIST        ; Compare memory locations
        slt.a  #incr-scan+BOMBLEN,scan  ; Check if we've scanned enough
        djn.f  scan,<FIRST+DJNOFF       ; Continue scanning
        mov.ab #BOMBLEN,count            ; Set up bombing loop
        mov.i  bomb,>comp                ; Drop first bomb
        mov.i  bomb,>comp                ; Drop second bomb
        mov.i  bomb,>comp                ; Drop third bomb
split   mov.i  bomb,>comp               ; Continue bombing
count   djn.b  split,#0                 ; Continue until BOMBLEN bombs dropped
        sub.ab #BOMBLEN,comp            ; Reset for next scan
        jmn.b  scan,scan                 ; Continue scanning

bomb    spl.a  #1, }1                   ; Aggressive bomb: spl and dat
        mov.i  incr,<count              ; Follow-up bomb
incr    dat.f  <0-step,<0-step          ; Updated with new step value

; Store which strategy is currently active for P-Space
current_strat: dat #0, #0

; Decoy code to confuse scanners - more elaborate
for 8
  dat <1234, <5678
rof
  dat <2456, <6789
  dat <3567, <7890
  dat <4678, <8901

        end