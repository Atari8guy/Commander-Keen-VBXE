; ===========================================================================
;  paddle.inc - a part of menu.inc: Paddle War (USL_PlayPaddleWar, ck_us_2.c; Omnispeak, GPL v2 or later)
;
;  Places of the ball in quarters of a dot, everything else in dots. The game goes by the clock,
;  up to 4 tics for each picture.
; ===========================================================================
se_pad  jsr mopen
        ldx #rects_n
        lda #rects_m
        jsr drects
        lda #130
        sta qx
        ldx #8
        jsr dhead
        ldx #pw_n-1
        lda #0
pw_0    sta pvis,x
        dex
        bpl pw_0
        lda #148
        sta pkx
        sta pcx
        lda #78
        sta pox
        sta pox+1
        sta pobx
        lda #62
        sta poby
        inc pnew
        jsr pscore
        jsr mclose
        jsr release
        lda tcnt
        sta plast
pw_1    lda tcnt
        tax
        sec
        sbc plast
        beq pw_1
        stx plast
        cmp #5
        bcc pw_2
        lda #4
pw_2    sta pn
pw_3    jsr ptic
        lda pdone
        bne pw_4
        lda CH
        cmp #$1C
        beq pw_5
        dec pn
        bne pw_3
pw_4    jsr pdraw
        lda pdone
        beq pw_1
        jsr confirm
pw_5    jsr release
        jmp dcard

; one tic
ptic    lda STICK0                  ; his paddle: the stick, or the keys with the arrows
        and #4
        beq pt_l
        lda STICK0
        and #8
        beq pt_r
        lda SKSTAT
        and #4
        bne pt_0
        lda KBCODE
        and #$3F
        cmp #6
        beq pt_l
        cmp #7
        bne pt_0
pt_r    lda pkx
        cmp #219
        bcs pt_0
        adc #2
        bne pt_s
pt_l    lda pkx
        cmp #79
        bcc pt_0
        sbc #2
pt_s    sta pkx
pt_0    lda pnew                    ; after a point
        beq pt_1
        lda #0
        sta pvis
        sta pnew
        lda #70
        sta pdel
        lda #10
        sta pspd
        inc pera
