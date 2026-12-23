; ===========================================================================
;  map.inc - M5a: the world map (logic bank)
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEENDEMO.C WorldMap,
;  ScanWorldMap, GetPlayerPosition; KEENSCRN.C
;  ClipMapKeen, ControlMapKeen.
;
;  The info plane follows the map in RAM (MAP + lvtab+17/18): value & $7F,
;  bit 7 = blocks Keen. One map_logic call = one pass of the map loop.
;
;  This code runs from 130XE extended bank 1 (far_call1), so it has its own
;  copies of hitbox, settile and tile24; Keen lives in the zero-page obon.
; ===========================================================================
SH_MAPR1    = 32
SH_MAPD1    = 36
SH_MAPL1    = 40
SH_MAPU1    = 44
MT_DONE     = 32                ; lvtab+: tile 77, 78-81 (done marks)
MSTEP       = 4*256             ; 4 pixels per pass

; ---- :1 = :2 (24-bit) + :3 (signed 16) -----------------------------------------
.macro ADD24
        lda :2
        clc
        adc :3
        sta :1
        lda :2+1
        adc :3+1
        sta :1+1
        ldx #0
        lda :3+1
        bpl *+3
        dex
        txa
        adc :2+2
        sta :1+2
.endm

; ---- :1 = :2 - :3 (24-bit) -----------------------------------------------------
.macro SUB24
        lda :2
        sec
        sbc :3
        sta :1
        lda :2+1
        sbc :3+1
        sta :1+1
        lda :2+2
        sbc :3+2
        sta :1+2
.endm

; ---- :1 = :2 - #:3 (24-bit) ----------------------------------------------------
.macro SUB24I
        lda :2
        sec
        sbc #<(:3)
        sta :1
        lda :2+1
        sbc #>(:3)
        sta :1+1
        lda :2+2
        sbc #^(:3)
        sta :1+2
.endm
TG          = 4096

; ---- after the map is loaded: entrances, done marks, Keen, camera ----------
map_setup
        lda lvtab+17                ; info plane = map + offset
        sta infoofs
        lda lvtab+18
        sta infoofs+1
        jsr scan_map
        ldx #0                      ; done marks for completed levels
wms_d    stx mi
        lda leveldone,x
        jeq wms_dn
        lda entt,x
        jmi wms_dn                   ; no entrance on the map
        jne wms_d2
        lda entx,x                  ; one tile: 77
        sta ctx
        ldy enty,x
        jsr info_clear
        lda lvtab+MT_DONE
        ldx mi
        ldy enty,x
        jsr msettile
        jmp wms_dn
wms_d2   lda #0                      ; 2x2: 78 79 / 80 81
        sta mk
wms_d3   ldx mi
        lda mk
        and #1
        clc
        adc entx,x
        sta ctx
        lda mk
        lsr @
        clc
        adc enty,x
        sta my
        tay
        jsr info_clear
        ldx mk
        lda lvtab+MT_DONE+1,x
        ldy my
        jsr msettile
        inc mk
        lda mk
        cmp #4
        jne wms_d3
wms_dn   ldx mi
        inx
        cpx #16
        jne wms_d
        lda wsaved                  ; a new game: Keen's spot, camera -9, -3
        jne wms_s
        lda lvtab+3
        jsr mtile24
        COPY24 wkx, t24
        lda lvtab+4
        jsr mtile24
        COPY24 wky, t24
        SUB24I wox, wkx, 9*TG
        SUB24I woy, wky, 3*TG
        lda #1
        sta wsaved
wms_s    COPY24 kx, wkx
        COPY24 ky, wky
        COPY24 ox3, wox
        COPY24 oy3, woy
        lda #0
        sta manim
        sta menter
        jsr clamp_cam
        lda #SH_MAPD1
        sta shape
        sta bshape
        lda #CL_KEEN
        sta obclass
        lda #1
        sta active
        lda #C_NULL
        sta contact
        lda #0
        sta think
        jmp map_sprites

; info cell (ctx, Y) = 0
info_clear
        jsr info_row
        lda #0
        ldy ctx
        sta (gp),y
        rts

