; ===========================================================================
;  flash.inc - the cartridge saves into its own flash (map bank)
;
;  The AtariMax 1 MB cartridge is two Am29F040 flash chips (banks 0-63 and
;  64-127), erased 64K (8 banks) at a time. Banks 104-111 and 112-119 are two
;  such sectors, left erased ($FF) by mkimage.py. Each is a log of 256-byte
;  pages:
;    page 0     header: 'K','F',generation,'!' ('!' written last)
;    page 1-255 records: the slot's 128 bytes, byte 255 = slot 1-10 (written
;               last). Byte 255 = $FF and the page all $FF: free; anything
;               else is a page a power cut spoiled, and is skipped.
;  The newest record of a slot wins. When the active sector is full, the
;  other one is erased, the newest record of every other slot is copied
;  over, the new record is added and only then the header is written, so a
;  power cut leaves the old sector in charge. A cartridge that can't be
;  written (EPROM, or a loader that keeps the image in RAM) is found out the
;  first time: the header doesn't read back, and every save then fails
;  with a "Cartridge error" window (there is no disk fallback).
;
;  fl_io: slot_io for the cartridge. DCOMND 'R' or 'W', wslot 1-10, PAGEBUF.
;  flres = 0 done, 1 failed.
; ===========================================================================
FL_BANK = 104                   ; sector 0: banks 104-111, sector 1: 112-119
NMIEN   = $D40E

flok    dta 0                   ; 0 not tried yet, 1 writable, 2 not writable
fact    dta 0                   ; the active sector (0/1)
fgen    dta 0                   ; its generation
fsec    dta 0                   ; page address: sector,
fpg     dta 0                   ; page
ffree   dta 0                   ; the first free page of the active sector (0: full)
fslot   dta 0
fdst    dta 0                   ; the next page when copying to the other sector
fbest   dta 0                   ; fl_find: the newest page of fslot (0: none)
fval    dta 0
fbuf    .ds 128                 ; the record being saved
fhdr    dta c'KF',0,'!'

fl_io   lda #1
        sta bypass
        sei
        lda #0
        sta NMIEN
        jsr fl_main
        sta $D580                   ; cartridge off: RAM at $A000 again
        lda TRIG3
        sta GINTLK
        lda #$40
        sta NMIEN
        cli
        lda #0
        sta bypass
        rts

fl_main lda flok                    ; first time: find the log, or start one
        bne yfm_1
        jsr fl_hdrs
        lda fact
        bpl yfm_ok
        lda #0                      ; none yet: sector 0, generation 1
        sta fact
        sta fgen
        jsr fl_new
        bcs yfm_no
yfm_ok   lda #1
        sta flok
        bne yfm_go
yfm_no   lda #2
        sta flok
yfm_1    cmp #2
        bne yfm_go
        lda #1                      ; not writable: failed
        sta flres
        rts
yfm_go   lda wslot
        sta fslot
        jsr fl_find
        lda DCOMND
        cmp #$57
        beq fl_save
        lda fbest                   ; read: the newest record, else all zero
        beq yfr_z
        sta fpg
        lda fact
        sta fsec
        jsr fl_sel
        ldy #0
yfr_c    lda (gp),y
        sta PAGEBUF,y
        iny
        bne yfr_c
        beq yfr_ok
yfr_z    ldy #0
        tya
yfr_zl   sta PAGEBUF,y
        iny
        bne yfr_zl
yfr_ok   lda #0
        sta flres
        rts

fl_save ldx #127                    ; keep the new record
yfs_k    lda PAGEBUF,x
        sta fbuf,x
        dex
        bpl yfs_k
        lda ffree
        beq yfs_full
        sta fpg                     ; room: append it
        lda fact
        sta fsec
        jsr fl_rec
        jcs yfs_bad
        lda #0
        sta flres
        rts
yfs_full lda fact                    ; full: start the other sector
        eor #1
        sta fsec
        jsr fl_erase
        jcs yfs_bad
        lda #1
        sta fdst
        sta wn                      ; copy the newest of every other slot
yfs_cp   lda wn
        cmp wslot
        beq yfs_cn
        sta fslot
        jsr fl_find                 ; (in the old sector)
        lda fbest
        beq yfs_cn
        sta fpg
        lda fact
        sta fsec
        jsr fl_sel
        ldy #0
yfs_r    lda (gp),y
        sta PAGEBUF,y
        iny
        bne yfs_r
        lda fact
        eor #1
        sta fsec
        lda fdst
        sta fpg
        jsr fl_page
        jcs yfs_bad
        inc fdst
yfs_cn   inc wn
        lda wn
        cmp #11
        bne yfs_cp
        lda wslot                   ; then the new record
        sta fslot
        lda fact
        eor #1
        sta fsec
        lda fdst
        sta fpg
        jsr fl_rec
        jcs yfs_bad
        lda fsec                    ; and the header: this sector is in charge
        sta fact
        inc fgen
        jsr fl_head
        jcs yfs_bad
        lda #0
        sta flres
        rts
yfs_bad  lda #1
        sta flres
        rts

; fbuf (128 bytes) + slot fslot -> page fpg of sector fsec
fl_rec  ldy #0
yfr_b    lda fbuf,y
        sta PAGEBUF,y
        iny
        cpy #128
        bne yfr_b
        lda #$FF
