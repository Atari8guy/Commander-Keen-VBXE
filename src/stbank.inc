; ===========================================================================
;  stbank.inc - ShowStatusScreen, moved to the map bank for room (M6c). It
;  draws with the main program's routines (see scrbank.inc).
; ===========================================================================
; ---- the status screen (Return) ----------------------------------------------------
b_status
        jsr wopen
        lda #28
        ldy #13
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
xss_p    stx wi
        lda #14
        jsr wgcol
        ldx wi
        dex
        bne xss_p
        lda #16
        jsr btext
        jsr wg2
        jsr wg2
        jsr wg2
        lda #17
        jsr btext
        lda vsx
        clc
        adc #6
        sta vsx
        jsr wputs
        dta c' ',10,0
        jsr wg2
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
        cmp #6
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
xss_pt   lda #0                      ; ship parts: 448-451 found, 321-324 not
        sta wi
xss_pl   ldx wi
        lda parts
        and bit_of2,x
        php
        lda #<321
        plp
        beq xss_p1
        lda #<448
xss_p1   clc
        adc wi
        sta wtile
        lda #1
        sta wtile+1
        lda wi                      ; x + 16 + 3i
        asl @
        adc wi
        clc
        adc #16
        adc wx0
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
        inc wi
        lda wi
        cmp #4
        bne xss_pl
        lda #0                      ; keycards 424-427
        sta wi
xss_kc   ldx wi
        lda kcards
        and bit_of2,x
        beq xss_kn
        lda #<424
        clc
        adc wi
        sta wtile
        lda #>424
        sta wtile+1
        lda wi
        and #1
        asl @
        asl @
        clc
        adc #19
        adc wx0
        tax
        lda wy0
        clc
        adc #7
        asl @
        asl @
        asl @
        clc
        adc #3
        ldy wi
        cpy #2
        bcc xss_k1
        adc #17                     ; (+ the carry: 18)
xss_k1   tay
        jsr wtile16
xss_kn   inc wi
        lda wi
        cmp #4
        bne xss_kc
        lda #<414                   ; raygun icon
        sta wtile
        lda #>414
        sta wtile+1
        lda wx0
        clc
        adc #3
        tax
        lda wy0
        clc
        adc #7
        asl @
        asl @
        asl @
        adc #4
        tay
        jsr wtile16
        lda ammo                    ; charges at x+3, y+11
        sta wnum
        lda ammo+1
        sta wnum+1
        lda #0
        sta wnum+2
        sta wnum+3
        jsr wdec
        lda wx0
        clc
        adc #3
        sta vsx
        lda wy0
        clc
        adc #11
        sta vsy
        jsr wprint
        lda pogo                    ; the pogo stick
        beq xss_w
        lda #<415
        sta wtile
        lda #>415
        sta wtile+1
        lda wx0
        clc
        adc #11
        tax
        lda wy0
        clc
        adc #8
        asl @
        asl @
        asl @
        adc #4
        tay
        jsr wtile16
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

; sx = x+8; PrintGrey(" "); sx += 6; PrintGrey(" \n")
wg2     lda #8
        clc
        adc wx0
        sta vsx
        jsr wputs
        dta c' ',0
        lda vsx
        clc
        adc #6
        sta vsx
        jsr wputs
        dta c' ',10,0
        rts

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

; ---- ShowMessage (a Yorp statue): the level's text, then "Press RETURN:" ----