; gp = info row Y
info_row
        lda rowlo,y
        clc
        adc infoofs
        sta gp
        lda rowhi,y
        adc infoofs+1
        sta gp+1
        rts

; ScanWorldMap: the first cell of each level number (1-16), 2x2 if the cell
; to its right holds the same number
scan_map
        ldx #15
wsm_c    lda #$FF
        sta entt,x
        dex
        jpl wsm_c
        lda #0
        sta my
wsm_y    ldy my
        jsr info_row
        ldy #0
wsm_x    lda (gp),y
        and #$7F
        jeq wsm_n
        cmp #17
        jcs wsm_n
        tax
        dex
        lda entt,x
        jpl wsm_n                    ; already found
        tya
        sta entx,x
        lda my
        sta enty,x
        lda #0
        sta entt,x
        stx mk
        lda (gp),y                  ; same number in the next cell: 2x2
        and #$7F
        sta mval
        iny
        lda (gp),y
        and #$7F
        cmp mval
        jeq wsm_2
        dey
        jmp wsm_n
wsm_2    ldx mk
        lda #1
        sta entt,x                  ; (and the second cell is skipped)
wsm_n    iny
        cpy lvw
        jcc wsm_x
        inc my
        lda my
        cmp lvh
        jcc wsm_y
        rts

; clamp ox3/oy3 to the level's origin bounds (port: the original doesn't)
clamp_cam
        lda ox3+2                   ; below 2 tiles (or negative)?
        jmi wcc_xl
        jne wcc_x1
        lda ox3+1
        cmp #$20
        jcs wcc_x1
wcc_xl   lda #0
        sta ox3
        sta ox3+2
        lda #$20
        sta ox3+1
wcc_x1   lda oxmax
        cmp ox3
        lda oxmax+1
        sbc ox3+1
        lda oxmax+2
        sbc ox3+2
        jcs wcc_y
        COPY24 ox3, oxmax
wcc_y    lda oy3+2
        jmi wcc_yl
        jne wcc_y1
        lda oy3+1
        cmp #$20
        jcs wcc_y1
wcc_yl   lda #0
        sta oy3
        sta oy3+2
        lda #$20
        sta oy3+1
wcc_y1   lda oymax
        cmp oy3
        lda oymax+1
        sbc oy3+1
        lda oymax+2
        sbc oy3+2
        jcs wcc_x
        COPY24 oy3, oymax
wcc_x    rts

; ---- one pass of the map loop -----------------------------------------------
map_logic
        lda inttime
        clc
        adc #TICS
        sta inttime
        jcc wml_0
        inc inttime+1
wml_0    lda #0
        sta menter
        sta mlev
        lda shape                   ; hitbox from the base shape
        sta bshape
        jsr mhitbox
        lda btn1                    ; a button: the level (or other) under Keen
        ora btn2
        jeq wml_mv
        TILEOF kl
        sta mtl
        TILEOF kr
        sta mtr
        TILEOF kt
        sta mtt
        TILEOF kb
        sta mtb
        lda mtl
        sta mx
wmx_l    lda mtt
        sta my
wmy_l    ldy my
        jsr info_row
        ldy mx
        lda (gp),y
        jeq wmy_n
        and #$7F                    ; (bit 7: a gate)
        cmp #$7F                    ; Keen's spawn point (255)
        jne wmy_s
        lda #0
wmy_s    sta mlev
wmy_n    lda my
        cmp mtb
        inc my
        jcc wmy_l
        lda mx
        cmp mtr
        inc mx
        jcc wmx_l
wml_mv   lda #0                      ; move: 4 pixels per pass
        sta xmv
        sta xmv+1
        sta ymv
        sta ymv+1
        lda cdir
        lsr @
        jcc wml_d
        lda #<-MSTEP
        sta ymv
        lda #>-MSTEP
        sta ymv+1
        lda #SH_MAPU1
        sta shape
        jne wml_h
wml_d    lsr @
        jcc wml_h0
        lda #<MSTEP
        sta ymv
        lda #>MSTEP
        sta ymv+1
        lda #SH_MAPD1
        sta shape
        jne wml_h
wml_h0   lda cdir                    ; no vertical part: left / right shapes
        and #8
        jeq wml_h1
        lda #SH_MAPR1
        sta shape
        jne wml_h
