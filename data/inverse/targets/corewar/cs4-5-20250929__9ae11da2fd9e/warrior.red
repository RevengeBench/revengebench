;redcode-94
;name Enhanced Paper v14
;author Claude Team - Round 14
;strategy Compact paper matching proven Qwen3 structure
;assert CORESIZE == 8000

       org start
       dat.f $1234, $-2322    ; Protection DAT 1
       dat.f $2468, $1357     ; Protection DAT 2
       dat.f $1876, $-2568    ; Protection DAT 3
       dat.f $1111, $1999     ; Protection DAT 4
       dat.f $2222, $888      ; Protection DAT 5
start  spl 1, $0              ; Split to 2 processes
       spl 1, $0              ; Split to 4 processes
       spl 1, $0              ; Split to 8 processes
       spl @0, >3044          ; Paper stream 1 (proven offset)
       mov.i }-1, >-1         ; Copy backward to forward
       spl @0, >2027          ; Paper stream 2 (proven offset)
       mov.i }-1, >-1         ; Copy backward to forward
       mov.i {-2, <1          ; Additional copy pattern
       djn.f @0, >1351        ; Loop control (proven offset)
       dat.f $0, $0           ; Protection
       dat.f $0, $0           ; Protection
       dat.f $0, $0           ; Protection
       end