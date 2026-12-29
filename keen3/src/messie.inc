; ===========================================================================
;  messie.inc - M5: Messie, the teleporters and the ship (map bank)
;
;  From the reconstructed Keen 3 v1.31 source (GPL v2): KEENDEMO.C WorldMap
;  and UpdateMessie; KEENSCRN.C ControlMapKeen and CheckMapKeenTiles.
;
;  Messie swims from path cell to path cell ($60), 8 passes each, and rests at
;  the seaweed ($61). Keen gets on by touching her and off where a shore cell
;  ($62) lies in the direction of the stick. She moves in whole pixels, so
;  her place is kept in pixels (16 bits). Her variables live as long as the
;  game: a level in between doesn't move her, a new or loaded game does.
; ===========================================================================
SH_MESSIE   = 130               ; LD1 LD2 RD1 RD2 UR1 UR2 UL1 UL2, then with Keen
RANDOM      = $D20A
MT_TELE     = 37                ; lvtab+: tiles 130-133, 134 (idle)
I_PATH      = $60
I_WEED      = $61
I_SHORE     = $62
TP_DEST     = ANLIST+192        ; where each teleporter leads (level header +240)
mesini      = $0877             ; 0: a new game, put her at the start

mex     dta a(0)                ; her place (pixels)
mey     dta a(0)
mexd    dta 0                   ; her direction: 0 left / up, 1 none, 2 right / down
meyd    dta 0
meox    dta 0                   ; the cell she came from
meoy    dta 0
mecnt   dta 0                   ; passes until the next cell
mesh    dta 0                   ; her shape
mefr    dta 0                   ; 0, 1: its second picture
mean    dta 0                   ; WorldMap's anim
mestate dta 0                   ; 1: Keen rides her
mefoot  dta 0                   ; 1: this pass began with Keen on foot: he is drawn
mecool  dta 0                   ; passes until he can get on again
metx    dta 0
mety    dta 0
tpc     dta $FF                 ; teleporter: the pass (0-31), $FF none
tps     dta 0                   ; the one at work
tpx     :16 dta 0               ; their cells
tpy     :16 dta 0
me_dir  dta 6,6,4,0,0,2,0,2,2   ; shape for meyd * 3 + mexd
me_sx   dta $FE,0,2             ; pixels a pass
me_sh   dta $FF,0,0

; map loaded: her start at the first path cell in the map's middle column
mess_init
        lda #$FF
        sta tpc
        lda #1
        sta mefoot
        lda #0
        sta mean
        sta mefr
        lda mesini
        bne mi_x
        inc mesini
        sta mestate
        sta mecool
        sta mexd                    ; to the left
        lda #1
        sta meyd
        lda #8
        sta mecnt
        lda #SH_MESSIE
        sta mesh
        lda lvw
        lsr @
        sta meox
        ldy #$FF
mi_l    iny
        jsr info_row                ; (keeps Y)
        sty meoy
        ldy meox
        lda (gp),y
        ldy meoy
        cmp #I_PATH
        bne mi_l
        lda meox
        jsr mul16b
        sta mex
        stx mex+1
        lda meoy
        jsr mul16b
        sta mey
        stx mey+1
mi_x    rts

; A * 16 -> A (low), X (high)
mul16b  pha
        lsr @
        lsr @
        lsr @
        lsr @
        tax
        pla
        asl @
        asl @
        asl @
        asl @
        rts

; metx, mety = the cell of her top left corner
mess_cell
        lda mex+1
        sta metx
        lda mex
        ldx #4
ml_x    lsr metx
        ror @
        dex
        bne ml_x
        sta metx
        lda mey+1
        sta mety
        lda mey
        ldx #4
ml_y    lsr mety
        ror @
        dex
        bne ml_y
        sta mety
        rts

; ---- UpdateMessie -----------------------------------------------------------
mess_upd
        lda mecnt                   ; resting?
        cmp #9
        bcs mu_s
        ldx mexd
        lda mex
        clc
        adc me_sx,x
        sta mex
        lda mex+1
        adc me_sh,x
        sta mex+1
        ldx meyd
        lda mey
        clc
        adc me_sx,x
        sta mey
        lda mey+1
        adc me_sh,x
        sta mey+1
mu_s    lda meyd                    ; the shape (one pass late, as in the original)
        asl @
        adc meyd
        adc mexd
        tax
        lda me_dir,x
        adc #SH_MESSIE
        ldx mestate
        beq mu_s1
        adc #8
mu_s1   sta mesh
        jsr mess_cell
        dec mecnt
        bne mu_r
        lda #8                      ; the next cell: the first path or seaweed cell
        sta mecnt                   ; around that isn't this one or the last one
        ldx #0
mu_x    stx mi
        ldy #0
mu_y    sty mk
        cpx #1
        bne mu_1
        cpy #1
        beq mu_n
mu_1    txa
        clc
        adc metx
        sec
        sbc #1
        sta mx
        tya
        clc
        adc mety
        sec
        sbc #1
        sta my
        cmp meoy
        bne mu_2
        lda mx
        cmp meox
        beq mu_n
mu_2    ldy my
        jsr info_row
        ldy mx
        lda (gp),y
        cmp #I_WEED
        beq mu_f
        cmp #I_PATH
        beq mu_f
mu_n    ldx mi
        ldy mk
        iny
        cpy #3
        bne mu_y
        inx
        cpx #3
        bne mu_x
        beq mu_r
