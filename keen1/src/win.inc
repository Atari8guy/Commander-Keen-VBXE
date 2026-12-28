; ===========================================================================
;  win.inc - M5b: text windows drawn with Keen's own font (main program)
;
;  From the reconstructed Keen 1 v1.31 source (GPL v2): IDLIBC.C DrawWindow,
;  CenterWindow, ExpWin(H/V), Print; IDASM.ASM DrawChar/DrawTile/DrawSprite
;  (x in 8-pixel columns, y in pixels); KEENDEMO.C ShowLives; KEENSCRN.C
;  CheckMapKeenTiles (the ship), Ack, PrintGrey; KEENMAIN.C ShowStatusScreen.
;
;  The original draws windows into the page from its byte-aligned start, 4
;  or 5 bytes (plus the pel pan) left of what is shown, so column c lands at
;  screen x = c*8 - 32 - (originx in pixels & 15). Windows are drawn into
;  the shown buffer one blit per character; closing one redraws the screen.
; ===========================================================================
VR_FONT  = $006000
VR_WBCB  = $003E00              ; the BCB for these one-off blits
SCR_CX   = 23                   ; centre column: (23+1)*8 - 32 = x 160 (the original: 19)
SCR_CY   = 11
SH_KWALKR1 = 0                  ; KEENWALKR1SPR

; ---- one blit, waited for: wsrc, wsp (source pitch), wdst, ww/wh (size-1), wmode
wblit   ldy #VB_BLITTER
xwbl_w   lda (vbx),y
        bne xwbl_w
        lda pb_main                 ; (not over an extended bank: see vbi)
        sta PORTB
        jsr bank0                   ; window = VRAM $000000
        ldx #2
xwbl_c   lda wsrc,x
        sta WIN+$3E00,x
        lda wdst,x
        sta WIN+$3E06,x
        dex
        bpl xwbl_c
        lda wsp
        sta WIN+$3E03
        lda wsp+1
        sta WIN+$3E04
        lda #1
        sta WIN+$3E05
        sta WIN+$3E0B
        lda wdp                     ; destination step (BUF_W, or -BUF_W)
        sta WIN+$3E09
        lda wdp+1
        sta WIN+$3E0A
        lda ww
        sta WIN+$3E0C
        lda wwh
        sta WIN+$3E0D
        lda #0
        sta WIN+$3E11
        sta WIN+$3E12
        sta WIN+$3E13
        lda wh
        sta WIN+$3E0E
        lda wand
        sta WIN+$3E0F
        lda wxor
        sta WIN+$3E10
        lda wmode
        sta WIN+$3E14
        ldy #VB_BL_ADR0
        lda #<VR_WBCB
        sta (vbx),y
        iny
        lda #>VR_WBCB
        sta (vbx),y
        iny
        lda #^VR_WBCB
        sta (vbx),y
        iny
        lda #1
        sta (vbx),y
xwbl_e   lda (vbx),y
        bne xwbl_e
        lda inb1                    ; called from the map bank: MEMAC off
        beq xwbl_x
        lda #0
        sta curbank
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        lda pb_bank                 ; and that bank back
        ora #$04
        sta PORTB
xwbl_x   rts

; wdst = shown view + Y pixels down + column X (signed: x*8 - 32 - pan)
wpos    stx wcx
        sty wpy
        lda wpy                     ; py * 336 = py*256 + py*64 + py*16
        sta wt24+1
        lda #0
        sta wt24
        sta wt24+2
        lda wpy
        sta wm
        lda #0
        sta wm+1
        ldx #4
xwp_s    asl wm
        rol wm+1
        dex
        bne xwp_s                    ; py*16
        lda wm
        clc
        adc wt24
        sta wt24
        lda wm+1
        adc wt24+1
        sta wt24+1
        bcc xwp_1
        inc wt24+2
xwp_1    asl wm
        rol wm+1
        asl wm
        rol wm+1                    ; py*64
        lda wm
        clc
        adc wt24
        sta wt24
        lda wm+1
        adc wt24+1
        sta wt24+1
        bcc xwp_2
        inc wt24+2
xwp_2    lda wcx                     ; x*8 - 32 - pan, signed 16
        sta wm
        lda #0
        sta wm+1
        lda wcx
        bpl xwp_3
        dec wm+1
