;redcode-94
;assert 1
;name QuadDwarfV15
;author gpt-5-mini
;strategy Quad bomber v15: spawn four parallel bomb streams (spl), prime strides (#7,#11,#13,#17).
;          One stream handles anti-imp every freq loops by zeroing bomb targets.
;          Parallel streams increase bombing throughput and robustness.

        ; spawn 3 extra processes for parallel streams, continue to stream4 in this process
start   spl     s1
        spl     s2
        spl     s3
        jmp     s4

; stream 1: stride 7
s1      add.i   #7,  bomb
        seq     @bomb, #0
        jmp     s1_dat
        mov.i   bomb, @bomb
        jmp     s1_cont
s1_dat  mov.i   #0, @bomb
s1_cont jmp     s1

; stream 2: stride 11
s2      add.i   #11, bomb2
        seq     @bomb2, #0
        jmp     s2_dat
        mov.i   bomb2, @bomb2
        jmp     s2_cont
s2_dat  mov.i   #0, @bomb2
s2_cont jmp     s2

; stream 3: stride 13
s3      add.i   #13, bomb3
        seq     @bomb3, #0
        jmp     s3_dat
        mov.i   bomb3, @bomb3
        jmp     s3_cont
s3_dat  mov.i   #0, @bomb3
s3_cont jmp     s3

; stream 4: stride 17 + manage anti-imp counter
s4      add.i   #17, bomb4
        seq     @bomb4, #0
        jmp     s4_dat
        mov.i   bomb4, @bomb4
        jmp     s4_cont
s4_dat  mov.i   #0, @bomb4
s4_cont add.i   #1,  cnt      ; increment loop counter (only this stream manages anti-imp)
        seq     cnt, freq       ; if cnt == freq skip next jmp (i.e., perform anti-imp)
        jmp     s4               ; otherwise continue streaming
        mov.i   #0, @bomb       ; anti-imp immediate DAT write to all bomb targets
        mov.i   #0, @bomb2
        mov.i   #0, @bomb3
        mov.i   #0, @bomb4
        mov.i   #0, cnt         ; reset counter
        jmp     s4

; initial bomb pointers (A-field = starting offset for each stream)
bomb    dat     #0, #0
bomb2   dat     #1, #0
bomb3   dat     #2, #0
bomb4   dat     #3, #0
freq    dat     #4, #0
cnt     dat     #0, #0

end start