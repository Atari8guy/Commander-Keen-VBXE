; ===========================================================================
;  map.inc - level 0, the map: Keen there, the flags of finished levels, the city
;  that comes and goes (ck_map.c, ck4_map.c, ck4_obj1.c; Omnispeak, GPL v2 or later,
;  and where it differs, KEEN4E.EXE). Part of this level's code: see levels.inc
;
;  Keen: user1 = the way he looks (0 north, 1 north-east ... 7 north-west), user2 = step,
;  user3 = how long he still has to go on, into the water or out of it
; ===========================================================================

; ---- CK_SpawnMapKeen: HDR+6, HDR+7 = where he starts, mapx, mapy = where he was ---------
mapstart
        ldx #0
        stx posy
        stx dir
        stx diry
        stx user3
        stx user3+1
        lda HDR+7
        sta posy+1
        lda mapx
        ora mapx+1
        beq ma_1
        mwa mapx posx
        mwa mapy posy
ma_1    lda foot
        bne ma_f
        lda #6
        sta user1
        lda #3
        sta user2
        lda #MS_STAND
        sta chunk
        lda #A_MSTART               ; CK_SetAction: once without, once with walls
        sta act
        jsr nextzero
        dec clipd
        jsr phys
        inc clipd
        jmp phys
ma_f    stx foot                    ; by foot: to the pyramid of the forbidden, or back
        stx clipd
        lda #3
        sta zlay
        lda posx+1
        cmp #$14
        bcs ma_2
        mwa #280 user1
        lda #$1E
        ldx #$37
        bne ma_3
ma_2    lda #140
        sta user1
        lda #$10
        ldx #$2F
ma_3    stx t2
        ldx posx
        ldy posx+1
        jsr ma_q
        sta velx
        lda t2
        ldx posy
        ldy posy+1
        jsr ma_q
        sta vely
        lda #A_MFOOT0
        sta act
        jsr setchunk
        jsr nextzero
        jmp phys
; (A * 256 - Y:X) / user1 + 1, user1 = 140 or 280
ma_q    sta t1+1
        stx t0
        sty t0+1
        lda #0
        sec
        sbc t0
        sta t1
        lda t1+1
        sbc t0+1
        sta t1+1
        sta t0
        bpl ma_4
        NEGW t1
ma_4    ldx #0
ma_5    lda t1
        cmp #140
        lda t1+1
        sbc #0
        bcc ma_6
        sta t1+1
        lda t1
        sbc #140
        sta t1
        inx
        bne ma_5
ma_6    txa
        ldy user1+1
        beq ma_7
        lsr @
ma_7    bit t0
        bpl ma_8
        eor #$FF
        clc
        adc #1
ma_8    clc
        adc #1
        rts

; ---- after spawn: the city; CK_MapLevelMarkAsDone ------------------------------------
mapspawn
        lda #0
        sta mir
        jsr newobj
        lda #MIR_X
        sta o_x0,x
        lda #MIR_Y
        sta o_x0+2*NUMOBJ,x
        lda #2
        sta o_on,x
        lda #A_MIR0
        sta o_act,x
        lda #0
        sta spi
mp_1    ldx spi
        cpx HDR+28
        bcs mp_x
        ldy inf_lo,x
        beq mp_n
        cpy #18
        bcs mp_n
        lda done,y
        beq mp_n
        lda inf_hi,x
        cmp #$D0
        beq mp_d
        cmp #$F0
        beq mp_f
mp_n    inc spi
        bne mp_1
mp_x    rts
mp_d    lda #0                      ; what was in the way goes
        sta chl
        sta chh
        ldy inf_y,x
        lda inf_x,x
        tax
        jsr change
        jmp mp_n
mp_f    cpy last
        beq mp_t
        jsr rnd                     ; a flag
        lsr @
        lsr @
        lsr @
        lsr @
        sta t2
        jsr mp_o
        lda t2
        sta o_tim,x
        lda inf_x,y                 ; $60 to the right, $1E0 up
        sta o_x0+NUMOBJ,x
        lda #$60
        sta o_x0,x
        lda inf_y,y
        sbc #1                      ; (C=0)
        sta o_x0+3*NUMOBJ,x
        lda #$20
        sta o_x0+2*NUMOBJ,x
        lda #A_FLAG0
        jsr osetact
        jmp mp_n
mp_t    jsr mp_o                    ; he throws the one of the level he comes from
        lda inf_x,y
        sta fl_tx+1
        lda #$60
        sta fl_tx
        lda inf_y,y
        sbc #2                      ; (C=0)
        sta fl_ty+1
        lda #$A0
        sta fl_ty
        lda mapx
        sta fl_sx
        sta o_x0,x
        ldy mapx+1
        dey
        sty fl_sx+1
        tya
        sta o_x0+NUMOBJ,x
        lda mapy
        sta fl_sy
        sta o_x0+2*NUMOBJ,x
        ldy mapy+1
        dey
        sty fl_sy+1
        tya
        sta o_x0+3*NUMOBJ,x
        lda #2
        sta o_on,x
        lda #A_FLIP0
        jsr osetact
        jmp mp_n
