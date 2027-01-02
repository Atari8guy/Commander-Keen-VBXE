; ===========================================================================
;  story.inc - "Episode Four": the story scrolls by, CK_DrawStarWars (ck_inter.c; Omnispeak, GPL v2 or later)
;
;  Only in memory meanwhile: nextd in menu.inc loads it from the storage image, and what it needs
;  follows there. tools/story.py makes that and tells how it works. In VRAM it is where a
;  level would be: the picture at $34000, the blitter's list, the text, the song.
;  Returns A = 1: he wants the menu.
; ===========================================================================
SWTAB=$4000                         ; (in the bank) for each line of the text: where, which bits; for each line
SWFIRST=SWTAB+$600                  ; of the screen: line of the text without scrolling, entries in the list
SWNUM=SWTAB+$800
SWCODE=SWTAB+$900                   ; what writes into the list
        org STORYAT
        .local story
        jmp sw_go
; line Y * 256 + X of the text, before the scrolling: A its place, X the same + 1, Y its bits
row     stx ro_1+1
        sty ro_2+1
        sec
        lda swpos
ro_1    sbc #0
        tax
        lda swpos+1
ro_2    sbc #0
        bcc ro_5
        cmp #3
        bcs ro_5
        adc #>SWTAB
        sta ro_4+2
        adc #3
        sta ro_3+2
ro_3    ldy SWTAB,x
ro_4    lda SWTAB,x
        tax
        inx
        rts
ro_5    ldy #0
        rts
; the next 4K of the list in the window
nb      pha
        inc curbank                 ; (the VBI puts it back to this)
        lda curbank
nb_1    sta $D65F
        pla
        rts

sw_go   ldx vbx+1
        stx nb_1+2
        lda pbbank                  ; (the fourth bank)
        sta rdbank
        mwa #$140 vp                ; the list, in columns, put together by the blitter
        lda #SWCOLPG
        jsr bkpages
        mwa #SWJOIN&$FFFF ptr
        lda #SWJOIN/$10000
        jsr blit_
sw_w    lda (vbx),y
        bne sw_w
        sta t1                      ; the text, a bit for each dot: 42 columns of 4 * SWLINES
        sta t1+1
        lda #SWTXTPG
        jsr half
        lda #SWTX2PG
        jsr half
        mwa #SWSNG vp
        lda #SWSNGPG
        jsr bkpages
        mwa #SWPIC vp
        lda #250
        jsr bkpages
        lda #SWTABPG
        ldx #>SWTAB
        jsr unlz
        jsr code
        ldx #3                      ; the bits of the text: white
sw_c    lda sw_bits,x
        ldy #$FF
        jsr colour
        dex
        bpl sw_c
        lda #0
        sta swpos
        sta swpos+1
        sta swsync
        ldx #SWSNGHI
        ldy #SWSNGBK
        jsr mustart
        lda tcnt
        sta swlast

sw_1    mwa #SWLST vp               ; the lines of the text that are to be seen
        jsr vwin
        ldx back
        lda scr_hi,x
        sta WIN+16
        adc #1                      ; (C=0)
        sta WIN+21+16
        lda pbbank
        sta PORTB
        jsr SWCODE
        lda pbmain
        sta PORTB
        mwa #[SWLST*256]&$FFFF ptr
        lda #SWLST/$100
        jsr blit_
        lda #1
        sta pend
sw_2    lda pend
        bne sw_2
        ldy #0
        lda #5
        sta (vbx),y
sw_3    ldx CH                      ; any key
        inx
        bne sw_k
        lda HELPFG
        bne sw_k
        lda STRIG0
        beq sw_k
        lda tcnt                    ; a line for 4 tics, 5 at once at most
        tax
        sec
        sbc swlast
        beq sw_3
        stx swlast
        clc
        adc swsync
        cmp #21
        bcc *+4
        lda #20
        tax
        and #3
        sta swsync
        txa
        lsr @
        lsr @
        beq sw_3
        clc
        adc swpos
        sta swpos
        bcc *+5
        inc swpos+1
        lda #<SWEND                 ; all of it has gone by
        cmp swpos
        lda #>SWEND
        sbc swpos+1
        jcs sw_1
        lda #0
        beq sw_x