wml_h1   lda cdir
        and #4
        jeq wml_h
        lda #SH_MAPL1
        sta shape
wml_h    lda cdir
        and #8
        jeq wml_h2
        lda #<MSTEP
        sta xmv
        lda #>MSTEP
        sta xmv+1
wml_h2   lda cdir
        and #4
        jeq wml_h3
        lda #<-MSTEP
        sta xmv
        lda #>-MSTEP
        sta xmv+1
wml_h3   lda #0
        sta manim
        lda xmv
        ora xmv+1
        ora ymv
        ora ymv+1
        jeq wml_c
        lda inttime                 ; moving: anim = (inttime >> 4) & 3
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
        sta manim
wml_c    ldx #3                      ; (the move before clipping: for the sound)
wml_cs   lda xmv,x
        sta wmsv,x
        dex
        bpl wml_cs
        jsr clip_map
        lda wmsv                    ; moving, every 32 ticks: walk or bump
        ora wmsv+1
        ora wmsv+2
        ora wmsv+3
        beq wml_cn
        lda inttime
        and #$18
        bne wml_cn
        ldx #3
        ldy #S_WLDWALK
wml_cb   lda xmv,x
        cmp wmsv,x
        beq wml_cc
        ldy #S_WLDBLOCK
wml_cc   dex
        bpl wml_cb
        tya
        jsr play_snd
wml_cn   ADD24S kx, xmv
        ADD24S ky, ymv
        jsr map_scroll
        lda mlev                    ; a level (CheckMapKeenTiles: nothing in Episode 2)
        jeq wml_out
        sta menter
wml_out
map_sprites
        TILEOF ox3
        sta oxt
        TILEOF oy3
        sta oyt
        lda #1
        sta nspr
        lda kx+1
        sta spx_lo
        lda kx+2
        sta spx_hi
        lda ky+1
        sta spy_lo
        lda ky+2
        sta spy_hi
        lda shape
        clc
        adc manim
        sta sps
        rts

; ---- ClipMapKeen: blocks on walls and on info cells with bit 7 -------------
; C=1 if the cell (A = x, Y = y) blocks, wall bit mask in mwall
map_blocks
        sta mbx
        sty mby
        jsr info_row
        ldy mbx
        lda (gp),y
        jmi wmb_y
        ldy mby
        lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        ldy mbx
        lda (gp),y
        tax
        lda tflag,x
        and mwall
        jeq wmb_n
wmb_y    sec
        rts
wmb_n    clc
        rts

clip_map
        lda ymv+1                   ; moving down?
        jmi wcm_up
        ora ymv
        jeq wcm_x
        ADD24 nb, kb, ymv
        TILEOF kb
        sta mt0
        TILEOF nb
        cmp mt0
        jeq wcm_x
        sta mtb
        TILEOF kl
        sta mx
        TILEOF kr
        sta mtr
wcm_d1   lda #FL_NORTH
        sta mwall
        lda mx
        ldy mtb
        jsr map_blocks
        jcc wcm_d2
        lda nb+1                    ; extra = (bottom + 1) % TILEGLOBAL
        and #$0F
        sta mt1
        lda nb
        clc
        adc #1
        sta mt0
        lda mt1
        adc #0
        and #$0F
        sta mt1
        lda ymv
        sec
        sbc mt0
        sta ymv
        lda ymv+1
        sbc mt1
        sta ymv+1
        jmp wcm_x
wcm_d2   lda mx
        cmp mtr
        inc mx
        jcc wcm_d1
        jmp wcm_x
wcm_up   ADD24 nb, kt, ymv           ; moving up (nb = new top)
        TILEOF kt
        sta mt0
        TILEOF nb
        cmp mt0
        jeq wcm_x
        sta mtt
        TILEOF kl
        sta mx
        TILEOF kr
        sta mtr
wcm_u1   lda #FL_SOUTH
        sta mwall
        lda mx
        ldy mtt
        jsr map_blocks
        jcc wcm_u2
        lda #0                      ; extra = TILEGLOBAL - top % TILEGLOBAL
        sec
        sbc nb
        sta mt0
        lda nb+1
        and #$0F
        sta mt1
        lda #$10
        sbc mt1
        sta mt1
        lda ymv
        clc
        adc mt0
        sta ymv
        lda ymv+1
        adc mt1
        sta ymv+1
        jmp wcm_x
