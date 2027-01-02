; ===========================================================================
;  help.inc - a part of message.inc: the help (HELP key) and the ending (ck_text.c;
;  Omnispeak, GPL v2 or later). textpages.py lays the pages out and describes the lists.
;
;  The hidden screen is where a page is drawn, then it is copied. In the bank without a map:
;  $4000 a part of a picture, from page HLET on the pointer and the arrows, the letters, the index of the pages
; ===========================================================================

; ---- what has to be below the banks: runs at CVMARK -----------------------------------
hlow
        .local hl,LOADER
; w * h bytes from src to the place padr of the hidden screen, AND col; 0: see-through
blk     lda pbbank
        sta PORTB
bl_r    lda padr+1
        clc
        adc #$40
        sta vp
        lda hid
        adc #0
        sta vp+1
        jsr vwin
        ldy padr
        ldx #0
bl_1    lda $4000,x
src=*-2
        beq bl_2
        and #$FF
col=*-1
        sta (dst),y
bl_2    iny
        bne bl_3
        inw vp
        jsr vwin
        ldy #0
bl_3    inx
        cpx w
        bne bl_1
        clc
        lda src
        adc w
        sta src
        bcc *+5
        inc src+1
        clc
        lda padr
        adc #<320
        sta padr
        lda padr+1
        adc #>320
        sta padr+1
        dec h
        bne bl_r
main_   lda pbmain
        sta PORTB
        rts
; letter A at pos
chr     tax
        lda pbbank
        sta PORTB
        lda HTAB-1,x
        sta w
        lda HTAB+127,x
        sta src
        lda HTAB+255,x
        sta src+1
        lda #10
        sta h
        lda pos+1
        sta padr+1
        lda pos
        sta padr
        clc
        adc w
        sta pos
        jcc bl_r
        inc pos+1
        jcs bl_r
; where the list of page X is
find    lda pbbank
        sta PORTB
        ldy HTAB+3*128,x
        lda HTAB+5*128,x
        sta off
        lda HTAB+4*128,x
        tax
        jmp main_