xwp_3    asl wm
        rol wm+1
        asl wm
        rol wm+1
        asl wm
        rol wm+1
        lda ox3+1
        and #15
        clc
        adc #32
        sta wq
        lda wm
        sec
        sbc wq
        sta wm
        lda wm+1
        sbc #0
        sta wm+1
        lda nxa                     ; dst = view + rows + column offset
        clc
        adc wt24
        sta wdst
        lda nxa+1
        adc wt24+1
        sta wdst+1
        lda nxa+2
        adc wt24+2
        sta wdst+2
        lda wdst
        clc
        adc wm
        sta wdst
        lda wdst+1
        adc wm+1
        sta wdst+1
        lda wm+1
        and #$80
        beq xwp_4
        lda #$FF
xwp_4    adc wdst+2
        sta wdst+2
        rts

; DrawChar: A = character, X = column, Y = character row
wchar   sta wch
        tya
        asl @
        asl @
        asl @
        tay
wcharp  jsr wpos                    ; (Y in pixels)
        lda wch                     ; source: font + ch*64
        asl @
        asl @
        asl @
        asl @
        asl @
        asl @
        sta wsrc
        lda wch
        lsr @
        lsr @
        clc
        adc #>VR_FONT
        sta wsrc+1
        lda #^VR_FONT
        sta wsrc+2
        lda #8
        sta wsp
        lda #0
        sta wsp+1
        lda #7
        sta ww
        sta wh
        lda #BM_COPY
        sta wmode
        jmp wblit

; DrawTile: wtile = tile number, X = column, Y = pixel row
wtile16 jsr wpos
        lda #0
        sta wsrc
        lda wtile
        sta wsrc+1
        lda wtile+1
        clc
        adc #^VR_TILES
        sta wsrc+2
        lda #16
        sta wsp
        lda #0
        sta wsp+1
        lda #15
        sta ww
        sta wh
        lda #BM_COPY
        sta wmode
        jmp wblit

; DrawSprite: A = shape, X = column, Y = pixel row (colour 0 transparent)
wsprite sta wch
        jsr wpos
        ldx wch
        lda spr_lo,x
        sta wsrc
        lda spr_mid,x
        sta wsrc+1
        lda spr_hi,x
        sta wsrc+2
        lda spr_w,x
        sta wsp
        sec
        sbc #1
        sta ww
        lda #0
        sta wsp+1
        lda spr_h,x
        sec
        sbc #1
        sta wh
        lda #1
        sta wmode
        jmp wblit

; ---- DrawWindow (wxl, wyl, wxh, wyh); sets sx = leftedge = xl+1, sy = yl+1
; (the frame a character at a time, the inside, all blanks, as one fill)
wdraw   lda wxl                     ; top and bottom rows
        sta wc
xwd_t   lda #2
        ldx wc
        cpx wxl
        bne xwd_t1
        lda #1
xwd_t1  cpx wxh
        bne xwd_t2
        lda #3
xwd_t2  ldy wyl
        jsr wchar
        lda #7
        ldx wc
        cpx wxl
        bne xwd_b1
        lda #6
xwd_b1  cpx wxh
        bne xwd_b2
        lda #8
xwd_b2  ldy wyh
        jsr wchar
        lda wc
        cmp wxh
        inc wc
        bcc xwd_t
        ldy wyl                     ; the sides
        iny
        sty wr
xwd_s   cpy wyh
        bcs xwd_f
        lda #4
        ldx wxl
        jsr wchar
        lda #5
        ldx wxh
        ldy wr
        jsr wchar
        inc wr
        ldy wr
        jmp xwd_s
xwd_f   lda wxh                     ; inside: (xh-xl-1)*8 x (yh-yl-1)*8 of colour 15
        sec
        sbc wxl
        sec
        sbc #1
        beq xwd_x
        ldx #0                      ; (16 bits: wider than 32 columns)
        stx wwh
        asl @
        asl @
        rol wwh
        asl @
        rol wwh
        sec
        sbc #1
        sta ww
        bcs xwd_w
        dec wwh
xwd_w
        lda wyh
        sec
        sbc wyl
        sec
        sbc #1
        beq xwd_x
        asl @
        asl @
        asl @
        sec
        sbc #1
        sta wh
        lda wyl
        clc
        adc #1
        asl @
        asl @
        asl @
        tay
        ldx wxl
        inx
        lda ww
        pha
        lda wh
        pha
        jsr wpos
        pla
        sta wh
        pla
        sta ww
        lda #0
        sta wand
        lda #15
        sta wxor
        lda #BM_COPY
        sta wmode
        jsr wblit
        lda #0
        sta wwh
        lda #$FF
        sta wand
        lda #0
        sta wxor
xwd_x   ldx wxl
        inx
        stx vsx
        stx wleft
        ldx wyl
        inx
        stx vsy
        rts

