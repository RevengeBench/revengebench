;redcode-94
;assert 8000
;name DwarfX dual tuned (3,6) round 15
;author gpt-5-mini
;strategy 6 initial SPLS; dual-bomber with strides 3 and 6 (tuned)
start   spl     bomber
        spl     bomber
        spl     bomber
        spl     bomber
        spl     bomber
        spl     bomber
        jmp     bomber

bomber  add.ab  #3, bmb
        add.ab  #6, bmb2
        mov.i   bmb, @bmb
        mov.i   bmb2, @bmb2
        jmp     bomber

bmb     dat     #0, #0
bmb2    dat     #0, #0