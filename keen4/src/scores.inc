; ===========================================================================
;  scores.inc - the high scores, a part of level 19: CK_SubmitHighScore, CK_OverlayHighScores
;  (ck_inter.c), US_LineInput (id_us_1.c; Omnispeak, GPL v2 or later)
;
;  The level is the room with the empty table, its recording number 5 in demo.inc, which calls
;  hsc_go before it starts. Names and points are written into the tile ring, like the original
;  writes them into its tile buffer: everything that is drawn later takes them along.
;
;  The table has a page of VRAM of its own, behind the sprites (mkimage.py puts the original's names
;  there), and, with saved games, the last page of their area on the disk in drive 1.
;  +0 'K4HS', then eight of 24 bytes: +0 name, 0; +20 points, 3 bytes BCD in hundreds, lowest first;
;  +23 council members. +199 (only here): 1 if the disk has been asked.
; ===========================================================================
HSVP=$7FE
HSLEN=4+8*24
HSALL=200
hsc_go  ldy #0                      ; no picture until all is written
        tya
        sta (vbx),y
hg_1    lda pend
        bne hg_1
        mwa #dem.dget+4 sbx+1       ; (an rts: no score box)
        mwa #HSVP vp
        jsr vwin
        ldy #0
hg_2    lda (dst),y
        sta HT,y
        iny
        cpy #HSALL
        bne hg_2
        lda HT+HSALL-1                  ; what is on the disk? once
        bne hg_4
        inc HT+HSALL-1
        jsr hdisk
        bne hg_4
        ldx #3
hg_3    lda PAGEBUF,x
        cmp HT,x
        bne hg_4
        dex
        bpl hg_3
        ldx #0
hg_5    lda PAGEBUF,x
        sta HT,x
        inx
        cpx #HSLEN
        bne hg_5
hg_4    lda lives                   ; a game is over? (menu.inc)
        bpl hg_8
        ldx #0                      ; before the first one with less points
hg_6    stx hrank
        jsr hent
        lda HT+20,y                 ; (from the lowest byte on: C=0 if it has less)
        cmp score
        .rept 2,#+1
        lda HT+20+:1,y
        sbc score+:1
        .endr
        bcc hg_9
        ldx hrank
        inx
        cpx #8
        bne hg_6
        beq hg_8
hg_9    sty hins                    ; the others one down
        ldx #HSLEN-24
ha_1    cpx hins
        beq ha_2
        dex
        lda HT,x
        sta HT+24,x
        jmp ha_1
ha_2    lda #0
        sta HT,x
        lda score
        sta HT+20,x
        lda score+1
        sta HT+21,x
        lda score+2
        sta HT+22,x
        lda council
        sta HT+23,x
        inc hnew
hg_8    jsr newgame
        ldx #0
ha_3    stx hrow
        jsr hline
        ldx hrow
        inx
        cpx #8
        bne ha_3
        lda hnew
        beq hg_x
        lda hrank
        sta hrow
        jsr hname
hg_x    mwa #HSVP vp
        jsr vwin
        ldy #0
ha_4    lda HT,y
        sta (dst),y
        iny
        cpy #HSALL
        bne ha_4
        jsr bank0
        lda tcnt
        sta dem.dclk
        rts
hent    lda #4                      ; Y = entry X
        cpx #0
        beq he_2
        clc
he_1    adc #24
        dex
        bne he_1
he_2    tay
        rts

; ---- what he is called -------------------------------------------------------------------------
hname
hn_0    lda STRIG0                  ; (fire may still be held)
        beq hn_0
        lda #$FF
        sta CH
hn_1    jsr hcurs                   ; the cursor: 35 tics on, 35 off
        jsr render
        lda tcnt
        sta hblnk
hn_2    lda STRIG0
        jeq hn_ok
        ldx CH
        inx
        bne hn_3
        lda tcnt
        sec
        sbc hblnk
        cmp #35
        bcc hn_2
        bcs hn_1
hn_3    lda CH
        ldx #$FF
        stx CH
        tax
        bmi hn_2                    ; (with CONTROL)
        and #$3F
        cmp #$0C
        beq hn_ok
        ldy hins                    ; its end
