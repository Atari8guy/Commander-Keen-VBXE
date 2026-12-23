; ===========================================================================
;  enemies.inc - spawning, Rnd, the dying, FindFreePObj and the pobj list,
;  the border flash (logic bank)
;
;  Milestone 1: the levels hold Keen only. The Episode 2 actors come in
;  Milestones 3 and 4 (KEEN2ACT.C: Grunt, Youth, Elite, Scrub, Guard,
;  platform, spark).
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEEN2ACT.C LoadLevel;
;  KEENACTS.C HurtKeen, DyingThink, DeadThink, FindFreePObj, BorderFlash,
;  NullThink; IDASM.ASM InitRnd/Rnd.
; ===========================================================================
T_DYING     = 10
T_DEADOBJ   = 11
T_NULL      = 12

P_NOTHING   = 0
P_DOOR      = 1
P_FLASH     = 2
P_BRCREATE  = 3                 ; a bridge: growing, going away, waiting
P_BRREMOVE  = 4
P_BRIDLE    = 5
P_TANT      = 6                 ; a Tantalus Ray breaking up

COL_CYAN    = $96               ; EGA 3 and 14 on the border
COL_YELLOW  = $1C
COLBK       = $D01A

; LoadLevel: the spawn list in scan order (rows, then columns)
spawn_all
        ldy #0
sa_l    lda SPAWN,y
        bne sa_1
        rts
sa_1    sta stype
        lda SPAWN+1,y
        sta sptx
        lda SPAWN+2,y
        sta spty
        tya
        pha
        lda stype
        cmp #255
        beq sa_k
        jsr spawn_actor
        jmp sa_n
sa_k
        lda sptx                     ; Keen: objlist[0] x, y
        jsr tile24
        lda t24                     ; (table bytes are separate arrays)
        sta OB_X
        lda t24+1
        sta OB_X1
        lda t24+2
        sta OB_X2
        lda spty
        jsr tile24
        lda t24+1
        clc
        adc #8
        sta OB_Y1
        lda t24+2
        adc #0
        sta OB_Y2
        lda #0
        sta OB_Y
sa_n    pla
        clc
        adc #3
        tay
        jmp sa_l

; slot X: x = sptx tiles, y = spty tiles (+ A pixels)
spawn_xy
        pha
        lda sptx
        jsr tile24
        lda t24
        sta OB_X,x
        lda t24+1
        sta OB_X1,x
        lda t24+2
        sta OB_X2,x
        lda spty
        jsr tile24
        pla
        clc
        adc t24+1
        sta OB_Y1,x
        lda t24+2
        adc #0
        sta OB_Y2,x
        lda #0
        sta OB_Y,x
        rts

; ===========================================================================
;  Rnd (IDASM.ASM): 17-word lagged Fibonacci, InitRnd(false) each level
; ===========================================================================
rnd_init
        ldx #16
ri_l    lda rnd_base_lo,x
        sta ra_lo,x
        lda rnd_base_hi,x
        sta ra_hi,x
        dex
        bpl ri_l
        lda #0
        sta rlast
        sta rlast+1
        lda #17
        sta r_i
        lda #5
        sta r_j
        lda #$FF                    ; warm up: Rnd($FFFF)
        sta rmask
        sta rmask+1
        sta rmax
        sta rmax+1
        jmp rnd_gen

; Rnd(128) -> A
rnd128  lda #$FF
        sta rmask
        lda #0
        sta rmask+1
        sta rmax+1
        lda #128
        sta rmax
        jsr rnd_gen
        lda rv
        rts

; one step: rv = (A[i] + A[j] + 1) ... & rmask, halved once if > rmax
rnd_gen ldx r_i
        ldy r_j
        lda ra_lo-1,x
        sec                         ; the carry left by the mask loop
        adc ra_lo-1,y
        sta ra_lo-1,x
        sta rv
        lda ra_hi-1,x
        adc ra_hi-1,y
        sta ra_hi-1,x
        sta rv+1
        lda rv
        clc
        adc rlast
        sta rlast
        sta rv
        lda rv+1
        adc rlast+1
        sta rlast+1
        sta rv+1
        dec r_i
        bne rg_1
        lda #17
        sta r_i
rg_1    dec r_j
        bne rg_2
        lda #17
        sta r_j
rg_2    lda rv
        and rmask
        sta rv
        lda rv+1
        and rmask+1
        sta rv+1
        lda rmax                    ; rv > rmax: halve
        cmp rv
        lda rmax+1
        sbc rv+1
        bcs rg_x
        lsr rv+1
        ror rv
rg_x    rts