wcm_u2   lda mx
        cmp mtr
        inc mx
        jcc wcm_u1
wcm_x    ADD24 nt, kt, ymv           ; rows after the vertical move
        ADD24 nb, kb, ymv
        TILEOF nt
        sta mtt
        TILEOF nb
        sta mtb
        lda xmv+1                   ; moving right?
        jmi wcm_lf
        ora xmv
        jeq wcm_rx
        ADD24 nb, kr, xmv           ; nb = new right
        TILEOF kr
        sta mt0
        TILEOF nb
        cmp mt0
        jeq wcm_rx
        sta mtr
        lda mtt
        sta my
wcm_r1   lda #FL_WEST
        sta mwall
        lda mtr
        ldy my
        jsr map_blocks
        jcc wcm_r2
        lda nb+1                    ; extra = (right + 1) % TILEGLOBAL
        and #$0F
        sta mt1
        lda nb
        clc
        adc #1
        sta mt0
        lda mt1
        adc #0
        and #$0F
        sta mt1
        lda xmv
        sec
        sbc mt0
        sta xmv
        lda xmv+1
        sbc mt1
        sta xmv+1
wcm_rx   rts
wcm_r2   lda my
        cmp mtb
        inc my
        jcc wcm_r1
        rts
wcm_lf   ADD24 nb, kl, xmv           ; moving left (nb = new left)
        TILEOF kl
        sta mt0
        TILEOF nb
        cmp mt0
        jeq wcm_lx
        sta mtl
        lda mtt
        sta my
wcm_l1   lda #FL_EAST
        sta mwall
        lda mtl
        ldy my
        jsr map_blocks
        jcc wcm_l2
        lda #0                      ; extra = TILEGLOBAL - left % TILEGLOBAL
        sec
        sbc nb
        sta mt0
        lda nb+1
        and #$0F
        sta mt1
        lda #$10
        sbc mt1
        sta mt1
        lda xmv
        clc
        adc mt0
        sta xmv
        lda xmv+1
        adc mt1
        sta xmv+1
wcm_lx   rts
wcm_l2   lda my
        cmp mtb
        inc my
        jcc wcm_l1
        rts

; ---- scroll: follow Keen past 11/9 tiles across, 7/3 down -------------------
map_scroll
        lda xmv+1
        jmi wmsc_l
        ora xmv
        jeq wmsc_y
        SUB24 mdd, kx, ox3          ; x - originx > 11 tiles?
        lda #<(11*TG)
        cmp mdd
        lda #>(11*TG)
        sbc mdd+1
        lda #^(11*TG)
        sbc mdd+2
        jcs wmsc_y
        ADD24S ox3, xmv
        lda oxmax                   ; clamp to originxmax
        cmp ox3
        lda oxmax+1
        sbc ox3+1
        lda oxmax+2
        sbc ox3+2
        jcs wmsc_y
        COPY24 ox3, oxmax
        jmp wmsc_y
wmsc_l   SUB24 mdd, kx, ox3          ; x - originx < 9 tiles?
        lda mdd
        cmp #<(9*TG)
        lda mdd+1
        sbc #>(9*TG)
        lda mdd+2
        sbc #^(9*TG)
        jcs wmsc_y
        ADD24S ox3, xmv
        lda ox3+2                   ; clamp to originxmin (2 tiles)
        jmi wmsc_lm
        jne wmsc_y
        lda ox3+1
        cmp #$20
        jcs wmsc_y
wmsc_lm  lda #0
        sta ox3
        sta ox3+2
        lda #$20
        sta ox3+1
wmsc_y   lda ymv+1
        jmi wmsc_u
        ora ymv
        jeq wmsc_x
        SUB24 mdd, ky, oy3          ; y - originy > 7 tiles?
        lda #<(7*TG)
        cmp mdd
        lda #>(7*TG)
        sbc mdd+1
        lda #^(7*TG)
        sbc mdd+2
        jcs wmsc_x
        ADD24S oy3, ymv
        lda oymax
        cmp oy3
        lda oymax+1
        sbc oy3+1
        lda oymax+2
        sbc oy3+2
        jcs wmsc_x
        COPY24 oy3, oymax