hn_4    lda HT,y
        beq hn_5
        iny
        bne hn_4
hn_5    txa
        and #$3F
        cmp #$1C                    ; Esc: no name
        beq hn_esc
        cmp #$34
        beq hn_del
        tya
        sec
        sbc hins
        cmp #19
        bcs hn_2
        lda hwide                   ; (as the original: until it is 112 wide)
        cmp #112
        bcs hn_2
        sty hend
        txa                         ; the OS knows the letter
        tay
        lda (KEYDEF),y
        cmp #32
        bcc hn_2
        cmp #$7B
        bcs hn_2
        pha
        jsr hclear
        ldy hend
        pla
        sta HT,y
        iny
hn_6    lda #0
        sta HT,y
        jsr htext
        jmp hn_1
hn_del  cpy hins
        beq hn_2
        sty hend
        jsr hclear
        ldy hend
        dey
        jmp hn_6
hn_esc  jsr hclear
        ldy hins
        lda #0
        sta HT,y
        beq hn_7
hn_ok   lda hcon
        beq hn_7
        jsr hcurs
hn_7    jsr hdisk                   ; and to the disk, if there is one for saved games
        bne hn_9
        ldx #0
hn_8    lda HT,x
        sta PAGEBUF,x
        inx
        cpx #HSLEN
        bne hn_8
        lda #$57
        jsr hsio
hn_9    lda STRIG0                  ; (it would end what follows)
        beq hn_9
        lda #$FF
        sta CH
        rts
; the name away, and the cursor: written once more they are gone
hclear  lda hcon
        beq htext
        jsr hcurs
; the name of row hrow (again)
htext   lda #24
        sta hpen
        ldx hrow
        jsr hent
ht_1    lda HT,y
        beq ht_2
        sty hy
        sec
        sbc #32
        jsr hglyph
        ldy hy
        iny
        bne ht_1
ht_2    lda hpen
        sec
        sbc #24
        sta hwide
        rts
hcurs   lda hcon
        eor #1
        sta hcon
        lda hwide
        clc
        adc #24-1
        sta hpen
        lda #HSCUR
        jmp hglyph

; ---- row hrow ------------------------------------------------------------------------------------
hline   lda #0
        sta hpenh
        jsr htext
        lda #$98                    ; the council members
        sta hpen
        ldx hrow
        jsr hent
        lda HT+23,y
        sta hn
hl_1    dec hn
        bmi hl_2
        lda #HTILE
        jsr hsglyph
        lda #1
        jsr haddr
        ldx #0
hl_3    jsr hwin
        ldy #0
hl_4    lda PAGEBUF,x
        sta (dst),y
        inc dst
        bne *+5
        jsr hnext
        inx
        txa
        and #7
        bne hl_4
        jsr hdown
        cpx #64
        bne hl_3
        lda hpen
        clc
        adc #8
        sta hpen
        bne hl_1
hl_2    ldx hrow                    ; the points from the right: 00, then what there is
        jsr hent
        ldx #0
hl_5    lda HT+20,y
        sta hpts,x
        iny
        inx
        cpx #3
        bne hl_5
        lda #1
        sta hpenh
        lda #$128-$100-8
        sta hpen
        lda #0
        jsr hdigit
        lda #0
hl_6    jsr hdigit
        lda hpts
        ora hpts+1
        ora hpts+2
        beq hl_x
        lda hpts
        and #15
        pha
        ldy #4
hl_7    lsr hpts+2
        ror hpts+1
        ror hpts
        dey
        bne hl_7
        pla
        jmp hl_6
hl_x    lda #0
        sta hpenh
        rts
; digit A, and back to the place before it
hdigit  clc
        adc #HDIG
        jsr hglyph
        lda hpen
        sec
        sbc #16
        sta hpen
        bcs *+5
        dec hpenh
        rts

; ---- letter A at hpen: its dots change light grey to dark grey -------------------------------
hglyph  jsr hsglyph
        sta hw
        cmp #0
        beq hg_0
        lda #0
        jsr haddr
        ldx #0
        lda #10
        sta hl
hy_1    jsr hwin
        lda hw
        sta hn2
hy_2    lda PAGEBUF,x
        inx
        sta hbits
        lda #8
        sta hb8