rnd_base_lo dta <1,<1,<2,<3,<5,<8,<13,<21,<54,<75,<129,<204,<323,<527,<850,<1377,<2227
rnd_base_hi dta >1,>1,>2,>3,>5,>8,>13,>21,>54,>75,>129,>204,>323,>527,>850,>1377,>2227

; temp1 += tics
t1_tics lda temp1
        clc
        adc #TICS
        sta temp1
        bcc tt_x
        inc temp1+1
tt_x    rts

; ===========================================================================
;  dying and dead (shot enemies)
; ===========================================================================
th_dying
        lda #CL_DEAD
        sta obclass
        jsr t1_tics
        lda temp1+1                 ; > 40: next frame
        bne dy_1
        lda temp1
        cmp #41
        bcc dy_2
dy_1    lda temp1
        sec
        sbc #40
        sta temp1
        lda temp1+1
        sbc #0
        sta temp1+1
        inc shape
        lda temp2                   ; --temp2 == 1: no frames left
        bne dy_1a
        dec temp2+1
dy_1a   dec temp2
        lda temp2
        cmp #1
        bne dy_2
        lda temp2+1
        bne dy_2
        lda #T_DEADOBJ
        sta think
dy_2    lda #0
        sta xspd
        sta xspd+1
        jsr gravity
        jmp move_obon

th_deadobj
        inc temp1                   ; temp1++ (not tics)
        bne do_1
        inc temp1+1
do_1    jsr gravity
        jmp move_obon

th_null rts

; HurtKeen on objlist[0] itself (from a contact)
hurt_keen0
        lda #S_KEENDIE
        jsr play_snd
        lda #T_DEAD
        sta OB_THK
        lda #C_NULL
        sta OB_CON
        lda OB_Y1
        clc
        adc #8
        sta OB_Y1
        bcc hk_1
        inc OB_Y2
hk_1    lda #0
        sta OB_XS
        sta OB_XS1
        sta OB_YS
        sta OB_YS1
        sta OB_T1
        sta OB_T11
        sta dtime
        sta dtime+1
        lda #SH_DEAD1
        sta OB_SHP
        rts

; ---- FindFreePObj: X = a cleared pobj (C=1), C=0 if the list is full -------
find_free_pobj
        ldx #0
fp_l    cpx pobjcount
        bcs fp_new
        lda po_type,x
        beq fp_got
        inx
        bne fp_l
fp_new  cpx #MAXPOBJ
        bcs fp_full
        inc pobjcount
fp_got  lda #0
        sta po_type,x
        sta po_x,x
        sta po_y,x
        sta po_t1,x
        sta po_t1h,x
        sta po_t2,x
        sta po_t2h,x
        sta po_t3,x
        sta po_t3h,x
        sta po_t4,x
        sta po_t4h,x
        sec
        rts
fp_full clc
        rts

; BorderFlash (pobj X)
flash_think
        lda po_t1,x
        clc
        adc #TICS
        sta po_t1,x
        bcc fl_0
        inc po_t1h,x
fl_0    lda po_t1h,x                ; > 300: cyan, done
        cmp #>300
        bcc fl_2
        bne fl_1
        lda po_t1,x
        cmp #<301
        bcc fl_2
fl_1    lda #3
        sta border
        lda #P_NOTHING
        sta po_type,x
        rts
fl_2    lda inttime                 ; (inttime >> 6) & 1: brown (EGA 14)
        and #$40
        beq fl_3
        lda #14
        bne fl_4
fl_3    lda #3
fl_4    sta border
        rts

; ---- every pobj in list order -------------------------------------------------
pobj_think
        ldx #0
pt_l    cpx pobjcount
        bcs pt_end
        stx pbc
        lda po_type,x
        cmp #P_DOOR
        bne pt_2
        jsr door_think
        jmp pt_n
pt_2    cmp #P_FLASH
        bne pt_3
        jsr flash_think
        jmp pt_n
pt_3    cmp #P_BRCREATE
        bne pt_4
        jsr bridge_create
        jmp pt_n
pt_4    cmp #P_BRREMOVE
        bne pt_5
        jsr bridge_remove
        jmp pt_n
pt_5    cmp #P_TANT
        bne pt_n
        jsr tant_think
pt_n    ldx pbc
        inx
        bne pt_l
pt_end
; the border colour (EGA 3 cyan, 14 for the flash)
set_border
        lda #COL_CYAN
        ldx border
        cpx #3
        beq sb_1
        lda #COL_YELLOW
sb_1    sta COLOR4
        sta COLBK
        rts

; objlist[0].x = kx (entering a level from the world map)
set_slot0x
        lda kx
        sta OB_X
        lda kx+1
        sta OB_X1
        lda kx+2
        sta OB_X2
        rts
