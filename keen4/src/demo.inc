; ===========================================================================
;  demo.inc - the original's recordings, CK_PlayDemo (ck_inter.c; Omnispeak, GPL v2 or later)
;
;  What was pressed, and for how many updates of 3 tics each: everything else follows, as the
;  random numbers start from the same place, too.
;
;  demstub is in every level, behind the places of the map (INF); loader.inc has put the rest into
;  the fourth 130XE bank. That goes where the places were as the level was loaded: they are only
;  for a second life, and there is none in a demo.
; ===========================================================================
        org INF+896
demstub lda pbbank
        sta PORTB
        ldx #0
dst_1    .rept 4,#
        lda $4000+:1*256,x
        sta INFSAVE+:1*256,x
        .endr
        inx
        bne dst_1
        lda pbmain
        sta PORTB
        jmp dem
; picture A of the high scores' letters (scores.inc) to PAGEBUF; A = how wide
hsglyph tax
        lda pbbank
        sta PORTB
        lda HFONT+HGLYPHS,x
        sta gl_1+1
        lda HFONT+2*HGLYPHS,x
        sta gl_1+2
        ldy #63
gl_1    lda $FFFF,y
        sta PAGEBUF,y
        dey
        bpl gl_1
        ldy HFONT,x
        lda pbmain
        sta PORTB
        tya
        rts
        .if * > INF+1024
        .error 'demo.inc: too long for behind the places'
        .endif

        org INFSAVE
        .local dem
        mwa #controls step+1
        lda #$20
        sta sbx
        mwa #sign sbx+1             ; "DEMO" instead of the score box
        lda #$60
        sta digits
        ldx #3
        stx fixt
        lda #0
        sta rndix
        sta tlast
        sta dcnt
        sta dpos
        ldx demo
        lda d_lo-1,x
        sta dget+1
        lda d_hi-1,x
        sta dget+2
        lda d_len-1,x
        sta dend+1
        cpx #5
        bne *+5
        jmp LV19.hsc_go
        lda tcnt
        sta dclk
de_1    lda pend
        bne de_1
        lda #$44                    ; its picture, behind this in the bank
        ldx #>[VR_SPR>>8]
        sta bk_2+2
        lda #<[VR_SPR>>8]
        sta vp
        stx vp+1
        lda #BOXPG
        sta cnt
        jmp bk_1

sign    clc
        lda scrx
        adc #$80
        sta spx
        lda scrx+1
        adc #7
        sta spx+1
        clc
        lda scry
        adc #$80
        sta spy
        lda scry+1
        adc #0
        sta spy+1
        ldx #S_BOX
        jmp sprite

; instead of input
controls
dc_1    ldx CH                      ; any key
        inx
        bne dc_q
        lda HELPFG
        bne dc_q
        lda STRIG0
        beq dc_q
        lda tcnt                    ; 3 tics, as far as it can
        sec
        sbc dclk
        cmp #3
        bcc dc_1
        cmp #9
        bcc dc_2
        lda tcnt
        sbc #3
        sta dclk
dc_2    lda dclk
        clc
        adc #3
        sta dclk
        lda dcnt
        bne dc_3
        ldy dpos
dend    cpy #0
        beq dc_e
        jsr dget
        sta dcnt
        jsr dget
        sta dctl
        sty dpos
dc_3    dec dcnt
        lda dctl                    ; %00PJXXYY, 0-2 for each direction
        and #3
        tay
        dey
        sty ydir
        bmi *+7
        lda #0
        sta slid
        lda dctl
        lsr @
        lsr @
        pha
        and #3
        tay
        dey
        sty xdir
        pla
        lsr @
        lsr @
        tax
        and #1
        sta jmpp
        txa
        lsr @
        tax
        jmp in_6
dget    lda $FFFF,y
        iny
        rts

dc_q    ldx #1                      ; to the menu
        bne dc_x
dc_e    ldx #0                      ; the next one
dc_x    stx msgr
        pla
        pla
dc_4    lda pend                    ; all as it was
        bne dc_4
        ldy #0
        sta (vbx),y
        sta demo
        sta fixt
        mwa #input step+1
        mwa #scorebox sbx+1
        lda #$A9
        sta digits
        ldx #12
        lda #$FF
dc_5    sta sbold,x
        dex
        bpl dc_5
        mwa TOC+8 spg
        mwa #BOXPG cnt
        mwa #[VR_SPR>>8] vp
        jsr tovram
        jmp mn_t
dclk    dta 0
dcnt    dta 0
dctl    dta 0
dpos    dta 0
        icl '../build/demos.inc'
        .endl
        .if * > INFSAVE+1024
        .error 'demo.inc is too long'
        .endif