wmsc_x   rts
wmsc_u   SUB24 mdd, ky, oy3          ; y - originy < 3 tiles?
        lda mdd
        cmp #<(3*TG)
        lda mdd+1
        sbc #>(3*TG)
        lda mdd+2
        sbc #^(3*TG)
        jcs wmsc_x
        ADD24S oy3, ymv
        lda oy3+2
        jmi wmsc_um
        jne wmsc_x
        lda oy3+1
        cmp #$20
        jcs wmsc_x
wmsc_um  lda #0
        sta oy3
        sta oy3+2
        lda #$20
        sta oy3+1
        rts

; ---- bank 1 copies of the bank 0 helpers ------------------------------------
mhitbox ldx shape
        lda kx
        clc
        adc mhb_xl_lo-32,x
        sta kl
        lda kx+1
        adc mhb_xl_hi-32,x
        sta kl+1
        lda kx+2
        adc #0
        sta kl+2
        lda kx
        clc
        adc mhb_xh_lo-32,x
        sta kr
        lda kx+1
        adc mhb_xh_hi-32,x
        sta kr+1
        lda kx+2
        adc #0
        sta kr+2
        lda ky
        clc
        adc mhb_yl_lo-32,x
        sta kt
        lda ky+1
        adc mhb_yl_hi-32,x
        sta kt+1
        lda ky+2
        adc #0
        sta kt+2
        lda ky
        clc
        adc mhb_yh_lo-32,x
        sta kb
        lda ky+1
        adc mhb_yh_hi-32,x
        sta kb+1
        lda ky+2
        adc #0
        sta kb+2
        rts

; map cell (ctx, Y) = tile index A, remembered for redrawing
msettile
        pha
        lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        tya
        ldx ndirty
        cpx #MAXDIRTY
        jcs wmst_1
        sta dq_y,x
        lda ctx
        sta dq_x,x
        inc ndirty
wmst_1   pla
        ldy ctx
        sta (gp),y
        rts

; t24 = A tiles in global units
mtile24 pha
        asl @
        asl @
        asl @
        asl @
        sta t24+1
        pla
        lsr @
        lsr @
        lsr @
        lsr @
        sta t24+2
        lda #0
        sta t24
        rts

; ---- ShowMessage's texts (KEEN2ACT.C, v1.31) -> MSGBUF, for the level in `level`
MSGBUF  = $BF00
get_msg ldx #0
wgm_f   lda msg_lv,x
        bmi wgm_none
        cmp level
        beq wgm_got
        inx
        bne wgm_f
wgm_none
        lda #0
        sta MSGBUF
        rts
wgm_got lda msg_lo,x
        sta gp
        lda msg_hi,x
        sta gp+1
        ldy #0
wgm_c   lda (gp),y
        sta MSGBUF,y
        beq wgm_x
        iny
        bne wgm_c
wgm_x   rts

        .ifdef TESTKEYS
; the I key's window: dgt_t -> MSGBUF, bytes from $80 = a value in hex
dg_text TILEOF kx
        sta dg_kx
        TILEOF ky
        sta dg_ky
        tay
        jsr info_row
        ldy dg_kx
        lda (gp),y                  ; the cell under Keen
        sta dg_kc
        ldy #57
        jsr info_row
        lda gp
        sta dg_row
        lda gp+1
        sta dg_row+1
        ldy #31
        lda (gp),y                  ; the first gate
        sta dg_gate
        lda PORTB
        sta dg_pb
        ldx #0
        ldy #0
dgt_l   lda dgt_t,x
        inx
        stx dg_i
        cmp #0
        beq dgt_x
        bpl dgt_ch
        and #$7F
        tax
        lda dgt_lo,x
        sta gp
        lda dgt_hi,x
        sta gp+1
        sty dg_o
        ldy #0
        lda (gp),y
        ldy dg_o
        pha
        lsr @
        lsr @
        lsr @
        lsr @
        jsr dgt_h
        pla
        and #15
        jsr dgt_h
        jmp dgt_n
dgt_ch  sta MSGBUF,y
        iny