mp_o    jsr newobj                  ; (C=0)
        lda #0
        sta o_clip,x
        sta o_diry,x
        lda #3
        sta o_zlay,x
        ldy spi
        rts

; ---- the flag in the air: 30 points, one for 2 tics ----------------------------------
t_fthrown
        lda #A_FLIPA0
        sta act
        lda #0                      ; (it stops the sound there is)
        sta curpri
        SND FLIP
        rts
t_ffall lda user3
        clc
        adc tt
        cmp #58
        bcc ff_1
        lda #58
ff_1    sta user3
        lsr @
        sta ffi
        sbw fl_tx fl_sx t1
        lda ffi
        cmp #24
        bcc ff_2
        lda #24
ff_2    ldx #24
        jsr muldiv
        adw fl_sx t1 posx
        sbw fl_ty fl_sy t1
        lda ffi
        ldx #30
        jsr muldiv
        adw fl_sy t1 posy
        ldx ffi
        lda #0
        sta t1+1
        lda ff_up,x
        .rept 4
        asl @
        rol t1+1
        .endr
        sta t1
        sbw posy t1
        lda #1
        sta vis
        rts
ff_up   dta 0,3,6,9,12,15,18,21,24,27
        dta 30,31,32,33,34,35,34,33,32,31
        dta 27,24,21,18,15,12,9,6,3,0
t_fland mwa fl_tx posx
        adw fl_ty #$80 posy
        SND FLAG
        rts
; t1 = t1 * A / X, towards 0
muldiv  sta mdn
        stx mdv
        lda t1+1
        sta mds
        bpl md_1
        NEGW t1
md_1    lda #0
        sta mdp
        sta mdp+1
        sta mdp+2
        ldx mdn
        beq md_3
md_2    clc
        lda mdp
        adc t1
        sta mdp
        lda mdp+1
        adc t1+1
        sta mdp+1
        bcc *+5
        inc mdp+2
        dex
        bne md_2
md_3    ldx #24
        lda #0
md_4    asl mdp
        rol mdp+1
        rol mdp+2
        rol @
        cmp mdv
        bcc md_5
        sbc mdv
        inc mdp
md_5    dex
        bne md_4
        mwa mdp t1
        bit mds
        bpl md_6
        NEGW t1
md_6    rts
mdn     dta 0
mdv     dta 0
mds     dta 0
mdp     dta 0,0,0
ffi     dta 0
fl_sx   dta a(0)
fl_sy   dta a(0)
fl_tx   dta a(0)
fl_ty   dta a(0)

; ---- the city in the desert: its tiles are at the bottom of the map --------------------
t_mirage
        lda act
        cmp #A_MIR0B
        bne mi_g
        lda kx2+NUMOBJ              ; it stays while he is there
        cmp #MIR_X
        bcc mi_g
        lda #MIR_X+5
        cmp kx1+NUMOBJ
        bcc mi_g
        lda OBJ+11*NUMOBJ
        cmp #MIR_Y
        bcc mi_g
        lda #MIR_Y+4
        cmp ky2+NUMOBJ
        bcc mi_g
        lda #A_MIR7
        sta act
        rts
mi_g    lda act
        sec
        sbc #A_MIR0
        tax
        lda mi_col,x
        sta mir
        lda #3
        sta miy
mi_r    lda #5
        sta mix
