; ===========================================================================
;  msprite.inc - every sprite the logic placed this update (sprite_list,
;  last object first so Keen ends on top), in the frame's blitter list
;
;  Each sprite is clipped at the buffer's four edges (336 x 224). The cells
;  under last frame's sprites are kept in world pixels, so they can be
;  erased whatever the origin did since.
;
;  Order in the list: from the top down, in bands of BANDH tile rows. A band
;  erases last frame's cells in its rows, then draws the sprites that are ready:
;  all their rows are erased, and so is everything below them in the pile
;  (SK, see spr_after), then the foreground over those. With many sprites the
;  upper ones would otherwise be drawn after the beam has passed them.
; ===========================================================================
MAXSPR  = 24
BUF_H   = ROWS*16
BANDH   = 2                 ; rows in a band

OC0     = $BD30             ; last frame's sprites: their cells (row 0 = $FF: none)
OC1     = OC0+MAXSPR
OR0     = OC1+MAXSPR
OR1     = OR0+MAXSPR
SR0     = OR1+MAXSPR        ; this frame's: first row
SR1     = SR0+MAXSPR        ;              last row, first and last column
SC0     = SR1+MAXSPR
SC1     = SC0+MAXSPR
        .if SC1+MAXSPR > SPAWN
        .error 'sprite tables run into the spawn list'
        .endif

; ---- clip every sprite for the origin (tx, ty) and mark the cover map ------
; every band from the top: erase, sprites, foreground
bands   jsr m3_before               ; (map tile copies only: safe before all bands)
        lda #0
        sta bhi
bnd_l   lda bhi
        sta blo
        cmp #ROWS
        bcs bnd_x
        adc #BANDH                  ; (C=0)
        ldx npl                     ; doors and exits: all in one, in the old order
        bne bnd_2
        cmp #ROWS+1
        bcc bnd_3
bnd_2   lda #ROWS
bnd_3   sta bhi
        jsr old_erase
        jsr spr_draw
        lda npl
        bne bnd_x                   ; (m3_after draws the foreground)
        jsr spr_fg
        jmp bnd_l
bnd_x   rts

; ---- the sprites' blitter copies, in list order -----------------------------
spr_draw
        ldx #0
sd_l    cpx nspr
        bcc sd_1
        rts
sd_1    stx scur
        lda s_vis,x
        jeq sd_n
        lda SK,x                    ; ready in this band?
        cmp blo
        jcc sd_n
        cmp bhi
        jcs sd_n
        lda nbcb
        cmp #MAXBCB
        jcs sd_n
        ldy sps,x                   ; source + skipped rows * w + skipped columns
        lda #0
        sta m3
        sta m3+1
        sta m16+1
        lda s_ys,x
        beq sd_m0                   ; (not cut off at the top)
        sta m16
        lda spr_w,y                 ; rows * w: w is 8..24, shift-add
        sta tmp
sd_m    lsr tmp
        bcc sd_m1
        lda m3
        clc
        adc m16
        sta m3
        lda m3+1
        adc m16+1
        sta m3+1
sd_m1   asl m16
        rol m16+1
        lda tmp
        bne sd_m
sd_m0   lda m3
        clc
        adc s_xs,x
        sta m3
        bcc sd_m2
        inc m3+1
sd_m2   ldy #0
        lda sps,x
        tax
        lda spr_lo,x
        clc
        adc m3
        sta (lp3),y
        iny
        lda spr_mid,x
        adc m3+1
        sta (lp3),y
        iny
        lda spr_hi,x
        adc #0
        sta (lp3),y
        iny
        lda spr_w,x                 ; src step y = width
        sta (lp3),y
        iny
        lda #0
        sta (lp3),y
        iny
        lda #1
        sta (lp3),y
        ldx scur
        lda s_y0,x                  ; dst = tbase + y0*336 + x0
        jsr mul336
        ldx scur
        lda m3
        clc
        adc s_x0,x
        sta m3
        lda m3+1
        adc s_x0h,x
        sta m3+1
        lda m3+2
        adc #0
        sta m3+2
        ldy #6
        lda m3
        clc
        adc tbase
        sta (lp3),y
        iny
        lda m3+1
        adc tbase+1
        sta (lp3),y
        iny
        lda m3+2
        adc tbase+2
        sta (lp3),y
        iny
        lda #<BUF_W
        sta (lp3),y
        iny
        lda #>BUF_W
        sta (lp3),y
        iny
        lda #1
        sta (lp3),y
        iny
        lda s_w,x
        sec
        sbc #1
        sta (lp3),y
        iny
        lda #0
        sta (lp3),y
        iny
        lda s_h,x
        sec
        sbc #1
        sta (lp3),y
        iny
        lda #$FF
        sta (lp3),y
        iny
        lda #0
        sta (lp3),y                 ; xor
        iny
        sta (lp3),y                 ; collision
        iny
        sta (lp3),y                 ; zoom
        iny
        sta (lp3),y                 ; pattern
        iny
        lda #1|BM_NEXT              ; mode 1: colour 0 is transparent
        sta (lp3),y
        jsr bcb_next
sd_n    ldx scur
        inx
        jmp sd_l

; ---- foreground tiles (intile -1) over every sprite -------------------------
spr_fg  ldx #0
sf_l    cpx nspr
        bcc sf_1
        rts
sf_n    ldx scur
        inx
        bne sf_l
sf_1    stx scur
        lda s_vis,x
        beq sf_n
        lda SK,x
        cmp blo
        bcc sf_n
        cmp bhi
        bcs sf_n
        lda SR0,x
        sta erow
