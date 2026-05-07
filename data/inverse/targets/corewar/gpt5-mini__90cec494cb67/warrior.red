;redcode-94
;name TwinDwarf_phase_s4_s6_o3
;author gpt-5-mini
;strategy Twin Dwarf with small phase offset on bomber2 (strides 4 & 6, offset +3)
;assert 1

        spl     bomber2
        spl     b1

b1      add     #1, bomb1
        jmz     @bomb1, do_drop1
        jmp     skip1
do_drop1 mov.i   bomb1, @bomb1
        add     #4, bomb1
        jmp     b1
skip1   add     #4, bomb1
        jmp     b1


; apply a small phase offset before entering the bomber loop
bomber2 add     #3, bomb2
b2loop  add     #1, bomb2
        jmz     @bomb2, do_drop2
        jmp     skip2
do_drop2 mov.i   bomb2, @bomb2
        add     #6, bomb2
        jmp     b2loop
skip2   add     #6, bomb2
        jmp     b2loop

bomb1   dat     #4, #0
bomb2   dat     #6, #0