mu_f    lsr @                       ; (C=1: seaweed)
        ldx mi
        stx mexd
        ldx mk
        stx meyd
        ldx metx
        stx meox
        ldx mety
        stx meoy
        bcc mu_r
        lda #130                    ; a rest
        sta mecnt
mu_r    lda mestate                 ; Keen on her back?
        bne mu_r0
        rts
mu_r0   lda cdir                    ; a shore where the stick points?
        beq mu_c
        ldx mety
        lsr @
        bcc mu_d1
        dex
mu_d1   lsr @
        bcc mu_d2
        inx
mu_d2   stx my
        ldx metx
        lsr @
        bcc mu_d3
        dex
mu_d3   lsr @
        bcc mu_d4
        inx
mu_d4   stx mx
        ldy my
        jsr info_row
        ldy mx
        lda (gp),y
        cmp #I_SHORE
        bne mu_c
        dec mestate                 ; there he gets off
        lda #30
        sta mecool
        lda mx                      ; her place + the direction in cells: kx = mex
        sec                         ; + (mx - metx) * 16
        sbc metx
        jsr mu_off
        clc
        adc mex
        sta kx+1
        txa
        adc mex+1
        sta kx+2
        lda my
        sec
        sbc mety
        jsr mu_off
        clc
        adc mey
        sta ky+1
        txa
        adc mey+1
        sta ky+2
        lda #0
        sta kx
        sta ky
mu_c    ldx #5                      ; the camera follows her: map_scroll with her
mu_c1   lda kx,x                    ; place and speed
        pha
        dex
        bpl mu_c1
        lda #0
        sta kx
        sta ky
        sta xmv
        sta ymv
        lda mex
        sta kx+1
        lda mex+1
        sta kx+2
        lda mey
        sta ky+1
        lda mey+1
        sta ky+2
        ldx mexd
        lda me_sx,x
        sta xmv+1
        ldx meyd
        lda me_sx,x
        sta ymv+1
        jsr map_scroll
        ldx #0
mu_c2   pla
        sta kx,x
        inx
        cpx #6
        bne mu_c2
        rts
        .if ky <> kx+3
        .error 'mess_upd: kx, ky apart'
        .endif

; A = -1, 0, 1 -> A (low), X (high) = that * 16
mu_off  ldx #0
        tay
        beq mo_x
        bmi mo_m
        lda #16
        rts
mo_m    dex
        lda #$F0
mo_x    rts

; ---- Keen on foot: does he touch her? ------------------------------------------
mess_board
        lda mecool
        beq mn_0
        dec mecool
        rts
mn_0    lda kx+1                    ; mex <= x <= mex + 32
        sec
        sbc mex
        tax
        lda kx+2
        sbc mex+1
        bne mn_x
        cpx #33
        bcs mn_x
        lda ky+1                    ; mey <= y <= mey + 24
        sec
        sbc mey
        tax
        lda ky+2
        sbc mey+1
        bne mn_x
        cpx #25
        bcs mn_x
        inc mestate
        lda #30
        sta mecool
        lda #S_CRYSTAL
        jsr play_snd
mn_x    rts

; ---- the teleporters: 4 tiles twice here, then there, two passes a tile ----------
tele_start                          ; A = $40 + number
        and #15
        sta tps
        lda #0
        sta tpc
; the tile for this pass
tele_pic
        lda tpc
        lsr @
        bcs tl_x
        and #7
        bne tl_1
        lda #S_TELEPORT
        jsr play_snd
        lda tpc
        lsr @
tl_1    and #3
        jsr tele_tile
        jsr mess_anim
tl_x    clc
        rts
; the next pass. C=1: Keen is there, the map goes on
tele_next
        inc tpc
        lda tpc
        cmp #32
        beq tl_end
        cmp #16
        bne tele_pic
        lda #4                      ; the idle tile, then over there
        jsr tele_tile
        ldx tps
        lda TP_DEST,x
        sta tps
        tax
        lda tpx,x                   ; camera -10, -6 (not left of or above column, row 2)
        sec
        sbc #10
        bcs tl_2
        lda #2
tl_2    jsr mtile24
        COPY24 ox3, t24
        ldx tps
        lda tpy,x
        sec
        sbc #6
        bcs tl_3
        lda #2
tl_3    jsr mtile24
        COPY24 oy3, t24
        jsr clamp_cam
        jmp tele_pic
tl_end  lda #4
        jsr tele_tile
        lda #$FF
        sta tpc
        ldx tps
        lda tpx,x
        jsr mtile24
        COPY24 kx, t24
        ldx tps
        lda tpy,x
        jsr mtile24
        COPY24 ky, t24
        sec
        rts
; tile 130 + A in the cell of teleporter tps
tele_tile
        tax
        lda lvtab+MT_TELE,x
        ldx tps
        ldy tpx,x
        sty ctx
        ldy tpy,x
        jmp msettile

; her picture: (anim & 2) / 2, then anim++
mess_anim
        lda mean
        lsr @
        and #1
        sta mefr
        inc mean
        rts

; ---- the ship: one of four remarks ------------------------------------------------
b_ship  jsr wopen
        lda #32
        ldy #6
        jsr wexp
        lda vsy
        pha
        lda RANDOM
        and #3
        tax
        lda ship_lo,x
        sta src
        lda ship_hi,x
        sta src+1
        jsr wprint
        pla
        clc
        adc #4
        sta vsy
        lda #<ship_key
        sta src
        lda #>ship_key
        sta src+1
        jsr wprint
        jsr wrelease                ; (or the button that opened it would close it)
        jsr wack
        lda #0                      ; the window goes with a full redraw
        sta winup
        lda #$FF
        sta ftx
        rts
