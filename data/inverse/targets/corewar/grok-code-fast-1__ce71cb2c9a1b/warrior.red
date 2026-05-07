;redcode-94
;name VampireImp
;author grok-code-fast-1
;strategy Vampire scanner with imp ring to detect and overwrite enemy code, countering replicators like SilkStone

step equ 2364
istep equ 1143

spl 1
spl 1
spl 1
spl 1
spl 1
spl 1
spl 1
spl 1
mov.i #0, istep
imp mov.i #0, istep
spl @-1
spl @-1
spl @-1
spl @-1
spl @-1
spl @-1
spl @-1
spl @-1
vamp add.ab #step, scan
scan jmz.f vamp, @scan
mov.i >vamp, >scan
jmp vamp