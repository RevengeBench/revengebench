;redcode-94
;name Silk Paper v10
;author grok
;strategy Silk paper replicator with vortex imp launcher (istep=1143) and anti-imp bomb
org start
istep equ 1143
dec equ 2700
gate equ cclear-4

start   spl.b 2, 0
        spl.b 1, 0
        spl.b 1, 0
        spl.b @0, >3740
        mov.i } -1, > -1
        spl.b @0, >2132
        mov.i } -1, > -1
        mov.i { -2, <1
        djn.b @0, >1963
        spl 0
        spl imp+istep
        spl imp+istep*2
imp     mov.i #1, istep
        mov.i #1, {1

bptr    dat    bomb,       9
bomb    spl    #dec,       11
cclear   mov    *bptr,      >gate
        mov    *bptr,      >gate
        djn.f  cclear,      }bomb