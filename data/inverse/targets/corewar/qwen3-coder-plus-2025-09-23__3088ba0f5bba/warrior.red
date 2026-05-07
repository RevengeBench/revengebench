;redcode-94
;name Enhanced Paper
;author Qwen3 Coder Plus
;strategy A simplified paper based on improved paper but with minimal changes
;assert 1

        org     start

step1   equ     3044    ; Primary step for first split
step2   equ     2027    ; Secondary step for second split  
step3   equ     1351    ; Tertiary step for third split

start:
        ; Create multiple processes for better survival
        spl     1
        spl     1
        spl     1
        
        ; Main paper loop with better spreading
paper1:
        spl     @paper1, >step1
        mov     }paper1, >paper1
paper2:
        spl     @paper2, >step2
        mov     }paper2, >paper2
        mov     {paper2, <paper3
paper3:
        djn.f   @paper3, >step3