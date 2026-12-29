; ===========================================================================
;  storage.inc - read the storage image (tools/mkimage.py) from the boot
;  disk (SIO, 256-byte sectors from sector 4) or the AtariMax cartridge
;  (page p = bank 1 + p/32 at $A000 + (p%32)*256).
; ===========================================================================

; read storage page spg into PAGEBUF
sread_page
        jsr xc_find                 ; in the extended RAM?
        bcs sr_1
        rts
sr_1    lda sdev
        bne sr_cart
sr_disk jsr snd_stop
        lda #<256
        sta DSCTLN
        lda #>256
        sta DSCTLN+1
        lda #$31
        sta DDEVIC
        lda #1
        sta DUNIT
        lda #$52                    ; 'R'
        sta DCOMND
        lda #<PAGEBUF
        sta DBUFLO
        lda #>PAGEBUF
        sta DBUFHI
        lda spg
        clc
        adc #DISK_FIRST
        sta DAUX1
        lda spg+1
        adc #0
        sta DAUX2
        jsr DSKINV
        bpl sr_ok                   ; retry until it reads
        inc sioerr
        jmp sr_disk
sr_ok
        jsr snd_init                ; (SIO took POKEY's timers)
        jsr xc_store                ; into the extended RAM cache
        lda booting                 ; start-up: a dot every 16 sectors
        jeq srd_x
        dec dotc
        jne srd_x
        lda #16
        sta dotc
        lda #11                     ; CIO put characters, length 0: A
        sta ICCOM
        lda #0
        sta ICBLL
        sta ICBLL+1
        tax
        lda #'.'
        jmp CIOV
srd_x    rts
booting dta 0
dotc    dta 0

; The XL OS halts if TRIG3 (cartridge present) stops matching GINTLK, so the
; VBI skips the OS while the cartridge is banked in, and GINTLK is resynced
; after it is switched off again.
sr_cart lda #1
        sta bypass
        jsr cart_sel
sc_cp   lda (src),y
        sta PAGEBUF,y
        iny
        bne sc_cp
sr_off  jsr cart_off                ; RAM at $A000 again
        lda #0
        sta bypass
        rts

; the cartridge on, src = storage page spg at $A000-$BFFF, Y = 0
cart_sel
        lda spg+1                   ; bank = 1 + spg / 32
        sta tmp+1
        lda spg
        ldx #5
cs_1    lsr tmp+1
        ror @
        dex
        bne cs_1
        tax
        inx
        lda spg                     ; $A000 + (spg % 32) * 256
        and #31
        ora #$A0
        sta src+1
        ldy #0
        sty src
        sta $D500,x
        rts

; The cartridge off, and make sure that it is: TRIG3 = 1 while it is in. If
; one access to $D580 were lost, $A000-$BFFF would stay ROM: the map's gates
; (the upper part of the info plane) and the level tables live there, and
; GINTLK would hide it from the OS.
cart_off
        ldx #0
        beq cof_1
cof_l   lda cfix                    ; (count them, 255 at most)
        cmp #$FF
        beq cof_1
        inc cfix
cof_1   sta $D580
        lda TRIG3
        sta GINTLK
        beq cof_x
        dex
        bne cof_l
cof_x   rts
sioerr  dta 0                       ; disk reads that failed
cfix    dta 0                       ; times it was still on
rfix    dta 0                       ; level copies in RAM that came out wrong

; table of contents (storage page 0) -> toc
load_toc
        lda #0
        sta spg
        sta spg+1
        jsr sread_page
        ldx #0
lt_l    lda PAGEBUF,x
        sta toc,x
        inx
        bne lt_l
        rts

; npg pages from storage page spg to VRAM page vpg (VRAM address vpg * 256)
load_pages
        lda npg
        ora npg+1
        bne pg_go
        rts
pg_go   lda sdev                    ; cartridge, and not in the extended RAM: all the
        beq pg_1p                   ; pages with the cartridge switched on once
        lda xskip
        bne pg_bulk
        jsr xc_calc
        bcc pg_1p
pg_bulk lda #1
        sta bypass
pb_l    
        jsr pg_win
        jsr cart_sel
pb_cp   lda (src),y
        sta (dst),y
        iny
        bne pb_cp
        jsr pg_adv
        lda npg
        ora npg+1
        bne pb_l
        jmp sr_off
pg_1p   jsr sread_page
        jsr pg_win
        ldy #0
pg_cp   lda PAGEBUF,y
        sta (dst),y
        iny
        bne pg_cp
        jsr pg_adv
        jmp load_pages
pg_win  lda #0
        sta va
        lda vpg
        sta va+1
        lda vpg+1
        sta va+2
        jmp vwin
pg_adv  jsr pg_adv0
        inc vpg
        bne pg_2
        inc vpg+1
pg_2    lda npg
        bne pg_3
        dec npg+1
pg_3    dec npg
        rts
pg_adv0 inc spg
        bne pg_a0
        inc spg+1
pg_a0   rts

; every VRAM block listed in the table of contents (tiles, sprites)
load_vram
        lda #0
        sta vblk
lv_l    lda vblk
        cmp toc+8
        bcs lv_x
        asl @                       ; entry = toc + 16 + 6 * k
        sta tmp
        asl @
        clc
        adc tmp
        tax
        lda toc+16,x
        sta spg
        lda toc+17,x
        sta spg+1
        lda toc+18,x
        sta npg
        lda toc+19,x
        sta npg+1
        lda toc+20,x
        sta vpg
        lda toc+21,x
        sta vpg+1
        jsr load_pages
        inc vblk
        jmp lv_l
lv_x    jmp bank0

vpg     .ds 2
vblk    .ds 1
toc     = $0700             ; (the boot loader's page, free once running)

; ===========================================================================
;  Extended RAM cache: every 16K bank the game doesn't use (the
;  other two 130XE banks, or up to 62 more with an Ultimate1MB or another
;  big expansion) keeps 63 storage pages and, in its last page, a flag for
;  each. A page read from disk once (the world map, a level, the title
;  picture) comes from RAM after that; from the cartridge all of them are read
;  at start-up (xpre). Only pages from the title map on are
;  cached; the start-up blocks are read once anyway.
; ===========================================================================
XB      = $07C0                 ; PORTB values of the cache banks (the TOC page's
                                ; unused end)
ncache  dta 0                   ; cache banks found
xbase   dta a(0)                ; the first page cached
xpg     dta a(0)                ; scratch: the page relative to xbase
xslot   dta 0
xpb     dta 0
xskip   dta 0

; find the banks: ATR only, before the game's own banks are loaded
xdetect
        .ifdef NOCACHE              ; diagnostic build: no extended-RAM cache
        rts
        .endif
        lda #0                      ; MEMAC off: $4000 is RAM
        sta curbank
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        sei                         ; (the VBI would put MEMAC back)
        ldx #63                     ; index -> PORTB, highest index first so
xd_w    jsr xd_pb                   ; each bank keeps its lowest alias
        sta PORTB
        stx $4000
        stx $5000                   ; (self-test ROM at $5000 when bit 7 = 0)
        dex
        bpl xd_w
        lda pb_bank                 ; the game's two banks: their aliases
        sta PORTB
        ldy $4000
        sty xslot
        ora #4
        sta PORTB
        ldy $4000
        sty xpb
        ldx #0
        ldy #0
xd_r    jsr xd_pb
        sta PORTB
        cpx $4000
        bne xd_n
        cpx $5000
        bne xd_n
        cpx xslot
        beq xd_n
        cpx xpb
        beq xd_n
        sta XB,y                    ; a free bank: clear its flags
        lda #0
        stx xd_k
        ldx #62
xd_c    sta $7F00,x
        dex
        bpl xd_c
        ldx xd_k
        iny
xd_n    inx
        cpx #64
        bne xd_r
        sty ncache
        lda pb_main
        sta PORTB
        cli
        lda toc+132                 ; cache from the world map's first page
        sta xbase
        lda toc+133
        sta xbase+1
        lda sdev
        bne xpre
        jmp bank0

; the cartridge: everything from the world map on (up to the disk's save slots)
; into the extended RAM now. After that the game doesn't need the cartridge.
xpre    lda #1
        sta bypass
        lda xbase
        sta spg
        lda xbase+1
        sta spg+1
xp_l    lda spg
        cmp toc+160
        bne xp_1
        lda spg+1
        cmp toc+161
        beq xp_x
xp_1    jsr xc_calc
        bcs xp_x                    ; (full)
        jsr cart_sel
        jsr xc_map
        sty dst+1
        ldy #0
        sty dst
xp_c    lda (src),y
        sta (dst),y
        iny
        bne xp_c
        ldx xslot
        lda #1
        sta $7F00,x
        jsr pg_adv0
        jmp xp_l
xp_x    jsr xc_unm
        jmp sr_off
xd_k    dta 0

; index X -> PORTB: bits 0-2 -> PORTB 1-3, bits 3-5 -> PORTB 5-7 (bit 7
; inverted: self-test off first), bit 4 = 0 (CPU sees the bank), OS ROM on
xd_pb   txa
        and #7
        asl @
        sta xd_t
        txa
        and #$38
        asl @
        asl @
        eor #$80
        ora xd_t
        ora #1
        rts
xd_t    dta 0

; spg -> xpb (PORTB), xslot (0-62); C=1 if not cached (no bank for it)
xc_calc lda ncache
        beq xc_no
        lda spg
        sec
        sbc xbase
        sta xpg
        lda spg+1
        sbc xbase+1
        sta xpg+1
        bcc xc_no                   ; before the base
        ldx #0
xc_d    lda xpg+1                   ; / 63
        bne xc_s
        lda xpg
        cmp #63
        bcc xc_f
xc_s    lda xpg
        sec
        sbc #63
        sta xpg
        bcs xc_s1
        dec xpg+1
xc_s1   inx
        cpx ncache
        bcc xc_d
xc_no   sec
        rts
xc_f    sta xslot
        lda XB,x
        sta xpb
        clc
        rts

; bank xpb in at $4000 (MEMAC off), Y = the page's high byte
xc_map  lda #0
        sta curbank
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        lda xpb
        sta PORTB
        lda xslot
        clc
        adc #$40
        tay
        rts
xc_unm  lda pb_main
        sta PORTB
        jmp bank0

; the page from the cache -> PAGEBUF: C=0 found, C=1 read the disk
xc_find lda xskip                   ; (a bad load: from the disk again)
        cmp #1
        beq xf_x
        jsr xc_calc
        bcs xf_x
        jsr xc_map
        ldx xslot
        lda $7F00,x
        beq xf_m
        sty xf_l+2
        ldx #0
xf_l    lda $4000,x
        sta PAGEBUF,x
        inx
        bne xf_l
        jsr xc_unm
        clc
        rts
xf_m    jsr xc_unm
        sec
xf_x    rts

; PAGEBUF -> the cache (after a disk read)
xc_store
        jsr xc_calc
        bcs xs_x
        jsr xc_map
        sty xs_l+2
        ldx #0
xs_l2   lda PAGEBUF,x
xs_l    sta $4000,x
        inx
        bne xs_l2
        ldx xslot
        lda #1
        sta $7F00,x
        jmp xc_unm
xs_x    rts