hy_3    asl hbits
        bcc hy_4
        ldy #0
        lda (dst),y
        eor #15
        sta (dst),y
hy_4    inc dst
        bne *+5
        jsr hnext
        dec hn2
        beq hy_5
        dec hb8
        bne hy_3
        beq hy_2
hy_5    jsr hdown
        dec hl
        bne hy_1
hg_0    clc
        lda hpen
        adc hw
        sta hpen
        bcc *+5
        inc hpenh
        rts
; hadr: where hpen is in the ring, A lines further down
haddr   sta t0
        lda hrow
        asl @
        asl @
        asl @
        asl @
        adc t0
        adc #51+32
        tay
        clc
        lda #<[RING+32]
        adc hpen
        sta hadr
        lda #>[RING+32]
        adc hpenh
        sta hadr+1
        lda #0
        sta hadr+2
hd_1    jsr hdown
        dey
        bne hd_1
        rts
hdown   clc
        lda hadr
        adc #<336
        sta hadr
        lda hadr+1
        adc #>336
        sta hadr+1
        bcc *+5
        inc hadr+2
        rts
; the window there: dst
hwin    lda hadr
        sta dst
        lda hadr+1
        and #15
        ora #>WIN
        sta dst+1
        lda hadr+2
        asl @
        asl @
        asl @
        asl @
        sta t0
        lda hadr+1
        lsr @
        lsr @
        lsr @
        lsr @
        ora t0
hw_1    ora #$80
        sta curbank
        ldy #$1F
        sta (vbx),y
        rts
hnext   inc dst+1                   ; (Y = 0 and X stay)
        lda dst+1
        cmp #>[WIN+$1000]
        bne hx_1
        lda #>WIN
        sta dst+1
        lda curbank
        clc
        adc #1
        jsr hw_1
        ldy #0
hx_1    rts

; ---- the page with the scores on the disk in drive 1 to PAGEBUF. Z=1: there is one ------------
hdisk   lda #0
        sta hpg
        sta hpg+1
        jsr hread
        bne hk_x
        jsr hsig
        beq hk_2
        ldx #3                      ; or the game's own disk?
hk_1    lda PAGEBUF,x
        cmp TOC,x
        bne hk_x
        dex
        bpl hk_1
        lda PAGEBUF+TOCSAVE+2
        sta hpg
        lda PAGEBUF+TOCSAVE+3
        sta hpg+1
        jsr hread
        bne hk_x
        jsr hsig
        bne hk_x
hk_2    clc
        lda hpg
        adc #<[1+SLOTS*SLOTPG]
        sta hpg
        lda hpg+1
        adc #>[1+SLOTS*SLOTPG]
        sta hpg+1
hread   lda #$52
; page hpg and PAGEBUF: A = $52 read, $57 write
hsio    sta DCOMND
        ldx #$FF                    ; (PAGEBUF: not from the storage image)
        stx spg
        stx spg+1
        jsr sndoff
        mwa #256 DSCTLN
        lda #$31
        sta DDEVIC
        lda #1
        sta DUNIT
        mwa #PAGEBUF DBUFLO
        clc
        lda hpg
        adc #DISK_FIRST
        sta DAUX1
        lda hpg+1
        adc #0
        sta DAUX2
        jsr DSKINV
        bmi hk_x
        lda #0
        rts
hk_x    lda #1
        rts
hsig    ldx #3
hk_3    lda PAGEBUF,x
        cmp hk_s,x
        bne hk_4
        dex
        bpl hk_3
        lda #0
hk_4    rts
hk_s    dta c'K4SV'

hnew    dta 0
hcon    dta 0
hrank   dta 0
hins    dta 0
hrow    dta 0
hwide   dta 0
hend    dta 0
hblnk   dta 0
hpg     dta a(0)
hpen    dta 0
hpenh   dta 0
hy      dta 0
hn      dta 0
hn2     dta 0
hw      dta 0
hl      dta 0
hbits   dta 0
hb8     dta 0
hadr    dta 0,0,0
hpts    dta 0,0,0
        icl '../build/demo5.inc'    ; hsc_rec
HT      .ds HSALL