yfr_f    sta PAGEBUF,y
        iny
        bne yfr_f
        dey
        lda fslot
        sta PAGEBUF,y
        ; (falls through)

; PAGEBUF -> page fpg of sector fsec (byte 255 last), then read it back. C=1 bad
fl_page ldy #0
yfp_l    lda PAGEBUF,y
        cmp #$FF
        beq yfp_n
        jsr fl_prog
        bcs yfp_x
yfp_n    iny
        cpy #255
        bne yfp_l
        lda PAGEBUF+255
        jsr fl_prog
        bcs yfp_x
        jsr fl_sel                  ; verify
        ldy #0
yfp_v    lda (gp),y
        cmp PAGEBUF,y
        bne yfp_e
        iny
        bne yfp_v
        clc
yfp_x    rts
yfp_e    sec
        rts

; erase sector fsec and write its header (generation fgen); C=1 bad
fl_new  lda fact
        sta fsec
        jsr fl_erase
        bcs ynw_x
        ; (falls through)
fl_head ldy #3
yfh_h    lda fhdr,y
        sta PAGEBUF,y
        dey
        bpl yfh_h
        lda fgen
        sta PAGEBUF+2
        lda #0
        sta fpg
        jsr fl_sel
        ldy #0
yfh_p    lda PAGEBUF,y
        jsr fl_prog
        bcs ynw_x
        iny
        cpy #4
        bne yfh_p
        jsr fl_sel
        ldy #3
yfh_v    lda (gp),y
        cmp PAGEBUF,y
        bne yfh_e
        dey
        bpl yfh_v
        clc
ynw_x    rts
yfh_e    sec
        rts

; the headers -> fact (the newer valid one, $FF none) and fgen
fl_hdrs lda #$FF
        sta fact
        lda #1
        sta fsec
yhs_l    lda #0
        sta fpg
        jsr fl_sel
        ldy #3
yhs_c    lda (gp),y
        cpy #2
        beq yhs_n
        cmp fhdr,y
        bne yhs_nx
yhs_n    dey
        bpl yhs_c
        ldy #2                      ; valid: newer than the one found so far?
        lda (gp),y
        ldx fact
        bmi yhs_t
        sec
        sbc fgen
        cmp #$80
        bcs yhs_nx
        lda (gp),y
yhs_t    sta fgen
        lda fsec
        sta fact
yhs_nx   dec fsec
        bpl yhs_l
        rts

; scan the active sector: fbest = the newest page of fslot, ffree = the first free
fl_find lda #0
        sta fbest
        sta ffree
        lda fact
        sta fsec
        lda #1
        sta fpg
yff_l    jsr fl_sel
        ldy #255
        lda (gp),y
        cmp fslot
        bne yff_f
        lda fpg
        sta fbest
        jmp yff_n
yff_f    cmp #$FF
        bne yff_n
        ldy #0                      ; all $FF?
yff_e    lda (gp),y
        cmp #$FF
        bne yff_n
        iny
        bne yff_e
        lda fpg                     ; free: everything after it is too
        sta ffree
        rts
yff_n    inc fpg
        bne yff_l
        rts

; page fpg of sector fsec: bank in, gp -> it
fl_sel  lda fpg
        lsr @
        lsr @
        lsr @
        lsr @
        lsr @
        sta wq
        lda fsec
        asl @
        asl @
        asl @
        adc #FL_BANK
        adc wq
        tax
        sta $D500,x
        lda fpg
        and #31
        ora #$A0
        sta gp+1
        lda #0
        sta gp
        rts

; program A at (gp),y of page fpg/sector fsec; C=1 if it didn't take
fl_prog sta fval
        sty wq2
        jsr fl_unl
        lda #$A0
        sta $D500+66
        sta $B555
        jsr fl_sel
        ldy wq2
        lda fval
        sta (gp),y
        ldx #0                      ; DQ7 polling, about 2 ms at most
yfg_w    lda (gp),y
        cmp fval
        beq yfg_ok
        dex
        bne yfg_w
        sec
        rts
yfg_ok   clc
        rts

; erase sector fsec: C=1 if it isn't all $FF after about 5 seconds
fl_erase
        jsr fl_unl
        lda #$80
        sta $D500+66
        sta $B555
        jsr fl_unl
        lda #0
        sta fpg
        jsr fl_sel
        lda #$30
        ldy #0
        sta (gp),y
        lda #12                     ; about 9 seconds (typically 1)
        sta wq2
        lda #0
        sta wq
        tax
yfe_w    lda (gp),y
        cmp #$FF
        beq yfe_ok
        nop
        nop
        nop
        dex
        bne yfe_w
        dec wq
        bne yfe_w
        dec wq2
        bne yfe_w
        sec
        rts
yfe_ok   lda (gp),y                  ; (once more: done for certain)
        cmp #$FF
        bne yfe_w
        clc
        rts

; the unlock cycles of the second chip: $5555 <- $AA, $2AAA <- $55
fl_unl  lda #$AA
        sta $D500+66                ; chip address $5555 = bank 66, $B555
        sta $B555
        lda #$55
        sta $D500+65                ; chip address $2AAA = bank 65, $AAAA
        sta $AAAA
        rts
