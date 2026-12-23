; ===========================================================================
;  msprite.inc - every sprite the logic placed this update (sprite_list,
;  last object first so Keen ends on top), in the frame's blitter list
;
;  Each sprite is clipped at the buffer's four edges (336 x 224). The cells
;  under last frame's sprites are kept in world pixels, so they can be
;  erased whatever the origin did since.
;
;  Order in the list: the tile rows are cut into bands that no sprite, old or
;  new, reaches across (bands), and each band is finished - erase, sprites,
;  foreground - before the next one down. With many sprites the upper ones
;  would otherwise be drawn after the beam has passed them.
; ===========================================================================
MAXSPR  = 24
BUF_H   = ROWS*16
MINBAND = 3                 ; bands are at least this many rows

OC0     = $BD30             ; last frame's sprites: their cells (row 0 = $FF: none)
OC1     = OC0+MAXSPR
OR0     = OC1+MAXSPR
OR1     = OR0+MAXSPR
SR0     = OR1+MAXSPR        ; this frame's: first row
SR1     = SR0+MAXSPR        ;              last row, first and last column
SC0     = SR1+MAXSPR
SC1     = SC0+MAXSPR
XROW    = SC1+MAXSPR        ; row r and the one above it are joined by a sprite
        .if XROW+ROWS > SPAWN
        .error 'sprite tables run into the spawn list'
        .endif

; ---- clip every sprite for the origin (tx, ty) and mark the cover map ------
; every band from the top: erase, sprites, foreground
bands   jsr m3_before               ; (map tile copies only: safe before all bands)
        lda #0
        sta bhi
bnd_l    lda bhi
        sta blo
        cmp #ROWS
        bcs bnd_x
        clc
        adc #MINBAND
        ldx npl                     ; doors and exits: all in one, in the old order
        beq bnd_1
        lda #ROWS
bnd_1    tax
bnd_2    cpx #ROWS
        bcs bnd_3
        lda XROW,x
        beq bnd_4
        inx
        bne bnd_2
bnd_3    ldx #ROWS
bnd_4    stx bhi
        jsr old_erase
        jsr spr_draw
        lda npl
        bne bnd_x                    ; (m3_after draws the foreground)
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
        lda SR0,x                   ; in this band?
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
sf_1    stx scur
        lda s_vis,x
        beq sf_n
        lda SR0,x
        cmp blo
        bcc sf_n
        cmp bhi
        bcs sf_n
        sta erow
sf_r    lda erow
        clc
        adc fty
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
        beq sf_n
        inc erow
        jmp sf_r
sf_n    ldx scur
        inx
        jmp sf_l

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
        lda #0
        sta bcbkind-1,x
mk_x    rts
mkpg    dta 0
sfc1    dta 0
mkmode  dta 0

; the old cells of this band
old_erase
        ldx #0
oe3_l   cpx noe
        bcs oe3_x
        stx scur
        lda OR0,x
        cmp blo
        bcc oe3_n
        cmp bhi
        bcs oe3_n
        sta erow
oe3_r   ldx scur
        lda OC0,x
        sta ecol
        lda OC1,x
        sta ecx
        jsr cell_run
        ldx scur
        lda erow
        cmp OR1,x
        beq oe3_n
        inc erow
        bne oe3_r
oe3_n   ldx scur
        inx
        bne oe3_l
oe3_x   rts

; ---- RAM ----------------------------------------------------------------------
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
