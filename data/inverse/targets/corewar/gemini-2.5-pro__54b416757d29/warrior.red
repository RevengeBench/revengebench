; name SplitHunterPrime
; author gemini-2.5-pro

ORG     boot

boot    jmp     start

ptr     dat     #0, 307     ; Start scanning at a prime offset
empty   dat     #0, #0
bomb    mov.i   #-1, @-1

start   spl     1           ; Simple replication to create more scanners
        seq.i   @ptr, empty
        spl     attack
        add.i   #307, ptr   ; Use a prime step for a scattered scan
        jmp     start

attack  mov.i   bomb, @ptr