hid     dta 0
pos     dta a(0)
padr    dta a(0)                    ; (the next eight in the order of a picture's list)
w       dta 0
h       dta 0
ppg     dta a(0)
off     dta 0
num     dta 0
        .endl
hlow_n=*-hlow

; the letters, the index, hl
hinit   ldx #0
hi_1    lda hlow,x
        sta LOADER,x
        inx
        cpx #hlow_n
        bne hi_1
        lda ms_hid
        sta hl.hid
        lda wdir+63                 ; (the last place of the table)
        ldx wdir+127
        ldy wdir+191
        jsr hseek
        lda #HFPG
        ldx #HLET
        bne hunlz
hseek   sty hl.off
        ldy #$FF                    ; (PAGEBUF may hold something else)
        sty spg
        sty spg+1
        jsr seek
        lda hl.off
        sta soff
        rts
hunlz   ldy pbbank
        sty rdbank
        jsr unlz
        lda pbmain
        sta rdbank
        rts

; ---- draw page A and show it ----------------------------------------------------------------
hpage   jsr hdraw
        jmp present
hdraw   tax
        jsr hl.find
        tya
        ldy hl.off
        jsr hseek
hp_n    jsr getb
        cmp #1
        bcc hp_x
        beq hp_w
        cmp #3
        bcc hp_p
        beq hp_c
        cmp #4
        jeq hp_i
        sbc #32
        sta hl.col                  ; words
        jsr getb
        sta hl.pos
        jsr getb
        sta hl.pos+1
hp_1    jsr getb
        cmp #0
        beq hp_n
        jsr hl.chr
        jmp hp_1
hp_x    rts
hp_w    jsr present                 ; wait
        jsr getb
        jsr tics
        jmp hp_n
hp_c    lda #$40                    ; all red: one dot everywhere
        jsr page
        lda #4
        sta (dst),y
        lda ms_hid
        sta bdst+2
        lda #0
        sta bsx
        ldx #0
        ldy #0
        jsr screen
        jmp hp_n
hp_p    ldy #0                      ; a part of a picture
hp_2    jsr getb
        sta hl.padr,y
        iny
        cpy #8
        bne hp_2
        jsr hppush
        lda hl.num
        ldx #$40
        stx hl.src+1
        jsr hunlz
        lda #$FF
        sta hl.col
        lda #0
        sta hl.src
        jsr hl.blk
hp_r    lda hppos+2                 ; back to the list
        ldx hppos+1
        jsr seek
        lda hppos
        sta soff
        jmp hp_n
hppush  lda soff
        sta hppos
        lda spg+1
        sta hppos+1
        lda spg
        sta hppos+2
        lda hl.ppg
        ldx hl.ppg+1
        jsr seek
        lda hl.off
        sta soff
        rts
hppos   dta 0,0,0
hp_i    jsr getb                    ; the status window: into the ring, then to the hidden screen
        sta hl.ppg
        jsr getb
        sta hl.ppg+1
        jsr getb
        sta hl.off
        jsr hppush
        mwa #STWIN/256 vp
hp_j    jsr vwin
        lda #16
        ldx #>WIN
        jsr unlz
        lda vp
        clc
        adc #16
        sta vp
        cmp #STWIN/256+144
        bne hp_j
        ldx #2
        ldy #0
        jsr stone
        jmp hp_r

; the hidden screen to the one he sees
present lda ms_vis
        sta bdst+2
        lda #1
        sta bsx
        ldx #<320
        ldy #>320
; the hidden screen to $4000 of bdst+2, line step Y:X
screen  stx bsy
        sty bsy+1
        lda #0
        sta bsrc
        sta bdst
        sta bmode
        lda #$40
        sta bsrc+1
        sta bdst+1
        lda #<319
        ldx #199
        ldy #>319
        jmp one_

; A tics; C=1 when they are over
tics    sta ms_n
        lda tcnt
        sta ms_t
tw_1    jsr ticsup
        bcc tw_1
        rts
ticsup  lda tcnt
        sec
        sbc ms_t
        cmp ms_n
        rts

; ---- the help -----------------------------------------------------------------------------------
m_help_ jsr muoff
        jsr hinit
he_m    lda #P_MENU
        jsr hpage
he_1    lda #$FF
        ldy #HLET+3
        jsr pointer
        jsr present
he_2    jsr hevent
        ldx htopic
        cmp #1
        bcc he_u
        beq he_d
        cmp #4
        bcc he_2
        jne hdone
        lda hp_a,x
he_p    sta hcur
        jsr hpage
he_3    jsr hevent
        sta hcode
        cmp #5
        beq he_m
        ldx htopic
        ldy hcur
        lsr @                       ; up, left; down, right; fire
        bcs he_4
        cmp #2
        beq he_4
        tya
        cmp hp_a,x
        beq he_3
        sbc #1
        bcs he_p
he_4    iny
        tya
        cmp hp_a+1,x
        bne he_p
        lda hcode                   ; after the last page: fire, to the menu
        cmp #4
        beq he_m
        bne he_3
he_u    dex
        bpl he_s
        bmi he_2
he_d    inx
        cpx #5
        beq he_2
he_s    txa
        pha
        lda #4                      ; (a red square where it was)
        ldy #HLET
        jsr pointer
        pla
        sta htopic
        jmp he_1
; $300 bytes from page Y, AND A, at the topic's line
pointer sta hl.col
        sty hl.src+1
        ldx htopic
        lda pt_l,x
        ldy pt_h,x
        ldx #32
        jsr hpos
        lda #24
        sta hl.h
        lda #0
        sta hl.src
        jmp hl.blk
hpos    sta hl.padr
        sty hl.padr+1
        stx hl.w
        rts
PT0=48*320+48
pt_l    :5 dta <[PT0+#*24*320]
pt_h    :5 dta >[PT0+#*24*320]
hdone   lda #$FF                    ; (CVMARK isn't clean)
        sta cvno
        jmp msrel

; A: 0 up, 1 down, 2 left, 3 right, 4 fire or a key, 5 Esc
hevent  lda STICK0
        cmp #15
        bne hevent
        jsr msrel
hv_1    ldx #0
        lda STICK0
hv_2    lsr @
        bcc hv_x
        inx
        cpx #4
        bne hv_2
        lda STRIG0
        beq hv_x
        lda CH
        cmp #$FF
        beq hv_1
        and #$3F
        ldx #5
        cmp #$1C
        beq hv_x
        ldx #3
hv_3    cmp hkeys,x
        beq hv_x
        dex
        bpl hv_3
        ldx #4
hv_x    txa
        rts
hkeys   dta $0E,$0F,$06,$07
htopic  dta 0
hcur    dta 0
hcode   dta 0

; ---- the ending: all eight are free ------------------------------------------------------------
ending  jsr muoff
        lda wdir+62
        sta spg
        lda wdir+126
        sta spg+1
        mwa #ENDPG cnt
        mwa #ENDVP vp               ; (no level needs its tiles any more)
        jsr tovram
        lda #0
        ldx #ENDHI
        ldy #ENDBK
        jsr mustart
        jsr hinit
        lda #P_ENDING
en_1    sta hcur
        jsr hpage
        jsr msrel
en_2    lda htopic                  ; the arrow: 70 tics dim, 70 bright
        eor #1
        and #1
        sta htopic
        lsr @
        ror @
        sta hl.src                  ; (one or the other)
        lda #HLET+6
        sta hl.src+1
        lda #$FF
        sta hl.col
        lda #<[184*320+296]
        ldy #>[184*320+296]
        ldx #16
        jsr hpos
        lda #8
        sta hl.h
        jsr hl.blk
        jsr present
        lda #70
        sta ms_n
        lda tcnt
        sta ms_t
en_3    jsr pressed
        bcc en_4
        jsr ticsup
        bcc en_3
        bcs en_2
en_4    ldx hcur
        inx
        txa
        cpx #P_ENDING+ENDINGS
        bne en_1
        jsr muoff
        lda #0                      ; then the title: as after the last life (m_over_)
        sta leave
        sta lives
        sta htopic
        lda #1
        sta dead
        jmp hdone
