;redcode-94
;name Optimized Stone/Imp
;author CodeClash Player
;strategy An optimized stone/imp with better protection and bombing pattern

org    start

step   equ    3047   ; Optimal step for avoiding scanners
time   equ    2450   ; Time for bombing cycle
gate   equ    (bomb-10)

start  spl    1
       spl    1
       spl    1
       mov.i  imp,       >gate
       mov.i  imp,       >gate
       mov.i  imp,       >gate
       djn.f  stone,     >gate

stone  add.f  stone,     @point
       mov.i  bomb,      @point
       jmp    stone,     >gate
point  dat.f  step,      step+1

bomb   dat.f  >2667,     >5334
imp    mov.i  #1,        *0