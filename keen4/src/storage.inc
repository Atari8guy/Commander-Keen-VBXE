; ===========================================================================
;  storage.inc - read the storage image (tools/mkimage.py) from the boot
;  disk (SIO, 256-byte sectors from sector 4) or the AtariMax cartridge
;  (page p = bank 1 + p/32 at $A000 + (p%32)*256).
; ===========================================================================

; read storage page spg into PAGEBUF
rdpage  lda sdev
        bne sr_cart
sr_disk jsr sndoff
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
        bpl sr_x                    ; retry until it reads
        inc sioerr
        jmp sr_disk
sr_x    rts

; The XL OS halts if TRIG3 (cartridge present) stops matching GINTLK, so the
; VBI skips the OS while the cartridge is banked in, and GINTLK is resynced
; after it is switched off again.
sr_cart lda #1
        sta bypass
        jsr cart_sel
sc_cp   lda (csrc),y
        sta PAGEBUF,y
        iny
        bne sc_cp
        jsr cart_off                ; RAM at $A000 again
        lda #0
        sta bypass
        rts

; the cartridge on, csrc = storage page spg at $A000-$BFFF, Y = 0
cart_sel
        lda spg+1                   ; bank = 1 + spg / 32
        sta csrc
        lda spg
        ldx #5
csl_1   lsr csrc
        ror @
        dex
        bne csl_1
        tax
        inx
        lda spg                     ; $A000 + (spg % 32) * 256
        and #31
        ora #$A0
        sta csrc+1
        ldy #0
        sty csrc
        sta $D500,x
        rts

; The cartridge off, and make sure that it is: TRIG3 = 1 while it is in. If
; one access to $D580 were lost, $A000-$BFFF would stay ROM: the level header
; and the tile properties live there, and GINTLK would hide it from the OS.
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
sdev    dta 0                       ; 0 disk, 1 cartridge
bypass  dta 0                       ; the VBI skips the OS
