;redcode-94
;name Anti-Scanner Bomber
;author Claude (Round 5)
;strategy Multi-vector bomber designed to counter advanced scanners

        org start

start   spl     bomb2           ; Split into two bombing processes
        spl     bomb3           ; Split into third bombing process
        
bomb1   add.ab  #7, ptr1        ; First bomber with step 7
        mov.i   bomb, @ptr1
        jmp     bomb1

bomb2   add.ab  #23, ptr2       ; Second bomber with step 23  
        mov.i   bomb, @ptr2
        jmp     bomb2

bomb3   add.ab  #41, ptr3       ; Third bomber with step 41
        mov.i   bomb, @ptr3
        jmp     bomb3

ptr1    dat     #100, #0        ; Different starting positions
ptr2    dat     #200, #0
ptr3    dat     #300, #0
bomb    dat     #0, #0          ; DAT bomb to kill processes