sf_r    ldx erow
        lda c21_lo,x
        sta tmp
        lda c21_hi,x
        clc
        adc #>COVER
        sta tmp+1
        txa
        adc fty                     ; (C=0)
        tay
        lda rowlo,y
        clc
        adc ftx
        sta mp
        lda rowhi,y
        adc #0
        sta mp+1
        ldx scur
        lda SC1,x
        sta sfc1
        ldy SC0,x
sf_c    lda (mp),y
        tax
        lda INTILE,x
        bmi sf_f                    ; $FF: opaque, $E0 + n: see-through tile n
sf_cn   cpy sfc1
        beq sf_rn
        iny
        bne sf_c
sf_f    cmp #$E0
        bcc sf_cn
        lda (tmp),y                 ; once per band is enough for a whole crowd:
        eor bhi                     ; the cover map keeps the band in bits 1-6
        and #$7E
        beq sf_cn
        eor (tmp),y
        sta (tmp),y
        lda INTILE,x
        sty ecol
        cmp #$FF
        beq sf_op
        jsr mask_bcb
        jmp sf_g
sf_op   jsr erase_bcb
sf_g    ldy ecol
        jmp sf_cn
sf_rn   ldx scur
        lda erow
        cmp SR1,x
        jeq sf_n
        inc erow
        jmp sf_r

; intile -2 (IDASM.ASM DrawTile, masked): the cell = (cell AND mask) OR tile,
; plane by plane, so two passes: AND with page 2n of VR_MTILES (the mask's
; colour, + $E0: never 0, and it clears bit 4 of the opaque black), then OR
; with page 2n + 1. A = $E0 + n
mask_bcb
        ldy nbcb
        cpy #MAXBCB-1
        bcs mk_x
        and #$1F
        asl @
        sta mkpg
        lda #BM_AND|BM_NEXT
        jsr mk_one
        inc mkpg
        lda #BM_OR|BM_NEXT
mk_one  sta mkmode
        lda lp3
        sta lp2
        lda lp3+1
        sta lp2+1
        jsr erase_bcb               ; a tile copy to the cell, then change it
        ldy #1
        lda mkpg
        clc
        adc #>VR_MTILES
        sta (lp2),y
        iny
        lda #^VR_MTILES
        adc #0
        sta (lp2),y
        ldy #20
        lda mkmode
        sta (lp2),y
        ldx nbcb                    ; that entry is no plain copy any more
        lda #2
        sta bcbkind-1,x
mk_x    rts
mkpg    dta 0
sfc1    dta 0
mkmode  dta 0

; the old cells in this band's rows. Sprites overlap in a crowd: a cell that is
; up to date already has bit 7 in the cover map and isn't copied again.
old_erase
        ldx #0
oe3_l   cpx noe
        jcs oe3_x
        lda OR0,x
        cmp bhi
        jcs oe3_n1
        cmp blo                     ; from max(OR0, blo) ...
        bcs oe3_b
        lda blo
oe3_b   sta erow
        lda OR1,x                   ; ... to min(OR1, bhi - 1)
        cmp bhi
        bcc oe3_c
        lda bhi
        sbc #1                      ; (C=1)
oe3_c   sta oer1
        cmp erow
        jcc oe3_n1
        stx scur
        cmp cov_r1                  ; (cover_clear has to see these rows)
        bcc oe3_a
        sta cov_r1
oe3_a   lda erow
        cmp cov_r0
        bcs oe3_r
        sta cov_r0
oe3_r   ldx erow
        lda c21_lo,x
        sta tmp
        lda c21_hi,x
        clc
        adc #>COVER
        sta tmp+1
        ldx scur
        lda OC1,x
        sta oend
        ldy OC0,x
oe3_s   lda (tmp),y                 ; the next run of cells still to do
        bmi oe3_k
        sty ecol
oe3_e   ora #$80
        sta (tmp),y
        cpy oend
        beq oe3_d
        iny
        lda (tmp),y
        bpl oe3_e
        dey
oe3_d   sty ecx
        jsr cell_run
        ldy ecx
oe3_k   cpy oend
        beq oe3_y
        iny
        bne oe3_s
oe3_y   ldx scur
        lda erow
        cmp oer1
        beq oe3_n
        inc erow
        bne oe3_r
oe3_n   ldx scur
oe3_n1  inx
        jmp oe3_l
oe3_x   rts
oend    dta 0
oer1    dta 0

; ---- RAM ----------------------------------------------------------------------
SK      .ds MAXSPR          ; the row that has to be erased before it is drawn
blo     .ds 1               ; the band: rows blo .. bhi-1
bhi     .ds 1
nspr    .ds 1               ; sprites placed by the last update
spx_lo  .ds MAXSPR          ; world pixel position
spx_hi  .ds MAXSPR
spy_lo  .ds MAXSPR
spy_hi  .ds MAXSPR
sps     .ds MAXSPR          ; shape
s_vis   .ds MAXSPR          ; clipped for this frame's origin
s_x0    .ds MAXSPR
s_x0h   .ds MAXSPR
s_w     .ds MAXSPR
s_xs    .ds MAXSPR
s_y0    .ds MAXSPR
s_h     .ds MAXSPR
s_ys    .ds MAXSPR
noe     .ds 1               ; ... of the frame before: OC0 .. OR1
nold    .ds 1               ; last frame's sprites: their cells in the map
ol_c0   .ds MAXSPR
ol_c1   .ds MAXSPR
ol_r0   .ds MAXSPR
ol_r1   .ds MAXSPR
scur    .ds 1
orgx    .ds 2
orgy    .ds 2
rx      .ds 2
ry      .ds 2
scw      .ds 1
sch      .ds 1
lim     .ds 2
cs      .ds 2
ce      .ds 2
cl      .ds 1
cn      .ds 1
cskip   .ds 1
c0      .ds 2
cs2     .ds 1
