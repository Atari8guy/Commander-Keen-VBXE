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
XROW    = SR0+MAXSPR        ; row r and the one above it are joined by a sprite
        .if XROW+ROWS > SPAWN
        .error 'sprite tables run into the spawn list'
        .endif

; ---- clip every sprite for the origin (tx, ty) and mark the cover map ------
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
        ldx #ROWS-1
        lda #0
spp_x   sta XROW,x
        dex
        bpl spp_x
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
        jsr join
        jsr cover_rect
spp_n   ldx scur
        inx
        jmp spp_l

; rows cr0+1 .. cr1 belong with the row above them
join    ldy cr1
jn_l    cpy cr0
        beq jn_x
        lda #1
        sta XROW,y
        dey
        bpl jn_l
jn_x    rts

; every band from the top: erase, sprites, foreground
bands   jsr old_cells
        jsr m3_before               ; (map tile copies only: safe before all bands)
        lda #0
        sta bhi
bnd_l    lda bhi
        sta blo
        cmp #ROWS
        bcs jn_x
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
        bne jn_x                    ; (m3_after draws the foreground)
        jsr spr_fg
        jmp bnd_l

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
        lda s_ys,x
        sta m16
        lda #0
        sta m16+1
        lda spr_w,y                 ; rows * w: w is 8..24, shift-add
        sta tmp
        lda #0
        sta m3
        sta m3+1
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
        lda m3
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
        jsr spr_cells
        lda cr0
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
        lda cc0
        sta ecol
sf_c    ldy ecol
        lda (mp),y
        tax
        lda INTILE,x
        cmp #$E0                    ; $FF: opaque, $E0 + n: see-through tile n
        bcc sf_cn
        cmp #$FF
        beq sf_op
        jsr mask_bcb
        jmp sf_cn
sf_op   jsr erase_bcb
sf_cn   lda ecol
        cmp cc1
        beq sf_rn
        inc ecol
        jmp sf_c
sf_rn   lda erow
        cmp cr1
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
mkmode  dta 0

; ---- the cells under last frame's sprites (world pixels -> this origin) ------
old_cells
        lda ftx
        jsr mul16
        lda m16
        sta orgx
        lda m16+1
        sta orgx+1
        lda fty
        jsr mul16
        lda m16
        sta orgy
        lda m16+1
        sta orgy+1
        ldx #0
oe2_l   cpx nold
        bcc oe2_1
        rts
oe2_1   stx scur
        lda #$FF
        sta OR0,x
        lda #<BUF_W
        sta lim
        lda #>BUF_W
        sta lim+1
        lda ol_xl,x
        sec
        sbc orgx
        sta cs2
        lda ol_xh,x
        sbc orgx+1
        tay
        lda ol_w,x
        tax
        lda cs2
        jsr clip1
        jcc oe2_n
        ldx scur
        lda c0+1                    ; cells cc0..cc1
        lsr @
        lda c0
        ror @
        lsr @
        lsr @
        lsr @
        sta cc0
        lda c0
        clc
        adc cn
        sta tmp
        lda c0+1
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
        lda #<BUF_H
        sta lim
        lda #>BUF_H
        sta lim+1
        lda ol_yl,x
        sec
        sbc orgy
        sta cs2
        lda ol_yh,x
        sbc orgy+1
        tay
        lda ol_h,x
        tax
        lda cs2
        jsr clip1
        jcc oe2_n
        lda c0
        lsr @
        lsr @
        lsr @
        lsr @
        sta cr0
        lda c0
        clc
        adc cn
        sec
        sbc #1
        lsr @
        lsr @
        lsr @
        lsr @
        sta cr1
        ldx scur
        sta OR1,x
        lda cr0
        sta OR0,x
        lda cc0
        sta OC0,x
        lda cc1
        sta OC1,x
        jsr join
oe2_n   ldx scur
        inx
        jmp oe2_l

; the old cells of this band
old_erase
        ldx #0
oe3_l   cpx nold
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
oe3_c   jsr erase_bcb
        ldx scur
        lda ecol
        cmp OC1,x
        beq oe3_rn
        inc ecol
        bne oe3_c
oe3_rn  lda erow
        cmp OR1,x
        beq oe3_n
        inc erow
        bne oe3_r
oe3_n   ldx scur
        inx
        bne oe3_l
oe3_x   rts

; ---- this frame's drawn rectangles become next frame's "old" ----------------
old_save
        ldy #0
        ldx #0
os2_l   cpx nspr
        bcs os2_x
        lda s_vis,x
        beq os2_n
        lda s_x0,x                  ; world px = buffer px + origin
        clc
        adc orgx
        sta ol_xl,y
        lda s_x0h,x
        adc orgx+1
        sta ol_xh,y
        lda s_y0,x
        clc
        adc orgy
        sta ol_yl,y
        lda #0
        adc orgy+1
        sta ol_yh,y
        lda s_w,x
        sta ol_w,y
        lda s_h,x
        sta ol_h,y
        iny
os2_n   inx
        jmp os2_l
os2_x   sty nold
        rts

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
nold    .ds 1               ; last frame's drawn rectangles, world pixels
ol_xl   .ds MAXSPR
ol_xh   .ds MAXSPR
ol_yl   .ds MAXSPR
ol_yh   .ds MAXSPR
ol_w    .ds MAXSPR
ol_h    .ds MAXSPR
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
