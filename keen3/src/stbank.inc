; ===========================================================================
;  stbank.inc - ShowStatusScreen, moved to the map bank for room (M6c). It
;  draws with the main program's routines (see scrbank.inc).
; ===========================================================================
; ---- the status screen (Return) ----------------------------------------------------
b_status
        jsr wopen
        lda #28
        ldy #11
        jsr wexp
        lda vsx
        sta wx0
        lda vsy
        sta wy0
        lda #$80
        sta wgrey
        lda #14
        jsr btext
        lda #12
        jsr wgcol
        lda #15
        jsr btext
        ldx #3
        jsr wg19
        lda #16
        jsr btext
        lda #3                      ; three times PrintGrey(" \n") at x + 11
        sta wi
xss_g11 lda #11
        jsr wgcol
        dec wi
        bne xss_g11
        lda #18
        jsr btext
        lda #0
        sta wgrey
        ldx #3                      ; the score, right-aligned at x+10
xss_s    lda score,x
        sta wnum,x
        dex
        bpl xss_s
        lda #10
        ldy #1
        jsr wnumat
        ldx #3                      ; the next extra Keen, at x+26
xss_e    lda nextex,x
        sta wnum,x
        dex
        bpl xss_e
        lda #26
        ldy #1
        jsr wnumat
        lda #0                      ; Keens
        sta wi
xss_k    lda wi
        cmp lives
        bcs xss_pt
        cmp #9
        bcs xss_pt
        asl @
        sec
        adc wx0
        tax
        lda wy0
        clc
        adc #3
        asl @
        asl @
        asl @
        tay
        lda #SH_KWALKR1
        jsr wsprite
        inc wi
        jmp xss_k
xss_pt  lda #<216                   ; the pistol's icon and its shots
        sta wtile
        lda #>216
        sta wtile+1
        lda wx0
        clc
        adc #21
        tax
        lda wy0
        clc
        adc #3
        asl @
        asl @
        asl @
        adc #4
        tay
        jsr wtile16
        lda ammo
        sta wnum
        lda ammo+1
        sta wnum+1
        lda #0
        sta wnum+2
        sta wnum+3
        jsr wdec
        lda wx0
        clc
        adc #24
        sta vsx
        lda wy0
        clc
        adc #4
        sta vsy
        jsr wprint
        lda #<214                   ; the Ankh and the seconds left
        sta wtile
        lda #>214
        sta wtile+1
        lda wx0
        clc
        adc #3
        jsr xss_t7
        lda ankht                   ; ankhtime / 144
        sta wq
        lda ankht+1
        sta wq2
        ldx #0
xss_a1  lda wq
        sec
        sbc #144
        tay
        lda wq2
        sbc #0
        bcc xss_a2
        sta wq2
        sty wq
        inx
        bne xss_a1
xss_a2  stx wnum
        lda #0
        sta wnum+1
        sta wnum+2
        sta wnum+3
        jsr wdec
        lda wx0
        clc
        adc #7
        sta vsx
        lda wy0
        clc
        adc #8
        sta vsy
        jsr wprint
        lda #0                      ; keycards 217-220 at x + 13, 17, 21, 25
        sta wi
xss_kc  ldx wi
        lda kcards
        and bit_of2,x
        beq xss_kn
        txa
        clc
        adc #<217
        sta wtile
        lda #>217
        sta wtile+1
        lda wi
        asl @
        asl @
        clc
        adc #13
        adc wx0
        jsr xss_t7
xss_kn  inc wi
        lda wi
        cmp #4
        bne xss_kc
xss_w    lda #$FF                    ; wait for a key (or a button)
        sta CH
        jsr wrelease
xss_wk   jsr wframe
        jsr wany
        bcc xss_wk
        jmp wrelease                ; (the caller closes it, from the main program)

; PrintGrey(" \n") at column x0 + A
wgcol   clc
        adc wx0
        sta vsx
        jsr wputs
        dta c' ',10,0
        rts

; X times PrintGrey(" \n") at x + 19
wg19    stx wi
        lda #19
        jsr wgcol
        ldx wi
        dex
        bne wg19
        rts

; tile wtile at column A, pixel row (y + 7) * 8 + 4
xss_t7  tax
        lda wy0
        clc
        adc #7
        asl @
        asl @
        asl @
        adc #4
        tay
        jmp wtile16

; wnum at sx = x0 + A - length, sy = y0 + Y
wnumat  sta wq2
        tya
        clc
        adc wy0
        sta vsy
        jsr wdec
        lda wq2
        clc
        adc wx0
        sec
        sbc wlen
        sta vsx
        jmp wprint
