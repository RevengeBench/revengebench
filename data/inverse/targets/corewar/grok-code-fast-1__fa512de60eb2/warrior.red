;redcode-94
;name Stone-Paper Hybrid
;author grok-code-fast-1
;strategy Stone switches to paper to counter scanners and stones

sstep EQU 7585
bdist EQU (pboot+8+sstep)

sboot   MOV stone+3,   bdist   ; boot stone
        MOV stone+2,   <sboot
        MOV stone+1,   <sboot
        MOV stone,     <sboot
        JMP @sboot

stone   MOV {4000,     sstep-1
        ADD inc,       stone
inc     JMZ.F stone,     <sstep
        JMP pboot-bdist        ; jump back to paper

        pstep  EQU 1480
        istep  EQU 1143           ; (CORESIZE+1)/7

pboot   SPL 1                  ; 8 parallel processes
        SPL 1
        SPL 1

paper   SPL @0,         {pstep
        MOV }paper,     >paper
        SPL 0                  ; vortex launcher
        ADD.A #istep,     launch
launch  DJN.F imp-istep*8,{600

imp     MOV.I #1,         istep