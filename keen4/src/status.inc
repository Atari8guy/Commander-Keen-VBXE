; ===========================================================================
;  status.inc - a part of message.inc: the status window (Return) and the pause (CK_DrawStatusWindow,
;  CK_ScrollStatusWindow, CK_ShowStatusWindow, ck_play.c; Omnispeak, GPL v2 or later).
;
;  Its pictures and words are lists like the pages of the help (textpages.py). It is drawn into the hidden screen
;  once; then the window and what it covers wait in the ring, and every step is put together from
;  them in the hidden screen and copied. The ring is filled again when the game goes on.
; ===========================================================================
STW=216                             ; (from column 40 on, lines 0-167)
STH=168
STWIN=RING
STOLD=RING+STW*STH
.macro PLACE                        ; of a number: column, line
        lda #<[:2*320+:1]
        ldy #>[:2*320+:1]
.endm

m_stat_ jsr hinit
        lda ms_hid
        sta sta_h
        lda ms_vis
        sta sta_h+1
        lda level
        clc
        adc #P_STATUS
        jsr hdraw
        lda diffic
        clc
        adc #P_DIFF
        jsr hdraw
        lda wetsuit
        beq *+4
        lda #1
        clc
        adc #P_SUIT
        jsr hdraw
        lda #$FF
        sta hl.col
        ldx #0
        jsr stbcd
        PLACE 80,72
        jsr stnum
        ldx #nextlife-score
        jsr stbcd
        PLACE 176,72
        jsr stnum
        lda shots
        ldx #5
        jsr stbin
        PLACE 216,112
        jsr stnum
        lda lives
        ldx #6
        jsr stbin
        PLACE 128,128
        jsr stnum
        lda drops
        ldx #6
        jsr stbin
        PLACE 224,128
        jsr stnum
        PLACE 80,96                 ; the council members
        jsr stpos
        lda council
        sta ms_n
swi_1   dec ms_n
        jmi swi_2
        lda #SIGNS+15
        jsr hl.chr
        jmp swi_1
swi_2   ldx #3                      ; the gems
swi_3   stx ms_n
        lda gems,x
        beq swi_4
        txa
        asl @
        asl @
        asl @
        adc #<[112*320+120]
        ldy #>[112*320+120]
        jsr stpos
        lda ms_n
        adc #SIGNS+11
        jsr hl.chr
swi_4   ldx ms_n
        dex
        bpl swi_3
        ldx #0
        ldy #2
        jsr stone
        ldx #1
        ldy #3
        jsr stone
        SND STATDOWN
        lda tcnt
        sta ms_t
        lda #2
swi_d   jsr ststep                  ; down
        cmp #STH/8
        beq swi_w
        jsr stsync
        adc stp
        cmp #STH/8+1
        bcc swi_d
        lda #STH/8
        bne swi_d
swi_w   jsr button
        SND STATUP
        lda tcnt
        sta ms_t
        lda #STH/8-2
swi_u   jsr ststep                  ; and up
        cmp #0
        jeq swi_x
        jsr stsync
        eor #$FF
        sec
        adc stp
        bcs swi_u
        lda #0
        beq swi_u
swi_x   lda #$FF                    ; the ring has to be filled
        sta orgx
        sta orgy
        jmp hdone

; the next step: 2 to 5 tics after the last one. C=0
stsync  lda tcnt
        sec
        sbc ms_t
        cmp #2
        bcc stsync
        cmp #5
        bcc *+4
        lda #5
        ldx tcnt
        stx ms_t
        clc
        rts

; the window so far down that A * 8 lines can be seen. Returns A
ststep  sta stp
        jsr bank0
        jsr newlist
        ldx #3
        ldy #0
        jsr stcopy
        lda stp
        beq se_2
        ldx #2
        ldy #0
        jsr stset
        lda stp
        asl @
        asl @
        asl @
        sbc #0                      ; (C=0)
        sta bh
        inc bmode
        lda #STH/8
        sec
        sbc stp
        tax
        beq se_3
se_1    clc
        lda bsrc
        adc #<[STW*8]
        sta bsrc
        lda bsrc+1
        adc #>[STW*8]
        sta bsrc+1
        bcc *+4
        inc bsrc+2
        dex
        bne se_1
se_3    jsr put
se_2    ldx #0
        ldy #1
        jsr stcopy
        jsr stdo
stend_  lda stp
        rts
; only one copy, X to Y
stone   sty sti
        jsr bank0
        jsr newlist
        ldy sti
        jsr stcopy
stdo    jsr endlist
        jsr golist
        jmp bwait

; all of place X to place Y: 0 hidden screen, 1 the one he sees, 2 STWIN, 3 STOLD
stcopy  jsr stset
        jmp put
stset   lda sta_l,x
        sta bsrc
        lda sta_m,x
        sta bsrc+1
        lda sta_h,x
        sta bsrc+2
        lda sta_s,x
        sta bsy
        lda sta_t,x
        sta bsy+1
        lda sta_l,y
        sta bdst
        lda sta_m,y
        sta bdst+1
        lda sta_h,y
        sta bdst+2
        lda sta_s,y
        sta bdy
        lda sta_t,y
        sta bdy+1
        lda #0
        sta bmode
        sta bw+1
        lda #1
        sta bsx
        lda #STW-1
        sta bw
        lda #STH-1
        sta bh
        rts
sta_l   dta 40,40,<STWIN,<STOLD
sta_m   dta $40,$40,>STWIN,>STOLD
sta_h   dta 0,0,^STWIN,^STOLD
sta_s   dta <320,<320,STW,STW
sta_t   dta >320,>320,0,0
stp     dta 0

; the three bytes at score + X, hundreds: eight digits. X = the first one
stbcd   inx
        inx
        ldy #0
sbc_1   lda score,x
        pha
        lsr @
        lsr @
        lsr @
        lsr @
        sta stdig,y
        iny
        pla
        and #15
        sta stdig,y
        iny
        dex
        cpy #6
        bne sbc_1
        ldx #0
        stx stdig+6
        stx stdig+7
        rts
; A in digits; X stays
stbin   ldy #0
        sty stdig+5
        sty stdig+6
sbi_1   cmp #100
        bcc sbi_2
        sbc #100
        inc stdig+5
        bne sbi_1
sbi_2   cmp #10
        bcc sbi_3
        sbc #10
        inc stdig+6
        bne sbi_2
sbi_3   sta stdig+7
        rts
; digits X to 7 at Y:A
stnum   jsr stpos
        lda #0
        sta stz
snu_1   stx sti
        lda stdig,x
        ora stz
        jne snu_2
        cpx #7
        jeq snu_2
        lda #SIGNS
        bne snu_3
snu_2   lda stdig,x
        clc
        adc #SIGNS+1
        sta stz
snu_3   jsr hl.chr
        ldx sti
        inx
        cpx #8
        bne snu_1
        rts
stpos   sta hl.pos
        sty hl.pos+1
        clc
        rts
stdig   :8 dta 0
stz     dta 0
sti     dta 0

; ---- the pause: a window, and the music waits ------------------------------------------------
m_paus_ lda muon
        pha
        lda #0
        sta muon
        sta mvv
        sta mvv+1
        sta mvv+2
        sta mpv
        lda #W_PAUSED
        jsr window
        jsr button
        pla
        sta muon
        rts
