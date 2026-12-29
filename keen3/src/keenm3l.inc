; ===========================================================================
;  keenm3l.inc - M3 game logic (bank code): points, death, exit, tile checks,
;  doors. From KEENACTS.C / KEENMAIN.C.
; ===========================================================================
; ---- GivePoints(A = index into the points table) -------------------------
; score is 32-bit binary; an extra Keen every 20000 (score - lastextra >= 20000
; with points of at most 10000 is the same as reaching the next multiple)
give_points
        tax
        lda score
        clc
        adc ptslo,x
        sta score
        lda score+1
        adc ptshi,x
        sta score+1
        lda score+2
        adc #0
        sta score+2
        lda score+3
        adc #0
        sta score+3
        lda score                   ; score >= next extra Keen?
        cmp nextex
        lda score+1
        sbc nextex+1
        lda score+2
        sbc nextex+2
        lda score+3
        sbc nextex+3
        bcc gp_x
        lda nextex
        clc
        adc #<20000
        sta nextex
        lda nextex+1
        adc #>20000
        sta nextex+1
        lda nextex+2
        adc #0
        sta nextex+2
        lda nextex+3
        adc #0
        sta nextex+3
        inc lives
        lda #S_EXTRAMAN
        jsr play_snd
gp_x    rts

; 500, 100, 200, 1000, 5000 (items 6-10), 10000 (ship part)
ptslo   dta <500,<100,<200,<1000,<5000,<10000
ptshi   dta >500,>100,>200,>1000,>5000,>10000
PTS_PART = 5

; ---- RndT ---------------------------------------------------------------------
        icl 'rndtab.inc'

rnd     inc rndi
        ldx rndi
        lda rndtab,x
        rts

; ---- HurtKeen / KillKeen ---------------------------------------------------------
; HurtKeen (obon is Keen): not with an Ankh; also stops the fall
hurt    lda ankht
        ora ankht+1
        beq hu_1
        rts
hu_1    lda #0
        sta yspd
        sta yspd+1
; KillKeen (obon is Keen). Its copy/paste error clears objlist[0].yspeed
; instead of obon's, so the fall speed survives (the write-back wins).
kill    lda #S_KEENDIE
        jsr play_snd
        lda #T_DEAD
        sta think
        lda #C_NULL
        sta contact
        lda ky+1                    ; y += 8 px
        clc
        adc #$08
        sta ky+1
        jcc kl_1
        inc ky+2
kl_1    lda #0
        sta xspd
        sta xspd+1
        sta dtime
        sta dtime+1
        lda #SH_DEAD1
        sta shape
        rts

; ---- KeenDead ------------------------------------------------------------------
th_dead lda dtime
        clc
        adc #TICS
        sta dtime
        lda dtime+1
        adc #0
        sta dtime+1
        jmi td_1                    ; still negative: < 200
        bne td_0
        lda dtime
        cmp #200
        jcc td_1
td_0    lda #<-999
        sta dtime
        lda #>-999
        sta dtime+1
        jsr rnd                     ; xspeed = RndT() - 128
        sec
        sbc #128
        sta xspd
        lda #0
        sbc #0
        sta xspd+1
        lda #<-400
        sta yspd
        lda #>-400
        sta yspd+1
td_1    lda inttime                 ; shape = ((inttime >> 4) & 1) + DEAD1
        lsr @
        lsr @
        lsr @
        lsr @
        and #1
        clc
        adc #SH_DEAD1
        sta shape
        lda xspd                    ; xmove = xspeed * 6, ymove = yspeed * 6
        ldx xspd+1
        jsr times6
        sta xmv
        stx xmv+1
        lda yspd
        ldx yspd+1
        jsr times6
        sta ymv
        stx ymv+1
        lda kb                      ; bottom < originy: gone
        cmp oy3
        lda kb+1
        sbc oy3+1
        lda kb+2
        sbc oy3+2
        bcs td_x
        lda #1
        sta gone
td_x    rts

; A/X (lo/hi) * 6 -> A/X, 16 bits
times6  sta hv
        stx hv+1
        asl hv                      ; * 2
        rol hv+1
        lda hv
        sta cv
        lda hv+1
        sta cv+1
        asl cv                      ; * 4
        rol cv+1
        lda hv
        clc
        adc cv
        pha
        lda hv+1
        adc cv+1
        tax
        pla
        rts

; ---- KeenExit -------------------------------------------------------------------
th_exit lda #<(TICS*60)
        sta xmv
        lda #>(TICS*60)
        sta xmv+1
        lda inttime                 ; KEENWALKR1..4
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
        sta shape
        lda #<257                   ; the open door, drawn over Keen
        ldx #>257
        ldy exx
        jsr pl_tilerow
        lda #<246
        ldx #>246
        ldy exx
        iny
        jsr pl_tilerow
        lda exx                     ; tile x * 4096 <= x: through the door
        lsr @
        lsr @
        lsr @
        lsr @
        sta tmp+1                   ; tmp = tx * 4096 (bits 12..19), 24-bit
        lda exx
        asl @
        asl @
        asl @
        asl @
        sta tmp
        lda kx+2
        cmp tmp+1
        bne te_c
        lda kx+1
        cmp tmp
