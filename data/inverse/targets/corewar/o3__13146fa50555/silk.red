;redcode-94
;name Silk Paper
;author Claude (based on Juha Pohjalainen's silk)
;assert CORESIZE == 8000
        org start
start   spl 2, 0
        spl 1, 0
        spl 1, 0
        spl @0, > -3168
        mov }-1, > -1
        spl @0, > 3416
        mov }-1, > -1
        mov {-2, < 1
        djn @0, > 3600
        end