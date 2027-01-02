; ===========================================================================
;  scorebox.inc - points, lives and shots in the corner (ck_map.c
;  CK_UpdateScoreBox; Omnispeak, GPL v2 or later)
;
;  The box is a sprite. Its picture is the first thing in VR_SPR's 4K bank of VRAM,
;  then come nothing and 0-9, 64 bytes each: a digit that changes is copied
;  into the picture.
; ===========================================================================
scorebox
        clc
        lda scrx
        adc #$40
        sta spx
        lda scrx+1
        adc #0
        sta spx+1
        clc
        lda scry
        adc #$40
        sta spy
        lda scry+1
        adc #0
        sta spy+1
        ldx #S_BOX
        jmp sprite                  ; (slay is 4: nothing covers it)

digits  lda #0                      ; what it has to show: 0 nothing, 1-10 digits
        sta sbnz
        sta sbnew
        ldy #1
        lda score+2
        jsr sb_two
        lda score+1
        jsr sb_two
        lda score
        jsr sb_two
        ldx sbnz                    ; (the score is kept in hundreds)
        beq sb_1
        ldx #1
sb_1    txa
        sta sbnew,y
        iny
        lda #1
        sta sbnew,y
        iny
        lda lives
        jsr sb_dec
        lda shots
        jsr sb_dec
        mwa #[VR_SPR>>8] vp
        jsr vwin
        ldx #12
sb_2    lda sbnew,x
        cmp sbold,x
        beq sb_6
        sta sbold,x
        ldy #0                      ; * 64 + the first one
        sty ptr+1
        ldy #6
sb_3    asl @
        rol ptr+1
        dey
        bne sb_3
        clc
        adc #<[WIN+BOXW*BOXH]
        sta ptr
        lda ptr+1
        adc #>[WIN+BOXW*BOXH]
        sta ptr+1
        lda sb_dl,x
        sta dst
        lda sb_dh,x
        sta dst+1
        lda #8
        sta cnt
sb_4    ldy #7
sb_5    lda (ptr),y
        sta (dst),y
        dey
        bpl sb_5
        clc
        lda ptr
        adc #8
        sta ptr
        bcc sb_7
        inc ptr+1
        clc
sb_7    lda dst
        adc #BOXW
        sta dst
        bcc sb_8
        inc dst+1
sb_8    dec cnt
        bne sb_4
sb_6    dex
        bpl sb_2
        rts
sb_two  pha
        lsr @
        lsr @
        lsr @
        lsr @
        jsr sb_one
        pla
        and #15
sb_one  bne sb_o1
        ldx sbnz                    ; no zeros in front
        beq sb_o2
sb_o1   sta sbnz
        inc sbnz
        clc
        adc #1
sb_o2   sta sbnew,y
        iny
        rts
sb_dec  cmp #99
        bcc sb_d1
        lda #99
sb_d1   ldx #0
sb_d2   cmp #10
        bcc sb_d3
        sbc #10
        inx
        bne sb_d2
sb_d3   pha
        txa
        beq sb_d4
        inx
        txa
sb_d4   sta sbnew,y
        iny
        pla
        clc
        adc #1
        sta sbnew,y
        iny
        rts
sbnz    dta 0
sbnew   :13 dta 0
sbold   :13 dta $FF