sw_k    lda #1
sw_x    pha
        jsr muoff
        ldy #0
        tya
        sta (vbx),y
        lda #16                     ; black again
        jsr colour
        pla
        rts
; colour A: Y red, green and blue
colour  sty co_y+1
        ldy #4
        sta (vbx),y
        iny
        lda #1
        sta (vbx),y
co_y    lda #0
co_1    iny
        sta (vbx),y
        cpy #8
        bne co_1
        rts
; the blitter: list A * $10000 + ptr
blit_   ldy #$12
        sta (vbx),y
        dey
        lda ptr+1
        sta (vbx),y
        dey
        lda ptr
        sta (vbx),y
        ldy #$13
        lda #1
        sta (vbx),y
        rts

; half of the text, A pages: the dots of column t1 (* 8) to the strips
half    ldx #$40
        jsr unlz
        lda pbbank
        sta PORTB
        mwa #$4000 ptr
        lda #21
        sta cnt
ha_1    lda #16
        sta t2
ha_2    lda #0
        sta t2+1
ha_3    ldy #0
        lda (ptr),y
        beq ha_6
        sta t0
        lda t2+1                    ; line * 512
        asl @
        pha
        and #15
        ora #>WIN
        ora t1+1
        sta dst+1
        pla
        lsr @
        lsr @
        lsr @
        lsr @
        ora #$80+SWTXT/16
        sta curbank
        ldy #$1F
        sta (vbx),y
        lda t1
        sta dst
        ldy #0
ha_4    asl t0
        bcc ha_5
        lda (dst),y
        ora t2
        sta (dst),y
ha_5    iny
        cpy #8
        bne ha_4
ha_6    inw ptr
        inc t2+1
        lda t2+1
        cmp #SWLINES
        bne ha_3
        asl t2
        bcc ha_2
        lda t1
        clc
        adc #8
        sta t1
        bcc *+4
        inc t1+1
        dec cnt
        bne ha_1
        lda pbmain
        sta PORTB
        rts

; the code that writes two bytes of each entry: +1 the line, +15 the bits
code    mwa #SWLST vp
        jsr vwin
        mwa #WIN+3*21+1 dst
        lda pbbank
        sta PORTB
        mwa #SWCODE ptr
        ldx #0
cd_1    lda #$A2                    ; ldx #, ldy #, jsr row
        jsr emit
        lda SWFIRST,x
        jsr emit
        lda #$A0
        jsr emit
        lda SWFIRST+$100,x
        jsr emit
        lda #<row
        ldy #>row
        jsr emjsr
        lda SWNUM,x
        sta cnt
cd_2    ldy #0
        lda (dst),y                 ; (1: in the other half of the line)
        cmp #1
        lda #$8D                    ; sta, stx
        adc #0
        jsr emadr
        lda #14
        jsr fwd
        lda #$8C                    ; sty
        jsr emadr
        lda #7
        jsr fwd
        dec cnt
        bne cd_2
        inx
        cpx #200
        bne cd_1
        lda #$60
        jsr emit
        lda pbmain
        sta PORTB
        rts
fwd     clc
        adc dst
        sta dst
        bcc fw_x
        inc dst+1
        lda dst+1
        cmp #>[WIN+$1000]
        bne fw_x
        lda #>WIN
        sta dst+1
        jsr nb
        lda #<nb
        ldy #>nb
emjsr   pha
        lda #$20
        jsr emit
        pla
        jsr emit
        tya
        jmp emit
emadr   jsr emit
        lda dst
        jsr emit
        lda dst+1
emit    sty em_1+1
        ldy #0
        sta (ptr),y
        inw ptr
em_1    ldy #0
fw_x    rts
sw_bits dta 16,32,64,128
swpos   dta a(0)
swsync  dta 0
swlast  dta 0
        .endl
        .if * > STORYAT+STORYPG*256
        .error 'story.inc is too long'
        .endif
