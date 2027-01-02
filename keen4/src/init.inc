; ===========================================================================
;  init.inc - the start: VBXE, its palette and display list, tables, the sprites
;  that stay in VRAM. A = 0: from disk, 1: from the cartridge
; ===========================================================================
init
        sta sdev                    ; storage: 0 disk, 1 cartridge
        lda PORTB
        ora #2
        sta PORTB
        sta pbmain
        and #$E3
        sta pbbank
        mwa #$D640 vbx
        jsr detect
        beq vb_ok
        inc vbx+1
        jsr detect
        beq vb_ok
stop    mva #$34 COLOR4             ; no VBXE: a red screen
        sta COLOR2
        jmp *
detect  ldy #0
        lda (vbx),y
        and #$F0
        cmp #$10
        rts
vb_ok   lda #0
        sta SDMCTL
        sta COLOR4
        tax
zc      sta vbx+2,x
        inx
        cpx #ny+2-vbx-2
        bne zc
        jsr newgame
        ldy #0                      ; VBXE: no display yet, window at $9000, 4K
        sta (vbx),y
        ldy #$1E
        lda #$98
        sta (vbx),y
        jsr bank0
        ldx #xdl_len-1
ix      lda xdl,x
        sta WIN,x
        dex
        bpl ix
        ldy #1                      ; XDL at VRAM 0
        lda #0
        sta (vbx),y
        iny
        sta (vbx),y
        iny
        sta (vbx),y
        ldy #5                      ; EGA colours: overlay palette 1
        lda #1
        sta (vbx),y
        dey
        lda #0
        sta (vbx),y
        tax
ip      ldy #6
ip1     lda ega_pal,x
        sta (vbx),y
        iny
        inx
        cpy #9
        bne ip1
        cpx #51
        bne ip
        ldx #0                      ; x mod 21, y mod 14
        ldy #0
        lda #0
im      sta MOD21,x
        clc
        adc #1
        cmp #21
        bne im1
        lda #0
im1     pha
        tya
        sta MOD14,x
        iny
        cpy #14
        bne im2
        ldy #0
im2     pla
        inx
        bne im
        lda #<299                   ; 70.09 Hz tics a frame * 256: NTSC, PAL
        ldx #>299
        ldy PAL
        cpy #1
        bne ic
        lda #<360
        ldx #>360
ic      sta ticadd
        stx ticadd+1
        mwa #0 spg                  ; table of contents, sprites
        jsr rdpage
        ldx #0
it      lda PAGEBUF,x
        sta TOC,x
        inx
        bne it
        mwa TOC+8 spg
        mwa TOC+10 cnt
        mwa #[VR_SPR>>8] vp
        jsr tovram
        lda #$FF                    ; the messages' code: kept in VRAM
        sta spg
        sta spg+1
        lda TOC+TOCMSG
        ldx TOC+TOCMSG+1
        jsr seek
        lda pbmain
        sta rdbank
        lda #MSGPG
        ldx #>LVT
        jsr unlz
        jsr swap
        ldx #SNDVARS-1
        lda #0
is      sta SNDVAR,x
        dex
        bpl is
        mwa TOC+TOCMSG+2 spg        ; sounds, and the music of the messages
        mwa #SNDPG cnt
        mwa #SNDVP vp
        jsr tovram
        sei
        mwa #sndirq VTIMR4
        jsr sndini
        cli
        lda #6
        ldx #>vbi
        ldy #<vbi
        jsr SETVBV
        lda #0
        sta level
        jmp start

; VBXE's display list, the 16 colours
xdl     dta a($0024),23             ; 24 blank lines
        dta a($0862),199            ; 200 lines: address, step 320, palette 1
xdl_ov=*-xdl
        dta <SCR_A,>SCR_A,^SCR_A,a(320),$11,$FF
        dta a($8024),7
xdl_len=*-xdl
        icl '../build/palette.inc'