; CenterWindow(A = width, Y = height)
wcenter sta wwid
        sty whgt
        lsr @
        sta wq
        lda #SCR_CX
        sec
        sbc wq
        sta wxl
        clc
        adc wwid
        adc #1
        sta wxh
        lda whgt
        lsr @
        sta wq
        lda #SCR_CY
        sec
        sbc wq
        sta wyl
        clc
        adc whgt
        adc #1
        sta wyh
        jmp wdraw

; ExpWin(A = width, Y = height): grows the window a step per frame
wexp    ldx #0
        sta wsw
        sty wsh
        lda #0
        sta wmd                     ; 0 both, 1 width only, 2 height only
xwe_p    lda wsw
        sta wstk_w,x
        lda wsh
        sta wstk_h,x
        inx
        lda wmd
        bne xwe_h
        lda wsw
        cmp #3
        bcc xwe_v0
        lda wsh
        cmp #3
        bcc xwe_h0
        dec wsw
        dec wsw
        dec wsh
        dec wsh
        jmp xwe_p
xwe_h0   lda #1                      ; ExpWinH from here
        sta wmd
        bne xwe_h
xwe_v0   lda wsh
        cmp #3
        bcc xwe_go
        lda #2                      ; ExpWinV from here
        sta wmd
xwe_h    lda wmd
        cmp #1
        bne xwe_v
        lda wsw
        cmp #3
        bcc xwe_go
        dec wsw
        dec wsw
        jmp xwe_p
xwe_v    lda wsh
        cmp #3
        bcc xwe_go
        dec wsh
        dec wsh
        jmp xwe_p
xwe_go   stx wn                      ; smallest first, one per frame
xwe_d    dec wn
        bmi xwe_x
        jsr wframe
        ldx wn
        lda wstk_w,x
        ldy wstk_h,x
        jsr wcenter
        jmp xwe_d
xwe_x    rts

; wait for the next frame
wframe  jsr snd_svc
        lda RTCLOK+2
xwf_w    cmp RTCLOK+2
        beq xwf_w
        rts

; ---- Print / PrintGrey: (src) at sx, sy; \\n = 10. wgrey = $80 for grey.
wprint  ldy #0
        lda (src),y
        beq xwpr_x
        inc src
        bne xwpr_1
        inc src+1
xwpr_1   cmp #10
        bne xwpr_2
        inc vsy
        lda wleft
        sta vsx
        jmp wprint
xwpr_2   ora wgrey
        ldx vsx
        ldy vsy
        jsr wchar
        inc vsx
        jmp wprint
xwpr_x   rts

; print the string after the jsr (returns past its 0)
wputs   pla
        sta src
        pla
        sta src+1
        inc src
        bne xwps_1
        inc src+1
xwps_1   jsr wprint
        lda src+1                  ; src is on the 0: return past it
        pha
        lda src
        pha
        rts

; ---- numbers: wnum (4 bytes) as decimal, no leading zeros -> wdig, wlen
wdec    ldx #3
xwdc_c   lda wnum,x
        sta sc4,x
        dex
        bpl xwdc_c
        lda #$50                    ; put_score's digits to a scratch line
        sta spos
        ldx #0
        jsr psc_d
        ldx #0                      ; skip leading zeros (keep the last digit)
xwdc_z   lda stext+$50,x
        cmp #'0'
        bne xwdc_n
        inx
        cpx #7
        bne xwdc_z
xwdc_n   stx wq
        lda #8
        sec
        sbc wq
        sta wlen
        ldy #0
xwdc_m   lda stext+$50,x
        sta wdig,y
        inx
        iny
        cpy wlen
        bne xwdc_m
        lda #0
        sta wdig,y
        lda #<wdig
        sta src
        lda #>wdig
        sta src+1
        rts

; ---- input: C=1 if a button or key is down (or a key waits)
wany    lda CH
        cmp #$FF
        bne xwa_y
wbtn    lda STRIG0                  ; (buttons only)
        beq xwa_y
        lda scheme
        cmp #2
        bne xwa_n
        lda PADDL0
        bmi xwa_n2
        bpl xwa_y
xwa_n2   lda PADDL1
        bpl xwa_y
xwa_n    clc
        rts
xwa_y    sec
        rts

; buttons up (the keyboard is cleared)
wrelease
        lda #$FF
        sta CH
xwr_w    lda STRIG0
        beq xwr_w
        lda scheme
        cmp #2
        bne xwr_x
        lda PADDL0
        bpl xwr_w
        lda PADDL1
        bpl xwr_w
xwr_x    lda #$FF
        sta CH
        rts

