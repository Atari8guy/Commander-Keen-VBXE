; ===========================================================================
;  stbank.inc - ShowStatusScreen, moved to the map bank for room (M6c). It
;  draws with the main program's routines (see scrbank.inc).
; ===========================================================================
; ---- the status screen (Return) ----------------------------------------------------
b_status
        jsr wopen
        lda #28
        ldy #12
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
        ldx #4
        jsr wg19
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
xss_pt  lda #<414                   ; the pistol's icon and its shots
        sta wtile
        lda #>414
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
        lda #0                      ; keycards 424-427, two by two
        sta wi
xss_kc  ldx wi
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
        adc #21
        adc wx0
        tax
        lda wy0
        clc
        adc #7
        asl @
        asl @
        asl @
        ldy wi
        cpy #2
        bcc xss_k1
        clc
        adc #16
xss_k1  tay
        jsr wtile16
xss_kn  inc wi
        lda wi
        cmp #4
        bne xss_kc
        lda #0                      ; the cities saved: four rows, two columns
        sta wi
xss_c   ldx wi
        lda parts
        and bit_of2,x
        beq xss_cn
        lda wi
        and #3
        clc
        adc #7
        adc wy0
        sta vsy
        lda wx0
        cpx #4
        bcc xss_c1
        clc
        adc #10
xss_c1  sta vsx
        lda city_lo,x
        sta src
        lda city_hi,x
        sta src+1
        jsr wprint
xss_cn  inc wi
        lda wi
        cmp #8
        bne xss_c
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

city_lo dta <c_lon, <c_cai, <c_syd, <c_nyc, <c_par, <c_rom, <c_mos, <c_was
city_hi dta >c_lon, >c_cai, >c_syd, >c_nyc, >c_par, >c_rom, >c_mos, >c_was
c_lon   dta c'London',0
c_cai   dta c'Cairo',0
c_syd   dta c'Sydney',0
c_nyc   dta c'New York',0
c_par   dta c'Paris',0
c_rom   dta c'Rome',0
c_mos   dta c'Moscow',0
c_was   dta c'Wash D.C.',0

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
