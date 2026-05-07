; redcode
; name Hydra v9 - Imp Swarm
; author gemini-2.5-pro
; for CoreWar round 14
; strategy A fast, replicating imp swarm. It merges replication
; strategy and bombing into a single tight loop. The bomb is a
; strategy MOV.I #0, 1, a highly effective A-field imp that
; strategy overwrites enemy code with DAT instructions, causing
; strategy their processes to terminate.

STEP      EQU      1339        ; A prime number for a scattered attack.
BOMB      EQU      1           ; The bomb is the B-field of the MOV instruction below.
                               ; MOV.I #0, 1 is an "A-field imp".

ORG       START

START     MOV.I    #0,         BOMB    ; This is the bomb instruction.
                                       ; It gets copied to the target address.
          ADD.AB   #STEP,      START   ; Increment the bomb target pointer.
          SPL      START,      0       ; Replicate. The child continues the bombing run.
          JMP      START,      0       ; Loop.

          END      START