te_c    bcc te_x
        lda #1
        sta done
te_x    rts

; place tile A/X at column Y, rows exy and exy+1 (phase 0)
pl_tilerow
        sta pt_lo
        stx pt_hi
        sty pt_x
        lda exy
        jsr mul16
        lda m16
        sta pt_y
        lda m16+1
        sta pt_y+1
        lda #0
        jsr place
        lda pt_y
        clc
        adc #16
        sta pt_y
        lda pt_y+1
        adc #0
        sta pt_y+1
        lda #0
        jmp place

; add a placed tile: pt_lo/hi tile number, pt_x tile column, pt_y pixel y, A phase
place   ldx npl
        cpx #MAXPL
        bcs pc_x
        sta pl_ph,x
        lda pt_lo
        sta pl_tlo,x
        lda pt_hi
        sta pl_thi,x
        lda pt_x
        sta pl_x,x
        lda pt_y
        sta pl_ylo,x
        lda pt_y+1
        sta pl_yhi,x
        inc npl
pc_x    rts

; ===========================================================================
;  PlayerCheckTiles
; ===========================================================================
check_tiles
        lda think
        cmp #T_DEAD
        bne ct_0
        rts
ct_0
        TILEOF kl
        sta ctl
        TILEOF kr
        sta ctr
        TILEOF kt
        sta ctt
        TILEOF kb
        sta ctb
        lda ctl
        sta ctx
ct_x    lda ctt
        sta cty
ct_y    jsr ct_one
        lda cty
        cmp ctb
        beq ct_ny
        inc cty
        jmp ct_y
ct_ny   lda ctx
        cmp ctr
        beq ct_end
        inc ctx
        jmp ct_x
ct_end  rts

; map cell (ctx, cty): gp = row address, Y = ctx, A = index
cellidx ldy cty
cellidy lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        ldy ctx
        lda (gp),y
        rts

; set map cell (ctx, Y) to tile index A, remember it for redrawing
settile pha
        lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        tya
        ldx ndirty
        cpx #MAXDIRTY
        bcs st_1
        sta dq_y,x
        lda ctx
        sta dq_x,x
        inc ndirty
st_1    pla
        ldy ctx
        sta (gp),y
        rts

ct_one  jsr cellidx
        sta ctile
        tax
        lda INTILE,x
        bne co_1
        rts
co_1    sta ctype
        cmp #1
        bne co_2
        jmp hurt                    ; HurtKeen
co_2    cmp #6
        bcs co_3
        jmp ct_door                 ; 2-5
co_3    cmp #11
        bcs co_4
        sec                         ; 6-10: points
        sbc #6
        jsr give_points
        lda #S_GOTBONUS
        jsr play_snd
; what a taken item leaves: the first tile of its row of 13 in the tileset.
; The converter puts that tile in every level that needs it; find its index.
co_blank
        ldx ctile
        lda TNLO,x
        sta tmp
        lda TNHI,x
        sta tmp+1
cb_m    lda tmp                     ; tile mod 13 -> A
        sec                         ; (up to 48 rounds: once per item)
        sbc #13
        tay
        lda tmp+1
        sbc #0
        bcc cb_r
        sta tmp+1
        sty tmp
        bcs cb_m
cb_r    lda TNLO,x                  ; tile - tile mod 13
        sec
        sbc tmp
        sta tmp
        lda TNHI,x
        sbc #0
        sta tmp+1
        ldx #0
cb_f    lda TNLO,x
        cmp tmp
        bne cb_n
        lda TNHI,x
        cmp tmp+1
        beq cb_got
cb_n    inx
        bne cb_f
cb_got  txa
        ldy cty
        jmp settile
co_4
co_5    cmp #15
        bne co_6
        lda ammo                    ; 15: raygun charge
        clc
        adc #5
        sta ammo
        jcc co_item
        inc ammo+1
co_item lda #S_GOTITEM
        jsr play_snd
        jmp co_blank
co_6    cmp #16
        bne co_7
        lda #1                      ; 16: pogo stick
        sta pogo
        jmp co_item
co_7    cmp #17
        bne co_8
        lda think                   ; 17: exit door, only when walking
        bne co_x
        lda #T_EXIT
        sta think
        lda #C_NULL                 ; nothing can touch him now
        sta contact
        lda ctx
        clc
        adc #2
        sta exx
        lda cty
        sta exy
        lda #S_LVLDONE
        jmp play_snd
co_8    cmp #22
        bcs co_9
        sec                         ; 18-21: keycards
        sbc #18
        tax
        lda bit_of,x
        ora kcards
        sta kcards
        lda #S_GETCARD
        jsr play_snd
        jmp co_blank