pt_1    lda pvis
        beq pt_5
        ldx pcnt                    ; the computer's: 2 of 3 tics, to where the ball is
        inx
        cpx #3
        bcc *+4
        ldx #0
        lda pcnt
        stx pcnt
        beq pt_3
        lda #0
        sta t0+1                    ; (A = the ball's column)
        ldx #0
        jsr pquart
        sta pbx
        lsr @
        bcs pt_2
        jsr rnd
        and #1
        ora pbx
        sta pbx
pt_2    lda pcx
        clc
        adc #6
        cmp pbx
        beq pt_3
        lda pcx
        bcs pt_4
        cmp #219
        bcs pt_3
        inc pcx
        bne pt_3
pt_4    cmp #79
        bcc pt_3
        dec pcx
        bne pt_3
pt_5    dec pdel                    ; not yet
        beq *+3
        rts
        inc pvis
        jsr rnd
pt_6    cmp #3
        bcc pt_7
        sbc #3
        bcs pt_6
pt_7    eor #$FF                    ; 1, 0, -1
        adc #2
        sta psx
        ldx #3
        lda pwon
        beq *+4
        ldx #<-3
        stx psy
        mwa #612 prx
        mwa #396 pry
pt_3    ldx #0                      ; the walls
        jsr padd
        cmp #229
        bcs pt_8
        cmp #78
        bcs pt_9
pt_8    SND WALL
        lda #0
        sec
        sbc psx
        sta psx
        jsr padd
pt_9    sta pbx
        mwa pt prx
        ldx #2
        jsr padd
        cmp #138
        bcs pt_c
        cmp #62
        bcs pt_d
        SND KSCORE
        lda #1
        sta pwon
        inc psk
        lda psk
        ldx #D_WON
        bne pt_e
pt_c    SND CSCORE
        lda #0
        sta pwon
        inc psc
        lda psc
        ldx #D_LOST
pt_e    inc pnew
        inc pshow
        cmp #21
        bne pt_d
        stx pdone
        rts
pt_d    ldx #2
        jsr padd
        sta pby
        mwa pt pry
        lda pnew
        bne pt_x
        lda psy                     ; the paddles
        bpl pt_f
        lda pby
        sec
        sbc #66
        cmp #3
        bcs pt_x
        lda pbx
        adc #5
        sec
        sbc pcx
        cmp #16
        bcs pt_x
        pha
        SND CPADDLE
        jmp pt_g
pt_f    lda pby
        sec
        sbc #132
        cmp #3
        bcs pt_x
        lda pbx
        adc #5
        sec
        sbc pkx
        cmp #16
        bcs pt_x
        pha
        lda psy                     ; faster and faster
        cmp #12
        bcs pt_h
        dec pspd
        bne pt_h
        inc psy
        lda #10
        sta pspd
pt_h    SND PADDLE
pt_g    lda #0
        sec
        sbc psy
        sta psy
        pla
        lsr @
        sec
        sbc #4
        bne *+4
        lda #<-1
        sta psx
pt_x    rts
; pt = where the ball would be next, X = 0 column, 2 line; A = in dots. pquart: where it is
padd    lda psx,x
        ldy #0
        cmp #$80
        jcc pq_1
        dey
pq_1    sty t0
        clc
        adc prx,x
        sta pt
        lda t0
        adc prx+1,x
        sta pt+1
pq_2    lsr @
        sta t0
        lda pt
        ror @
        lsr t0
        ror @
        rts
pquart  lda prx
        sta pt
        lda prx+1
        jmp pq_2

pdraw   jsr mopen
        lda pshow
        beq *+5
        jsr pscore
        ldx pdone                   ; (then the rest stays as it was)
        beq *+5
        jmp mclose
        lda pvis
        ora pera
        beq pd_1
        lda pobx
        sta qx
        lda poby
        sta qy
        lda #5
        sta bw
        lda #4
        sta bh
        ldx #0
        jsr bar
        lda pvis
        beq pd_1
        lda pbx
        sta pobx
        sta qx
        lda pby
        sta poby
        sta qy
        lda #4
        sta bw
        lda #3
        sta bh
        lda #<BALLAT
        ldy #>BALLAT
        ldx #1
        jsr copy_
pd_1    ldx #0                      ; the computer's paddle, his
        stx pera
        stx pshow
        lda #66
        jsr pd_2
        ldx #1
        lda #135
pd_2    stx pdi
        sta qy
        lda pox,x
        sec
        sbc #3
        sta qx
        lda pcx,x
        sta pox,x
        lda #15
        sta bw
        lda #2
        sta bh
        ldx #0
        jsr bar
        ldx pdi
        lda pcx,x
        sta qx
        lda #11
        sta bw
        lda #<PADAT
        ldy #>PADAT
        ldx #1
        jsr copy_
        lda pdi
        beq pd_x
        jmp mclose
pd_x    rts

pscore  lda #80
        ldy #T_KEEN
        ldx psk
        jsr ps_1
        lda #182
        ldy #T_COMP
        ldx psc
ps_1    sta qx
        stx pdi
        sty ps_2+1
        ldx #41
        cmp #182
        bne *+4
        ldx #49
        stx bw
        lda #5
        sta bh
        lda #52
        sta qy
        ldx #0
        stx gcol
        jsr bar
ps_2    ldx #0
        jsr string
        jsr text
        lda pdi
        ldx #16
ps_3    cmp #10
        bcc ps_4
        sbc #10
        inx
        bne ps_3
ps_4    pha
        cpx #16
        beq *+5
        jsr glyph
        pla
        clc
        adc #16
        tax
        jmp glyph

pvis    dta 0                       ; the ball is there
pnew    dta 0
pwon    dta 0                       ; he made the last point
pdone   dta 0                       ; what is said at the end
pcnt    dta 0
psk     dta 0                       ; points
psc     dta 0
pshow   dta 0
pera    dta 0
pw_n=*-pvis
pcx     dta 0                       ; the paddles: the computer's, his
pkx     dta 0
pox     dta 0,0                     ; where things have been drawn
pobx    dta 0
poby    dta 0
prx     dta a(0)                    ; the ball, its speed
pry     dta a(0)
psx     dta 0,0
psy=psx+2
        dta 0
pbx     dta 0
pby     dta 0
pt      dta a(0)
pdel    dta 0
pspd    dta 0
plast   dta 0
pn      dta 0
pdi     dta 0