dgt_n   ldx dg_i
        jmp dgt_l
dgt_x   sta MSGBUF,y
        rts
dgt_h   tax
        lda dgt_d,x
        sta MSGBUF,y
        iny
        rts
dgt_d   dta c'0123456789ABCDEF'
dgt_t   dta c'MAP CHECK  WANT ',$81,$80,10
        dta c'VIDEO ',$83,$82,c' ',$89,$88,10
        dta c'RAM ',$85,$84,c' ',$87,$86,c' ',$8B,$8A,10
        dta c'GATE ',$8C,c'  ROW ',$8E,$8D,10
        dta c'KEEN X',$8F,c' Y',$90,c' = ',$91,10
        dta c'OPENS ',$92,c'  DONE ',$93,$94,$95,10
        dta c'FIXED ',$97,c' ',$9D,c' ',$98,10
        dta c'CART ',$99,c'  4K ',$9A,10
        dta c'PORT ',$9B,c'  XRAM ',$9C,0
dgt_lo  dta <(lvtab+40),<(lvtab+41),<dgw,<(dgw+1),<(dgw+2),<(dgw+3),<(dgw+4),<(dgw+5),<(dgw+6),<(dgw+7),<(dgw+8),<(dgw+9)
        dta <dg_gate,<dg_row,<(dg_row+1),<dg_kx,<dg_ky,<dg_kc,<menter,<leveldone,<(leveldone+1),<(leveldone+2),<(leveldone+3)
        dta <cfix,<lbad,<sdev,<mb4k,<dg_pb,<ncache,<rfix
dgt_hi  dta >(lvtab+40),>(lvtab+41),>dgw,>(dgw+1),>(dgw+2),>(dgw+3),>(dgw+4),>(dgw+5),>(dgw+6),>(dgw+7),>(dgw+8),>(dgw+9)
        dta >dg_gate,>dg_row,>(dg_row+1),>dg_kx,>dg_ky,>dg_kc,>menter,>leveldone,>(leveldone+1),>(leveldone+2),>(leveldone+3)
        dta >cfix,>lbad,>sdev,>mb4k,>dg_pb,>ncache,>rfix
dg_kx   dta 0
dg_ky   dta 0
dg_kc   dta 0
dg_gate dta 0
dg_row  dta a(0)
dg_pb   dta 0
dg_i    dta 0
dg_o    dta 0
        .endif
msg_lv  dta 7, 9, $FF
msg_lo  dta <msg_8, <msg_10
msg_hi  dta >msg_8, >msg_10
msg_8
        dta c'The Elder Vorticon    ',10
        dta c'in the stasis field   ',10
        dta c'says:                 ',10
        dta c'The wise Vorticon     ',10
        dta c'never jumps in the    ',10
        dta c'dark.  In fact, even  ',10
        dta c'unwise Vorticons will ',10
        dta c'not jump in darkness. ',10
        dta 0
msg_10
        dta c'The Vorticon Elder    ',10
        dta c'says through the      ',10
        dta c'stasis field:         ',10
        dta c'The Grand Intellect   ',10
        dta c'is not from Vorticon  ',10
        dta c'VI--he is from the    ',10
        dta c'planet Earth. His evil',10
        dta c'Mind-Belts control    ',10
        dta c'their minds.  They are',10
        dta c'not evil. Please do   ',10
        dta c'not shoot them, human.',10
        dta 0

        icl '../build/maphb.inc'

; ---- window texts, copied to MSGBUF by get_text (wtext in the main program)
get_text
        ldx wtid
        lda txt_lo,x
        sta gp
        lda txt_hi,x
        sta gp+1
        ldy #0
wgt_c   lda (gp),y
        sta MSGBUF,y
        beq wgt_x
        iny
        bne wgt_c
