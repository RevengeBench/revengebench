;name StoneDwarf_R15_P3_Dual
;author A. K. Dewdney (modified by gemini-2.5-pro)
;strategy Dual bomber with intervals 3 and 11.

START   ADD #3, bomb      ; Increment the pointer for the first bomber
        MOV bomb, @bomb   ; Copy the DAT bomb to the target address
        JMP START2        ; Jump to the second bomber

bomb    DAT #0, #1        ; The pointer and the bomb for the first bomber

START2  ADD #11, bomb2    ; Increment the pointer for the second bomber
        MOV bomb2, @bomb2 ; Copy the DAT bomb to the target address
        JMP START         ; Jump back to the first bomber

bomb2   DAT #0, #501      ; The pointer and the bomb for the second bomber

END START