; Ack: animated cursor (characters 9-13) at sx, sy until a button or key
wack    jsr wcur                    ; Ack: the rolling ball until a key or button
        jmp wrelease

; Get's animated cursor (chars 9-12, a step every 5 VBLs) at sx, sy until a
; key (A = its code) or a button (A = $FF); the cursor is then erased
wcur    lda #0
        sta wan
xwc_l    lda wan
        clc
        adc #9
        ldx vsx
        ldy vsy
        jsr wchar
        lda #4
        sta wq
xwc_f    jsr wframe
        lda CH
        cmp #$FF
        bne xwc_k
        jsr wbtn
        bcs xwc_b
        dec wq
        bne xwc_f
        lda wan
        clc
        adc #1
        and #3
        sta wan
        jmp xwc_l
xwc_k    ldx #$FF
        stx CH
        bne xwc_e
xwc_b    lda #$FF
xwc_e    pha
        lda #' '
        ldx vsx
        ldy vsy
        jsr wchar
        pla
        rts

; close a window: redraw the whole screen
wclose  lda #0
        sta winup
        lda #$FF
        sta ftx
        jmp render

wopen   lda #<BUF_W
        sta wdp
        lda #>BUF_W
        sta wdp+1
        lda #1
        sta winup
        lda #0
        sta wgrey
        sta wxor
        sta wwh
        lda #$FF
        sta wand
        rts

; ---- ShowLives ------------------------------------------------------------
show_lives
        lda #S_KEENSLEFT
        jsr play_snd
        jsr wopen
        lda #16
        ldy #4
        jsr wexp
        lda vsx
        sta wx0
        lda #10
        jsr wtext
        lda #0
        sta wi
xsl_l    lda wi
        cmp lives
        bcs xsl_w
        cmp #6
        bcs xsl_w
        asl @
        sec                         ; x + 2i + 1
        adc wx0
        tax
        lda vsy
        asl @
        asl @
        asl @
        clc
        adc #11
        tay
        lda #SH_MAPD1
        jsr wsprite
        inc wi
        jmp xsl_l
xsl_w    lda #60                     ; 60 frames, or until a button or key
        sta wq
xsl_f    jsr wframe
        jsr wany
        bcs xsl_r
        dec wq
        bne xsl_f
xsl_r    jsr wrelease
        jmp wclose

; ---- the ship: which parts are still missing ------------------------------------
ship_win
        jsr wopen
        lda #20
        ldy #8
        jsr wexp
        lda #11
        jsr wtext
        lda #12
        jsr wtext
        lda #13
        jsr wtext
        lda vsy
        sec
        sbc #4
        asl @
        asl @
        asl @
        sta wpy0
        lda #0
        sta wi
xsw_l    ldx wi
        lda parts
        and bit_of2,x
        bne xsw_n
        lda #<321
        clc
        adc wi
        sta wtile
        lda #>321
        sta wtile+1
        lda wi                      ; leftedge + 3 + 4i
        asl @
        asl @
        clc
        adc #3
        adc wleft
        tax
        ldy wpy0
        jsr wtile16
xsw_n    inc wi
        lda wi
        cmp #4
        bne xsw_l
        lda #15
        sta wq
xsw_f    jsr wframe
        dec wq
        bne xsw_f
        jsr wack
        jmp wclose
bit_of2 dta 1,2,4,8

; ShowStatusScreen: in the map bank (stbank.inc); this calls it
show_status
        ldx #<b_status
        ldy #>b_status
        jsr far_call1
        jmp wclose                  ; the redraw runs here, with no bank mapped

show_message
        jsr wopen
        ldx #<get_msg               ; the text comes from bank 1
        ldy #>get_msg
        jsr far_call1
        lda #21
        ldy #10
        jsr wcenter
        lda #<MSGBUF
        sta src
        lda #>MSGBUF
        sta src+1
        jsr wprint
        lda #14                     ; PrintC: 1 + 19 - 13/2 (RETURN on an Atari)
        sta vsx
        lda #16
        sta vsy
        lda #19
        jsr wtext
        jsr wrelease
xsm_w   jsr wcur                    ; RETURN (or a button, for joysticks)
        cmp #$0C
        beq xsm_d
        cmp #$FF
        bne xsm_w
xsm_d   jsr wrelease
        jmp wclose

; print text number A (kept in bank 1) at sx, sy
wtext   sta wtid
        ldx #<get_text
        ldy #>get_text
        jsr far_call1
        lda #<MSGBUF
        sta src
        lda #>MSGBUF
        sta src+1
        jmp wprint