wgt_x   rts
txt_lo  dta <wtx_21, <wtx_1, <wtx_2, <wtx_3, <wtx_4, <wtx_5, <wtx_6, <wtx_7, <wtx_8, <wtx_9, <wtx_10, <wtx_11, <wtx_12, <wtx_13, <wtx_14, <wtx_15, <wtx_16, <wtx_17, <wtx_18, <wtx_19, <wtx_20, <wtx_21, <wtx_22, <wtx_23, <wtx_24, <wtx_25, <wtx_26, <wtx_27, <wtx_28, <wtx_29, <wtx_30, <wtx_31, <wtx_32, <wtx_33, <wtx_34, <wtx_35, <wtx_36, <wtx_37
txt_hi  dta >wtx_21, >wtx_1, >wtx_2, >wtx_3, >wtx_4, >wtx_5, >wtx_6, >wtx_7, >wtx_8, >wtx_9, >wtx_10, >wtx_11, >wtx_12, >wtx_13, >wtx_14, >wtx_15, >wtx_16, >wtx_17, >wtx_18, >wtx_19, >wtx_20, >wtx_21, >wtx_22, >wtx_23, >wtx_24, >wtx_25, >wtx_26, >wtx_27, >wtx_28, >wtx_29, >wtx_30, >wtx_31, >wtx_32, >wtx_33, >wtx_34, >wtx_35, >wtx_36, >wtx_37
wtx_1   dta c'   New Game',10,c'   Continue Game',10,c'   Story',10, c'   About ID...',10,c'   High Scores',10,c'   Controls',10,10, c'Use the joystick',0
wtx_2   dta c'1 Fire jump, Space pogo',10,c'2 Joystick only',10, c'3 Joy2B+ buttons',10,10,c'Which one? 1-3:',0
wtx_3   dta c'Disk error! Put a',10,c'formatted disk in',10,c'drive 1. Press a key:',0
wtx_34  dta c'Cartridge error! This',10,c'cartridge can''t be',10,c'written. Press a key:',0
wtx_35  dta c'Quit to the title',10,c'screen? (Y/N):',0
wtx_36  dta c'Oops.',0
wtx_37  dta c'This level could not',10,c'be read correctly.',10,c'Press a key:',0
wtx_4   dta c'You can SAVE the game',10,c'ONLY on the World Map!',10,c'    press a key:',0
wtx_5   dta c'Which game position',10,c'do you want to save?',10,c'    1-9 or ESC:',0
wtx_6   dta c'That game position',10,c'already exists!',10,c'Overwrite it?:',0
wtx_7   dta c'You can continue this game',10,c'from the Main Menu next time',10,c'you play. Press a key:',0
wtx_8   dta c'  Continue Which Game?',10,c'       1-9 or ESC:',0
wtx_9   dta c'  That game hasn''t',10,c'  been saved yet!:',0
wtx_10   dta c'   Keens Left',0
wtx_11   dta c'You saved ',0
wtx_12   dta c'no cities!',0
wtx_13   dta c' cities!',0
wtx_14   dta c'    SCORE     EXTRA KEEN AT ',10,0
wtx_15   dta c'    KEENS            PISTOL ',10,0
wtx_16   dta c'   TARGETS SAVED      KEYS  ',10,0
wtx_17   dta c' city!',0
wtx_18   dta c'     PLEASE PRESS A KEY     ',0
wtx_19   dta c'Press RETURN:',0
wtx_20  dta c'We are a group of Software Artists',10,c'whose goal is to bring commercial',10
        dta c'quality software to the public',10,c'at shareware prices.',10,10
        dta c'Our effort is only possible with',10,c'your support. Without it, we cannot',10
        dta c'continue to make this fine',10,c'software so affordable.',10,10,0
wtx_33  dta c'Thank you in advance for your',10,c'contribution to the future of the',10
        dta c'growing shareware market.',0
wtx_21  dta c'       ESC to Exit / ',$0F,c' ',$13,c' to Read      ',0
wtx_22  dta c'         SCORE:',0
wtx_23  dta c'       CONGRATULATIONS!',10,c'     You got ',0
wtx_24  dta c'first',0
wtx_25  dta c'first',0
wtx_26  dta c'second',0
wtx_27  dta c'third',0
wtx_28  dta c'fourth',0
wtx_29  dta c'fifth',0
wtx_30  dta c'sixth',0
wtx_31  dta c'last',0
wtx_32  dta c' place!',10,10,10,c'Enter your name:',0
wmsv    dta 0,0,0,0                 ; xmv, ymv before ClipMapKeen
        icl 'hiscore.inc'