mi_c    lda mir
        clc
        adc mix
        tax
        lda miy
        clc
        adc #60
        tay
        jsr fgat                    ; (what switches banks can't be here)
        sty chl
        lda ptop+1
        and #1
        sta chh
        lda miy
        clc
        adc #MIR_Y
        tay
        lda mix
        clc
        adc #MIR_X
        tax
        jsr change
        dec mix
        bpl mi_c
        dec miy
        bpl mi_r
        rts

; ---- Keen ----------------------------------------------------------------------------
; A = the way of the stick: 0 north ... 7 north-west, 8 none
compass lda ydir
        asl @
        sec                         ; (ydir * 3 + xdir + 4)
        adc ydir
        clc
        adc xdir
        clc
        adc #3
        tax
        lda ma_dir,x
        cmp #8
        rts
ma_dir  dta 7,0,1,6,8,2,5,4,3

t_mstill
        jsr compass
        beq me_0
        lda #A_MWALK
        sta act
        lda #0
        sta user2
        jsr t_mwalk
me_0    lda jmpp
        ora pogp
        ora shtp
        jeq me_x
; CK_ScanForLevelEntry: the last one in his tiles, like the program
enter   ldx #0
        stx mto
me_1    cpx HDR+28
        bcs me_3
        lda inf_hi,x
        cmp #$C0
        bne me_2
        ldy inf_lo,x
        cpy #9                      ; (only there when the city is)
        beq me_2
        lda done,y
        bne me_2
        lda inf_x,x
        cmp x1+1
        bcc me_2
        lda x2+1
        cmp inf_x,x
        bcc me_2
        lda inf_y,x
        cmp y1+1
        bcc me_2
        lda y2+1
        cmp inf_y,x
        bcc me_2
        sty mto
me_2    inx
        bne me_1
me_3    lda mir
        cmp #26
        bne me_4
        lda done+9
        bne me_4
        lda #MIR_X+3
        cmp x1+1
        bcc me_4
        lda x2+1
        cmp #MIR_X+2
        bcc me_4
        lda #MIR_Y+3
        cmp y1+1
        bcc me_4
        lda y2+1
        cmp #MIR_Y+3
        bcc me_4
        lda #9
        sta mto
me_4    lda mto
        beq me_x
        sta goto_lv
        mwa posx mapx
        mwa posy mapy
        lda #1
        sta leave
        SND ENTER
me_x    rts
mto     dta 0

t_mwalk lda user3
        beq mw_1
        sec
        sbc #4
        bcs mw_0
        lda #0
mw_0    sta user3
        jmp mw_3
mw_1    lda xdir
        sta dir
        lda ydir
        sta diry
        jsr me_0
        jsr compass
        bne mw_2
        lda #A_MSTART
        sta act
        ldx user1
        lda ms_walk,x
        clc
        adc #2
        sta chunk
        rts
mw_2    sta user1
mw_3    inc user2
        lda user2
        and #3
        sta user2
        tay
        ldx user1
        lda ms_walk,x
        clc
        adc mw_f,y
        sta chunk
        tya                         ; WALK0, WALK1 with 1, 3
        lsr @
        bcc *+5
        jsr play
        rts
mw_f    dta 1,2,0,2

t_mswim lda user3
        beq mv_1
        sec
        sbc #6
        bcs mv_0
        lda #0
mv_0    sta user3
        jmp mv_2
mv_1    lda xdir
        sta dir
        lda ydir
        sta diry
        jsr compass
        beq mv_2
        sta user1
mv_2    ldx user1
        lda ms_swim,x
        clc
        adc user2
        sta chunk
        lda user2
        eor #1
        sta user2
        lda #SN_SWIMLO
        sec
        sbc user2
        jmp play

t_mfoot jsr nextzero                ; (set, not added: it may be called twice in an update)
        sec
        lda user1
        sbc tt
        sta user1
        lda user1+1
        sbc #0
        sta user1+1
        lda tt
        sta cnt
        lda user1+1
        bmi mf_1
        ora user1
        bne mf_2
mf_1    lda tt                      ; there: only so far
        clc
        adc user1
        sta cnt
        ldx #0
        stx user3
        stx dir
        stx diry
        stx user1+1
        inx
        stx zlay
        stx clipd
        lda #6
        sta user1
        lda #3
        sta user2
        lda #A_MSTART
        sta act
        lda #MS_STAND
        sta chunk
mf_2    lda velx
        ADDS nx
        lda vely
        ADDS ny
        dec cnt
        bne mf_2
        rts

; CK4_MapMiscFlagsCheck: the banks where he goes into the water or out of it
water   lda user3
        jne wa_x
        sbw y2 y1 t1
        lsr t1+1
        ror t1
        adw t1 y1
        ldy t1+1
        ldx xm+1
        jsr fgat
        lda (pmisc),y
        sec
        sbc #11
        cmp #4
        bcs wa_x
        tax
        lda wetsuit
        bne wa_1
        sta dir                     ; he can't swim: back
        sta diry
        ldx #M_SWIM
        stx msgq
        SND NEEDCARD
        lda #0
        sec
        sbc deltax
        sta nx
        lda #0
        sbc deltax+1
        sta nx+1
        sec
        lda #0
        sbc deltay
        sta ny
        lda #0
        sbc deltay+1
        sta ny+1
        jmp phys
wa_1    lda wa_dir,x
        ldy act
        cpy #A_MSWIM
        bne wa_2
        eor #4                      ; out of it
wa_2    sta user1
        tax
        lda wa_dx,x
        sta dir
        lda wa_dx+1,x
        sta diry
        lda #0
        sta user2
        lda #18
        sta user3
        lda #A_MWALK
        cpy #A_MSWIM
        beq wa_3
        lda #A_MSWIM
wa_3    jmp setact2
wa_x    rts
wa_dir  dta 4,6,0,2
wa_dx   dta 0,255,1,0,0,1,255,0     ; for 0, 2, 4, 6
