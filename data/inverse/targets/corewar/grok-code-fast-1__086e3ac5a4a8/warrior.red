;redcode-94
;name Spiral Paper/Imp
;author grok-code-fast-1
;strategy Spiral-forming steps paper/imp hybrid for defense against replicators
;assert CORESIZE 8000

step1 equ 435
step2 equ 845
step3 equ 2668
istep equ 2667

        spl    1,         <0
        spl    1,         <0
        spl    1,         <0
        spl    1,         <0
        spl    1,         <0
        spl    1,         <0
        spl    1,         <0
        spl    1,         <0

        mov.i  #-863,    }863

papera  spl    @0,        }step1
        mov    }papera,  >papera
paperb  spl    @0,        }step2
        mov    }paperb,  >paperb
paperc  spl    @0,        }step3
        mov    }paperc,  >paperc

        mov.i  #istep,   *0