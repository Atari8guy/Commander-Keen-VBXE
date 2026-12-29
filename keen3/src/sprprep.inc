; ===========================================================================
;  sprprep.inc - the part of the renderer that only computes (map bank):
;  the sprites clipped, their cells and order, last frame's cells. The
;  blitter list itself is written by msprite.inc, which needs the VBXE window.
; ===========================================================================
prep_far
        jsr old_cells
        lda nold
        sta noe
        jsr spr_prep
        jsr cover_mark
        jmp old_save

spr_prep
        lda tx
        jsr mul16
        lda m16
        sta orgx
        lda m16+1
        sta orgx+1
        lda ty
        jsr mul16
        lda m16
        sta orgy
        lda m16+1
        sta orgy+1
        ldx #0
spp_l   cpx nspr
        bcc spp_1
        rts
spp_1   stx scur
        lda #0
        sta s_vis,x
        ldy sps,x
        lda spr_w,y
        sta scw
        lda spr_h,y
        sta sch
        lda spx_lo,x                ; relative x (signed 16)
        sec
        sbc orgx
        sta rx
        lda spx_hi,x
        sbc orgx+1
        sta rx+1
        lda spy_lo,x
        sec
        sbc orgy
        sta ry
        lda spy_hi,x
        sbc orgy+1
        sta ry+1
        lda #<BUF_W                 ; x0..x1 = max(rx, 0) .. min(rx + w, 336)
        sta lim
        lda #>BUF_W
        sta lim+1
        lda rx
        ldy rx+1
        ldx scw
        jsr clip1
        jcc spp_n
        ldx scur
        lda c0
        sta s_x0,x
        lda c0+1
        sta s_x0h,x
        lda cn
        sta s_w,x
        lda cskip
        sta s_xs,x
        lda #<BUF_H
        sta lim
        lda #>BUF_H
        sta lim+1
        lda ry
        ldy ry+1
        ldx sch
        jsr clip1
        jcc spp_n
        ldx scur
        lda c0
        sta s_y0,x
        lda cn
        sta s_h,x
        lda cskip
        sta s_ys,x
        lda #1
        sta s_vis,x
        jsr spr_cells               ; cc0..cr1 for this sprite
        lda cr0
        sta SR0,x
        lda cr1
        sta SR1,x
        lda cc0
        sta SC0,x
        lda cc1
        sta SC1,x
        jsr spr_after
        jsr cover_rect
spp_n   ldx scur
        inx
        jmp spp_l

; SK of sprite X: its last row, or later if a sprite placed before it (so under
; it) shares a cell with it and has to wait longer
spr_after
        lda cr1
        sta SK,x
        txa
        tay
        beq sa2_x
sa2_l   dey
        bmi sa2_x
        lda s_vis,y
        beq sa2_l
        lda SK,y                    ; (most sprites don't wait longer)
        cmp SK,x
        bcc sa2_l
        beq sa2_l
        lda cr1
        cmp SR0,y
        bcc sa2_l
        lda SR1,y
        cmp cr0
        bcc sa2_l
        lda cc1
        cmp SC0,y
        bcc sa2_l
        lda SC1,y
        cmp cc0
        bcc sa2_l
        lda SK,y
        sta SK,x
        bcs sa2_l
sa2_x   rts

; clip one axis: A/Y = start (signed 16), X = length, lim = buffer size.
; C=1 if any of it shows: c0 = first (16-bit), cn = length, cskip = cut off.
clip1   sta cs
        sty cs+1
        stx cl
        txa                         ; end = start + length
        clc
        adc cs
        sta ce
        lda cs+1
        adc #0
        sta ce+1
        bmi c1_no                   ; ends left of 0
        ora ce
        beq c1_no                   ; ends at 0
        lda ce                      ; end = min(end, lim)
        cmp lim
        lda ce+1
        sbc lim+1
        bcc c1_1
        lda lim
        sta ce
        lda lim+1
        sta ce+1
c1_1    lda #0
        sta cskip
        lda cs+1                    ; start = max(start, 0)
        bpl c1_2
        lda #0
        sec
        sbc cs
        sta cskip
        lda #0
        sta cs
        sta cs+1
c1_2    lda cs                      ; start >= lim: nothing
        cmp lim
        lda cs+1
        sbc lim+1
        bcs c1_no
        lda ce
        sec
        sbc cs
        sta cn
        lda cs
        sta c0
        lda cs+1
        sta c0+1
        sec
        rts
c1_no   clc
        rts

; cells of sprite X: cc0 = x0/16, cc1 = (x0+w-1)/16, cr0 = y0/16, cr1 = (y0+h-1)/16
spr_cells
        lda s_x0h,x
        lsr @
        lda s_x0,x
        ror @
        lsr @
        lsr @
        lsr @
        sta cc0
        lda s_x0,x
        clc
        adc s_w,x
        sta tmp
        lda s_x0h,x
        adc #0
        sta tmp+1
        lda tmp
        sec
        sbc #1
        sta tmp
        lda tmp+1
        sbc #0
        lsr @
        lda tmp
        ror @
        lsr @
        lsr @
        lsr @
        sta cc1
        lda s_y0,x
        lsr @
        lsr @
        lsr @
        lsr @
        sta cr0
        lda s_y0,x
        clc
        adc s_h,x
        sec
        sbc #1
        lsr @
        lsr @
        lsr @
        lsr @
        sta cr1
        rts

; ---- the cells under last frame's sprites (map cells -> this origin) ---------
old_cells
        ldx nold
        jmp oe2_n
oe2_l   lda #$FF
        sta OR0,x
        lda ol_c1,x                 ; all of it left of, above, right of or below
        sec                         ; the buffer: nothing to erase
        sbc ftx
        bcc oe2_n
        cmp #COLS
        bcc oe2_1
        lda #COLS-1
oe2_1   sta OC1,x
        lda ol_c0,x
        sec
        sbc ftx
        bcs oe2_2
        lda #0
oe2_2   cmp #COLS
        bcs oe2_n
        sta OC0,x
        lda ol_r1,x
        sec
        sbc fty
        bcc oe2_n
        cmp #ROWS
        bcc oe2_3
        lda #ROWS-1
oe2_3   sta OR1,x
        lda ol_r0,x
        sec
        sbc fty
        bcs oe2_4
        lda #0
oe2_4   cmp #ROWS
        bcs oe2_n
        sta OR0,x
oe2_n   dex
        bpl oe2_l
        rts

; ---- this frame's cells become next frame's "old" -----------------------------
old_save
        ldy #0
        ldx #0
os2_l   cpx nspr
        bcs os2_x
        lda s_vis,x
        beq os2_n
        lda SC0,x
        clc
        adc ftx
        sta ol_c0,y
        lda SC1,x
        clc
        adc ftx
        sta ol_c1,y
        lda SR0,x
        clc
        adc fty
        sta ol_r0,y
        lda SR1,x
        clc
        adc fty
        sta ol_r1,y
        iny
os2_n   inx
        bne os2_l
os2_x   sty nold
        rts