co_9    cmp #27                     ; 27: an Ankh, 28: one pistol charge
        bcc co_x                    ; (22-26 are in no Keen 3 level)
        beq co_ankh
        cmp #28                     ; ($E0 up: foreground tiles)
        bne co_x
        inc ammo
        bne co_item
        inc ammo+1
        jmp co_item
co_ankh lda ankht                   ; ankhtime += 1400: almost 10 seconds
        clc
        adc #<1400
        sta ankht
        lda ankht+1
        adc #>1400
        sta ankht+1
        lda #S_ANKH
        jsr play_snd
        jmp co_blank
co_x    rts

bit_of  dta 1,2,4,8

; ---- door tiles 2-5 ----------------------------------------------------------------
ct_door sec
        sbc #2
        tax
        lda bit_of,x
        and kcards
        jne open_door
        lda xmv+1                   ; no key: push Keen out of the door
        bmi cd_l
        ora xmv
        beq cd_l
        lda #0                      ; moving right: back to the tile edge
        sta kx
        lda kx+1
        and #$F0
        sta kx+1
        rts
cd_l    lda #0                      ; else to the next tile edge
        sta kx
        lda kx+1
        clc
        adc #$10
        and #$F0
        sta kx+1
        jcc cd_x
        inc kx+2
cd_x    rts

open_door
        lda #S_DOOROPEN
        jsr play_snd
        jsr find_free_pobj
        bcs od_0
        rts
od_0    stx dslot
        lda #P_DOOR
        sta po_type,x
        lda cty                     ; top of the door: one tile up if same type
        sta dtop
        tay
        dey
        jsr cellidy
        tax
        lda INTILE,x
        cmp ctype
        bne od_1
        dec dtop
od_1    ldx dslot
        lda ctx
        sta po_x,x
        lda dtop
        sta po_y,x
        lda #0
        sta po_t1,x
        ldy dtop                    ; temp4 = door top, temp3/temp2 = tiles below
        jsr cellidy
        tay
        ldx dslot
        lda TNLO,y
        sta po_t4,x
        lda TNHI,y
        sta po_t4h,x
        lda dtop
        clc
        adc #2
        tay
        jsr cellidy
        tay
        ldx dslot
        lda TNLO,y
        sta po_t3,x
        lda TNHI,y
        sta po_t3h,x
        lda dtop
        clc
        adc #3
        tay
        jsr cellidy
        tay
        ldx dslot
        lda TNLO,y
        sta po_t2,x
        lda TNHI,y
        sta po_t2h,x
        lda ctype                   ; the key is used up
        sec
        sbc #2
        tax
        lda bit_of,x
        eor #$FF
        and kcards
        sta kcards
        dec ctx                     ; the door leaves the tile on its left
        ldy dtop
        jsr cellidy
        inc ctx
        sta ctype
        ldy dtop
        jsr settile
        lda ctype
        ldy dtop
        iny
        jmp settile

; ---- DoorThink (pobj X) ------------------------------------------------
door_think
        stx dcur
        lda po_t1,x                 ; temp1 += tics, y = temp1 / 5 (max 32)
        clc
        adc #TICS
        sta po_t1,x
        ldy #0
        sec
dt_d    sbc #5
        bcc dt_2
        iny
        bcs dt_d
dt_2    sty dy
        cpy #33
        bcc dt_3
        lda #32
        sta dy
dt_3    lda po_x,x
        sta pt_x
        lda po_y,x                  ; door top tile at y*16 + dy
        jsr mul16
        lda m16
        clc
        adc dy
        sta pt_y
        lda m16+1
        adc #0
        sta pt_y+1
        ldx dcur
        lda po_t4,x
        sta pt_lo
        lda po_t4h,x
        sta pt_hi
        lda #1
        jsr place
        lda pt_y                    ; its lower half, temp4 + 1
        clc
        adc #16
        sta pt_y
        lda pt_y+1
        adc #0
        sta pt_y+1
        ldx dcur
        lda po_t4,x
        clc
        adc #1
        sta pt_lo
        lda po_t4h,x
        adc #0
        sta pt_hi
        lda #1
        jsr place
        ldx dcur                    ; the two tiles below the door, on top
        lda po_y,x
        clc
        adc #2
        jsr mul16
        lda m16
        sta pt_y
        lda m16+1
        sta pt_y+1
        lda po_t3,x
        sta pt_lo
        lda po_t3h,x
        sta pt_hi
        lda #1
        jsr place
        lda pt_y
        clc
        adc #16
        sta pt_y
        lda pt_y+1
        adc #0
        sta pt_y+1
        ldx dcur
        lda po_t2,x
        sta pt_lo
        lda po_t2h,x
        sta pt_hi
        lda #1
        jsr place
        ldx dcur
        lda po_t1,x                 ; y > 32 (temp1 >= 165): the door is gone
        cmp #33*5
        bcc dt_n
        lda #P_NOTHING
        sta po_type,x
dt_n    rts


