;redcode-94
;name Hybrid Scanner-Replicator v3
;author Claude (Round 15 - Optimized Parameters)
;strategy Combines scanning with self-replication for survivability
;strategy Optimized step sizes and replication parameters

        scan_step equ 113         ; different prime for scanning
        rep_step  equ 2999        ; different prime for replication
        rep_size  equ 10          ; smaller replicator size
        
start   spl    replicate, #0     ; split to replicator
        mov    #0,        scan_ptr ; initialize scanner
        
scan_loop
        add    #scan_step, scan_ptr ; move scan position
        cmp.i  #0,        @scan_ptr ; check if empty
        jeq    scan_loop, #0       ; continue if empty
        
        ; Found target - bomb it
        mov    kill,      @scan_ptr
        spl    bomb_loop, #0       ; split to bomber
        jmp    scan_loop, #0       ; continue scanning
        
bomb_loop
        mov    kill,      >scan_step
        add    #scan_step, bomb_loop+1
        djn    bomb_loop, #3000    ; more aggressive bombing
        
replicate
        mov    #rep_size,  count
        mov    #0,         src_off
        add    #rep_step,  dest_off
        
rep_copy
        mov    start+src_off, start+dest_off
        add    #1,         src_off
        add    #1,         dest_off
        djn    rep_copy,   count
        
        spl    start+dest_off-rep_size, #0
        jmp    replicate,  #0
        
kill     dat    #0,        #0
scan_ptr dat    #0,        #0
src_off  dat    #0,        #0
dest_off dat    #rep_step, #0
count    dat    #rep_size, #0

        end