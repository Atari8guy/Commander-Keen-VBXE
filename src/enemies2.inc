; ===========================================================================
;  enemies2.inc - M4c: Vorticons, Butler and Tank robots, enemy shots, ice
;  cannons, ice balls and chunks, KeenFrozen, the chain and the falling
;  block, the border flash and the pobj list (logic bank)
;
;  From the reconstructed Keen 1 v1.31 source (GPL v2): KEEN1ACT.C
;  SpawnTank/Butler/Vorticon/Chain/Cannon, VorticonWalk/Jump/Stand/Contact,
;  ButlerWalk/Stand/Contact, TankMove/Fall/Stand/Fire/Contact, CannonThink,
;  SpawnIceball, IcechunkThink, IceballThink, IceballContact, ChainContact,
;  BlockFall, KeenFrozen; KEENACTS.C SpawnEnemyShot, EnemyShotContact,
;  BorderFlash, FindFreePObj, RemoveThink, NullThink.
; ===========================================================================
T_VWALK     = 17
T_VJUMP     = 18
T_VSTAND    = 19
T_BWALK     = 20
T_BSTAND    = 21
T_TMOVE     = 22
T_TFALL     = 23
T_TSTAND    = 24
T_TFIRE     = 25
T_ICEBALL   = 26
T_ICECHUNK  = 27
T_REMOVE    = 28
T_FROZEN    = 29
T_NULL      = 30

CL_VORT     = 4
CL_BUTLER   = 5
CL_TANK     = 6
CL_CHAIN    = 8
CL_ICECHUNK = 12
CL_ICEBALL  = 15

C_VORT      = 5
C_BUTLER    = 6
C_TANK      = 7
C_ESHOT     = 8
C_ICEBALL   = 9
C_CHAIN     = 10

P_NOTHING   = 0
P_DOOR      = 1
P_CANNON    = 2
P_FLASH     = 3
P_BLOCK     = 4

SH_VLEFT1   = 70
SH_VRIGHT1  = 74
SH_VSTAND1  = 78
SH_VJUMPL   = 80
SH_VJUMPR   = 81
SH_VDIE1    = 82
SH_CLEFT1   = 88
SH_CRIGHT1  = 92
SH_CSTAND1  = 96
SH_TLEFT1   = 98
SH_TRIGHT1  = 102
SH_TSTAND1  = 106
SH_TSHOT    = 109
SH_ICESHOT  = 112
SH_ICECHUNK = 113
SH_CHAIN    = 114
SH_SICLE1   = 28
SH_MELT     = 31

LV_BLK      = 10                ; level header: tiles 155, 476-478, 489-491

COL_CYAN    = $96               ; EGA 3 and 14 on the border
COL_YELLOW  = $1C
COLBK       = $D01A

; ===========================================================================
;  spawning (spawn_all: sptx, spty)
; ===========================================================================
; C=1: +90, C=0: -90 into slot X's xspeed
xs90x   lda #90
        ldy #0
        bcs x9x_1
        lda #<-90
        ldy #>-90
x9x_1   sta OB_XS,x
        tya
        sta OB_XS1,x
        rts

; C=1: +90, C=0: -90 into obon's xspeed
xs90    lda #90
        ldy #0
        bcs x9_1
        lda #<-90
        ldy #>-90
x9_1    sta xspd
        sty xspd+1
        rts

; C=0 if slot X is right of objlist[0] (x > Keen's x)
x_gt_keen_x
        lda OB_X
        cmp OB_X,x
        lda OB_X1
        sbc OB_X1,x
        lda OB_X2
        sbc OB_X2,x
        rts

; C=0 if obon is right of objlist[0]
x_gt_keen
        lda OB_X
        cmp kx
        lda OB_X1
        sbc kx+1
        lda OB_X2
        sbc kx+2
        rts

spawn_vort
        jsr find_free
        bcs svt_0
        rts
svt_0   lda #CL_VORT
        sta OB_CLS,x
        lda #0
        jsr spawn_xy
        lda #T_VWALK
        sta OB_THK,x
        lda #C_VORT
        sta OB_CON,x
        lda #3
        ldy level
        cpy #15
        bne svt_1
        lda #104
svt_1   sta OB_HP,x
        jsr x_gt_keen_x             ; towards Keen
        jsr xs90x
        lda #SH_VSTAND1
        sta OB_SHP,x
        rts

; Butler and Tank start away from Keen: -90 if x < Keen's x
away90  lda OB_X,x
        cmp OB_X
        lda OB_X1,x
        sbc OB_X1
        lda OB_X2,x
        sbc OB_X2
        jmp xs90x

spawn_butler
        jsr find_free
        bcs sbu_0
        rts
sbu_0   lda #CL_BUTLER
        sta OB_CLS,x
        lda #0
        jsr spawn_xy
        jsr away90
        lda #T_BWALK
        sta OB_THK,x
        lda #C_BUTLER
        sta OB_CON,x
        lda #SH_CSTAND1
        sta OB_SHP,x
        rts

spawn_tank
        jsr find_free
        bcs stk_0
        rts
stk_0   lda #CL_TANK
        sta OB_CLS,x
        lda #8
        jsr spawn_xy
        jsr away90
        lda #T_TFALL
        sta OB_THK,x
        lda #C_TANK
        sta OB_CON,x
        lda #SH_TSTAND1
        sta OB_SHP,x
        rts

spawn_chain
        jsr find_free
        bcs sch_0
        rts
sch_0   lda #CL_CHAIN
        sta OB_CLS,x
        lda #0
        jsr spawn_xy
        lda #T_NULL
        sta OB_THK,x
        lda #C_CHAIN
        sta OB_CON,x
        lda #SH_CHAIN
        sta OB_SHP,x
        rts

; info 6-9: a cannon (direction stype-6)
spawn_cannon
        jsr find_free_pobj
        bcs scn_0
        rts
scn_0   lda #P_CANNON
        sta po_type,x
        lda stype
        sec
        sbc #6
        sta po_t1,x
        lda sptx
        sta po_x,x
        lda spty
        sta po_y,x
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

; ===========================================================================
;  Vorticons
; ===========================================================================
th_vwalk
        jsr xsign
        bmi vw_l
        beq vw_l
        lda #SH_VRIGHT1
        bne vw_1
vw_l    lda #SH_VLEFT1
vw_1    sta shape
        lda inttime                 ; + (inttime >> 4) & 3
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
        clc
        adc shape
        sta shape
        jsr rnd
        cmp #TICS*2
        bcs vw_2
        lda #<$1FF                  ; yspeed = -Rnd(300)
        sta rmask
        lda #>$1FF
        sta rmask+1
        lda #<300
        sta rmax
        lda #>300
        sta rmax+1
        jsr rnd_gen
        lda #0
        sec
        sbc rv
        sta yspd
        lda #0
        sbc rv+1
        sta yspd+1
        lda #T_VJUMP
        sta think
        jmp vw_3
vw_2    jsr rnd
        cmp #TICS*2
        bcs vw_3
        lda xspd+1                  ; 90 <-> 120, -90 <-> -120
        beq vw_p
        cmp #$FF
        bne vw_3
        lda xspd
        cmp #<-90
        bne vw_n2
        lda #<-120
        sta xspd
        jmp vw_3
vw_n2   cmp #<-120
        bne vw_3
        lda #<-90
        sta xspd
        jmp vw_3
vw_p    lda xspd
        cmp #90
        bne vw_p2
        lda #120
        sta xspd
        bne vw_3
vw_p2   cmp #120
        bne vw_3
        lda #90
        sta xspd
vw_3    jsr gravity
        jsr move_obon
turn90  sta block                   ; walls turn it round at 90
        and #BLOCK_RIGHT
        beq t90_1
        lda #<-90
        sta xspd
        lda #>-90
        sta xspd+1
t90_1   lda block
        and #BLOCK_LEFT
        beq t90_x
        lda #90
        sta xspd
        lda #0
        sta xspd+1
t90_x   rts

th_vjump
        jsr xsign
        bmi vj_1
        beq vj_1
        lda #SH_VJUMPL
        bne vj_2
vj_1    lda #SH_VJUMPR
vj_2    sta shape
        jsr gravity
        jsr move_obon
        sta block
        and #BLOCK_DOWN
        beq vj_3
        lda #T_VSTAND
        sta think
        lda #0
        sta temp1
        sta temp1+1
vj_3    lda block
        jmp turn90

th_vstand
        lda #0
        sta xspd
        sta xspd+1
        jsr anim4
        clc
        adc #SH_VSTAND1
        sta shape
        jsr t1_tics
        lda temp1+1                 ; >= 80: walk towards Keen
        bne vs_1
        lda temp1
        cmp #80
        bcc vs_2
vs_1    jsr x_gt_keen
        jsr xs90
        lda #T_VWALK
        sta think
vs_2    jsr gravity
        jmp move_obon

; VorticonContact: shots (Keen's and the Tanks') take its health
vort_contact
        lda OB_CLS,y
        cmp #CL_SHOT
        beq vc_1
        cmp #CL_ESHOT
        beq vc_1
        rts
vc_1    lda OB_HP,x                 ; health-- == 0: dies
        ora OB_HP1,x
        php
        lda OB_HP,x
        sec
        sbc #1
        sta OB_HP,x
        lda OB_HP1,x
        sbc #0
        sta OB_HP1,x
        plp
        beq vc_2
        rts
vc_2    jsr vort_die
        jsr find_free_pobj
        bcc vc_x
        lda #P_FLASH
        sta po_type,x
vc_x    rts

; slot X starts dying
vort_die
        lda #S_VORTSCREAM
        jsr play_snd
        lda #0
        sta OB_T1,x
        sta OB_T11,x
        sta OB_T21,x
        lda #6
        sta OB_T2,x
        lda #SH_VDIE1
        sta OB_SHP,x
        lda #C_NULL
        sta OB_CON,x
        lda #T_DYING
        sta OB_THK,x
        rts

; ===========================================================================
;  Butler robots (sprites are mislabelled in the original)
; ===========================================================================
th_bwalk
        jsr xsign
        bmi bw_1
        beq bw_1
        lda #SH_CLEFT1
        bne bw_2
bw_1    lda #SH_CRIGHT1
bw_2    sta shape
        jsr anim4
        clc
        adc shape
        sta shape
        jsr gravity
        jsr move_obon
        sta block
        and #BLOCK_DOWN
        bne bw_3
        lda #0                      ; at a ledge: step back, xmove = -xmove*2
        sec
        sbc xmv
        sta xmv
        lda #0
        sbc xmv+1
        sta xmv+1
        asl xmv
        rol xmv+1
        lda #0
        sta ymv
        sta ymv+1
        sec                         ; temp2 = -xspeed
        sbc xspd
        sta temp2
        lda #0
        sbc xspd+1
        sta temp2+1
        jsr bstand
bw_3    lda block
stand_walls                         ; (Butler and Tank) walls: stand, then turn
        and #BLOCK_RIGHT
        beq bw_4
        lda #<-90
        sta temp2
        lda #>-90
        sta temp2+1
        jsr bstand
bw_4    lda block
        and #BLOCK_LEFT
        beq bw_x
        lda #90
        sta temp2
        lda #0
        sta temp2+1
        jmp bstand
bw_x    rts

; think = stand (Butler or Tank), temp1 = xspeed = 0
bstand  lda #T_BSTAND
        ldy obclass
        cpy #CL_TANK
        bne bsd_1
        lda #T_TSTAND
bsd_1    sta think
        lda #0
        sta temp1
        sta temp1+1
        sta xspd
        sta xspd+1
        rts

; temp1 > 50 (after += tics): C=1
t1_gt50 jsr t1_tics
        lda temp1+1
        bmi tg_n
        bne tg_y
        lda temp1
        cmp #51
        rts
tg_y    sec
        rts
tg_n    clc
        rts

th_bstand
        jsr t1_gt50
        bcc bsd_2
        lda #T_BWALK
        sta think
        lda temp2
        sta xspd
        lda temp2+1
        sta xspd+1
bsd_2    jsr anim4
        and #1
        clc
        adc #SH_CSTAND1
        sta shape
        jsr gravity
        jmp move_obon

; ButlerContact: a shot resets its stand time
butler_contact
        lda OB_CLS,y
        cmp #CL_SHOT
        bne bc_x
        lda #0
        sta OB_T1,x
        sta OB_T11,x
bc_x    rts

; ===========================================================================
;  Tank robots (v1.31; sprites mislabelled too)
; ===========================================================================
th_tmove
        jsr xsign
        bmi tm_1
        beq tm_1
        lda #SH_TLEFT1
        bne tm_2
tm_1    lda #SH_TRIGHT1
tm_2    sta shape
        lda inttime                 ; + (inttime >> 3) & 3
        lsr @
        lsr @
        lsr @
        and #3
        clc
        adc shape
        sta shape
        jsr rnd
        cmp #TICS
        bcs tm_3
        lda #T_TFIRE
        sta think
        lda xspd
        sta temp3
        lda xspd+1
        sta temp3+1
        lda #0
        sta temp1
        sta temp1+1
        sta temp2
        sta temp2+1
        sta xspd
        sta xspd+1
tm_3    jsr gravity
        jsr move_obon
        sta block
        lda #0
        sta ymv
        sta ymv+1
        sta yspd
        sta yspd+1
        lda block
        and #BLOCK_DOWN
        beq tm_4
        lda block
        jmp stand_walls
tm_4    lda shape                   ; off the edge: back onto it
        cmp #SH_TRIGHT1
        bcs tm_5
        lda #<(TICS*-180)
        sta xmv
        lda #>(TICS*-180)
        sta xmv+1
        lda #<-90
        sta temp2
        lda #>-90
        sta temp2+1
        jmp bstand
tm_5    lda #<(TICS*180)
        sta xmv
        lda #>(TICS*180)
        sta xmv+1
        lda #90
        sta temp2
        lda #0
        sta temp2+1
        jmp bstand

th_tfall
        jsr gravity
        jsr move_obon
        and #BLOCK_DOWN
        beq tf_x
        lda #T_TMOVE
        sta think
tf_x    rts

th_tstand
        jsr t1_tics
        lda inttime                 ; ((inttime >> 4) & 1) + TANKSTAND1
        lsr @
        lsr @
        lsr @
        lsr @
        and #1
        clc
        adc #SH_TSTAND1
        sta shape
        lda temp1+1                 ; temp1 > 50 (no move while standing)
        bmi tsd_x
        bne tsd_1
        lda temp1
        cmp #51
        bcc tsd_x
tsd_1    lda #T_TMOVE
        sta think
        lda temp2
        sta xspd
        lda temp2+1
        sta xspd+1
tsd_x    rts

th_tfire
        jsr t1_tics
        lda temp2                   ; temp2 == 0 and temp1 > 80: fire
        ora temp2+1
        bne tfi_2
        lda temp1+1
        bne tfi_1
        lda temp1
        cmp #81
        bcc tfi_2
tfi_1   lda temp3+1                 ; facing left: -350
        bmi tfi_l
        lda #<350
        ldy #>350
        bne tfi_s
tfi_l   lda #<-350
        ldy #>-350
tfi_s   pha
        lda #S_TANKFIRE
        jsr play_snd
        pla
        jsr spawn_eshot
        lda #1
        sta temp2
        lda #0
        sta temp2+1
tfi_2   lda temp1+1                 ; temp1 > 120: stand, then towards Keen
        bne tfi_3
        lda temp1
        cmp #121
        bcc tfi_x
tfi_3   jsr x_gt_keen
        bcs tfi_4
        lda #<-90
        ldy #>-90
        bne tfi_5
tfi_4   lda #90
        ldy #0
tfi_5   sta temp2
        sty temp2+1
        lda #0
        sta temp1
        sta temp1+1
        lda #T_TSTAND
        sta think
tfi_x   rts

; ---- SpawnEnemyShot(obon.x, obon.y, A/Y = xspeed) ---------------------------
spawn_eshot
        sta es_xs
        sty es_xs+1
        jsr find_free
        bcs se_0
        rts
se_0    stx sv_x
        lda #CL_ESHOT
        sta OB_CLS,x
        lda kx
        sta OB_X,x
        lda kx+1
        sta OB_X1,x
        lda kx+2
        sta OB_X2,x
        lda ky                      ; y + 5 px
        sta OB_Y,x
        lda ky+1
        clc
        adc #5
        sta OB_Y1,x
        lda ky+2
        adc #0
        sta OB_Y2,x
        lda #T_SHOT
        sta OB_THK,x
        lda es_xs
        sta OB_XS,x
        lda es_xs+1
        sta OB_XS1,x
        lda #C_ESHOT
        sta OB_CON,x
        lda #SH_TSHOT
        sta OB_SHP,x
        TILEOF ky                   ; the tile row below the Tank's y
        tay
        iny
        lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        TILEOF kx
        tay
        lda es_xs+1
        bmi se_l
        iny                         ; right: the next tile's east wall?
        lda (gp),y
        tay
        lda tflag,y
        and #FL_EAST
        bne se_wall
        rts
se_l    lda (gp),y                  ; left: this tile's west wall?
        tay
        lda tflag,y
        and #FL_WEST
        bne se_wall
        rts
se_wall ldx sv_x
        jmp sw_wall                 ; a splash at once (as Keen's shot)

; EnemyShotContact: splash on anything but Tanks and the dead
eshot_contact
        lda OB_CLS,y
        cmp #CL_TANK
        beq esc_x
        cmp #CL_DEAD
        beq esc_x
        jmp shc_go
esc_x   rts

; ===========================================================================
;  cannons, ice balls and chunks
; ===========================================================================
; CannonThink (pobj X): fires every 128 time units when near the screen
cannon_think
        lda inttime                 ; t = inttime >> 7 (9 bits)
        asl @
        lda inttime+1
        rol @
        sta ctv
        lda #0
        rol @
        sta ctv+1
        cmp po_t2h,x
        bne cn_1
        lda ctv
        cmp po_t2,x
        bne cn_1
        rts
cn_1    lda ctv
        sta po_t2,x
        lda ctv+1
        sta po_t2h,x
        lda po_x,x                  ; ox - 4 < x
        clc
        adc #4
        bcs cn_2
        cmp oxt
        bcc cn_x
        beq cn_x
cn_2    lda po_y,x                  ; oy - 4 < y
        clc
        adc #4
        bcs cn_3
        cmp oyt
        bcc cn_x
        beq cn_x
cn_3    lda oxt                     ; x < ox + 24
        clc
        adc #24
        bcs cn_4
        cmp po_x,x
        bcc cn_x
        beq cn_x
cn_4    lda oyt                     ; y < oy + 14
        clc
        adc #14
        bcs spawn_ice
        cmp po_y,x
        bcc cn_x
        beq cn_x
        bne spawn_ice
cn_x    rts

; SpawnIceball(pobj X's tile x, y, direction temp1)
spawn_ice
        lda #S_CANNONFIRE
        jsr play_snd
        lda po_t1,x
        sta es_xs                   ; direction
        lda po_x,x
        sta sptx
        lda po_y,x
        sta spty
        jsr find_free
        bcs si_0
        rts
si_0    lda #CL_ICEBALL
        sta OB_CLS,x
        lda #0
        jsr spawn_xy
        lda #T_ICEBALL
        sta OB_THK,x
        lda #C_ICEBALL
        sta OB_CON,x
        lda #SH_ICESHOT
        sta OB_SHP,x
        lda es_xs
        bne si_1
        lda OB_X1,x                 ; 0: up and right, from the next tile
        clc
        adc #$10
        sta OB_X1,x
        bcc si_0b
        inc OB_X2,x
si_0b   lda #<-200
        ldy #>-200
        jsr si_ys
        lda #200
        ldy #0
        jmp si_xs
si_1    cmp #1
        bne si_2
        lda #<-200                  ; 1: up
        ldy #>-200
        jmp si_ys                   ; (xspeed stays 0)
si_2    cmp #2
        bne si_3
        lda #200                    ; 2: down
        ldy #0
        jmp si_ys
si_3    lda #<-200                  ; 3: up and left
        ldy #>-200
        jsr si_ys
        lda #<-200
        ldy #>-200
si_xs   sta OB_XS,x
        tya
        sta OB_XS1,x
        rts
si_ys   sta OB_YS,x
        tya
        sta OB_YS1,x
        rts

; IceballThink: into anything, it breaks in four
th_iceball
        jsr move_obon
        ora #0
        bne ib_1
        rts
ib_1    lda #S_CHUNKSMASH
        jsr play_snd
        lda #CL_NOTHING
        sta obclass
        lda #<300
        ldy #>300
        jsr chunk_x
        lda #<300
        ldy #>300
        jsr chunk_y
        lda #<300
        ldy #>300
        jsr chunk_x
        lda #<-300
        ldy #>-300
        jsr chunk_y
        lda #<-300
        ldy #>-300
        jsr chunk_x
        lda #<300
        ldy #>300
        jsr chunk_y
        lda #<-300
        ldy #>-300
        jsr chunk_x
        lda #<-300
        ldy #>-300
chunk_y sta es_ys                   ; second half: yspeed, then spawn it
        sty es_ys+1
        jsr find_free
        bcs ch_0
        rts
ch_0    lda #CL_ICECHUNK
        sta OB_CLS,x
        lda #T_ICECHUNK
        sta OB_THK,x
        lda #C_NULL
        sta OB_CON,x
        lda kx
        sta OB_X,x
        lda kx+1
        sta OB_X1,x
        lda kx+2
        sta OB_X2,x
        lda ky
        sta OB_Y,x
        lda ky+1
        sta OB_Y1,x
        lda ky+2
        sta OB_Y2,x
        lda es_xs
        sta OB_XS,x
        lda es_xs+1
        sta OB_XS1,x
        lda es_ys
        sta OB_YS,x
        lda es_ys+1
        sta OB_YS1,x
        lda #SH_ICECHUNK
        sta OB_SHP,x
        rts
chunk_x sta es_xs
        sty es_xs+1
        rts

; IcechunkThink: no clipping, gone after 60
th_icechunk
        jsr t1_tics
        lda temp1+1
        bne icc_0
        lda temp1
        cmp #61
        bcc icc_1
icc_0   lda #CL_NOTHING
        sta obclass
        rts
icc_1   jsr gravity
        lda xspd                    ; xmove += xspeed * 6
        ldy xspd+1
        jsr mul6
        lda xmv
        clc
        adc mu6
        sta xmv
        lda xmv+1
        adc mu6+1
        sta xmv+1
        lda yspd                    ; ymove += yspeed * 6
        ldy yspd+1
        jsr mul6
        lda ymv
        clc
        adc mu6
        sta ymv
        lda ymv+1
        adc mu6+1
        sta ymv+1
        rts

; mu6 = A/Y * 6 (16 bits)
mul6    sta mu6
        sty mu6+1
        asl mu6
        rol mu6+1                    ; *2
        lda mu6
        ldy mu6+1
        asl mu6
        rol mu6+1                    ; *4
        clc
        adc mu6
        sta mu6
        tya
        adc mu6+1
        sta mu6+1
        rts

; IceballContact: Keen removes it (KeenContact freezes him)
iceball_contact
        lda OB_CLS,y
        cmp #CL_KEEN
        bne icb_x
        lda #T_REMOVE
        sta OB_THK,x
icb_x   rts

th_remove
        lda #CL_NOTHING
        sta obclass
th_null rts

; KeenFrozen
th_frozen
        jsr anim4
        and #1
        clc
        adc #SH_SICLE1
        sta shape
        lda temp1                   ; temp1 -= tics
        sec
        sbc #TICS
        sta temp1
        lda temp1+1
        sbc #0
        sta temp1+1
        bpl fz_1
        lda #SH_MELT
        sta shape
        lda temp1                   ; < -50: free again
        clc
        adc #50
        lda temp1+1
        adc #0
        bpl fz_1
        lda #T_WALK
        sta think
fz_1    jsr gravity
        jsr move_obon
        jmp borders

; ===========================================================================
;  the chain and the falling block (level 16)
; ===========================================================================
chain_contact
        lda OB_CLS,y
        cmp #CL_SHOT
        beq chc_1
        rts
chc_1   jsr shc_go                  ; it splashes like a shot (X kept)
        lda OB_X2,x                 ; the block: tile x, tile y + 1
        asl @
        asl @
        asl @
        asl @
        sta es_ys
        lda OB_X1,x
        lsr @
        lsr @
        lsr @
        lsr @
        ora es_ys
        sta es_ys
        lda OB_Y2,x
        asl @
        asl @
        asl @
        asl @
        sta es_ys+1
        lda OB_Y1,x
        lsr @
        lsr @
        lsr @
        lsr @
        ora es_ys+1
        clc
        adc #1
        sta es_ys+1
        jsr find_free_pobj
        bcc chc_2
        lda #P_BLOCK
        sta po_type,x
        lda es_ys
        sta po_x,x
        lda es_ys+1
        sta po_y,x
chc_2   ldx numobj                  ; the last Vorticon in the list dies
        cpx #MAXOBJ
        bcc chc_3
        dex
chc_3   lda OB_CLS,x
        cmp #CL_VORT
        beq chc_4
        dex
        bpl chc_3
        rts                         ; (none: the original would hang)
chc_4   jmp vort_die

; BlockFall (pobj X): every 32 time units the block drops one tile
block_fall
        lda inttime+1               ; t = inttime / 32
        sta ctv+1
        lda inttime
        ldy #5
bf_s    lsr ctv+1
        ror @
        dey
        bne bf_s
        sta ctv
        cmp po_t2,x
        bne bf_1
        lda ctv+1
        cmp po_t2h,x
        bne bf_1
        rts
bf_1    lda ctv
        sta po_t2,x
        lda ctv+1
        sta po_t2h,x
        lda po_x,x
        sec
        sbc #4
        sta ctx
        lda #1                      ; left side: tiles 476, 489
        jsr bf_col
        lda #7
        sta bf_n
bf_m    inc ctx                     ; middle: 477, 490
        lda #2
        jsr bf_col
        dec bf_n
        bne bf_m
        inc ctx                     ; right side: 478, 491
        lda #3
        jsr bf_col
        ldx pbc
        inc po_y,x
        inc po_t1,x
        lda po_t1,x
        cmp #4
        bne bf_x
        lda #P_NOTHING
        sta po_type,x
bf_x    rts

; column ctx: erase the old top, new top (header + A), new bottom (+3)
bf_col  sta bf_k
        ldx pbc
        lda po_y,x
        sta bf_y
        tay
        lda lvtab+LV_BLK            ; 155
        jsr settile
        ldx bf_k
        ldy bf_y
        iny
        lda lvtab+LV_BLK,x
        jsr settile
        lda bf_k
        clc
        adc #3
        tax
        ldy bf_y
        iny
        iny
        lda lvtab+LV_BLK,x
        jmp settile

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
pt_2    cmp #P_CANNON
        bne pt_3
        jsr cannon_think
        jmp pt_n
pt_3    cmp #P_FLASH
        bne pt_4
        jsr flash_think
        jmp pt_n
pt_4    cmp #P_BLOCK
        bne pt_n
        jsr block_fall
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

        .ifdef TESTKEYS
; ---- test key W (level 16): drop Keen onto the ledge left of the chain ------
warp_chain
        ldx #0
; Keen and the camera to the spot at wp_tab + X (tests)
warp_to lda #0
        sta kx
        sta ky
        sta OB_X
        sta OB_Y
        sta xspd
        sta xspd+1
        sta yspd
        sta yspd+1
        sta OB_XS
        sta OB_XS1
        sta OB_YS
        sta OB_YS1
        sta ox3
        sta oy3
        lda wp_tab,x
        sta kx+1
        sta OB_X1
        lda wp_tab+1,x
        sta kx+2
        sta OB_X2
        lda wp_tab+2,x
        sta ky+1
        sta OB_Y1
        lda wp_tab+3,x
        sta ky+2
        sta OB_Y2
        lda wp_tab+4,x
        sta ox3+1
        lda wp_tab+5,x
        sta ox3+2
        lda wp_tab+6,x
        sta oy3+1
        lda wp_tab+7,x
        sta oy3+2
        lda #T_JUMP
        sta think
        sta OB_THK
        rts
wp_tab  dta a(93*16), a(8*16), a(83*16), a(3*16)       ; the chain: falls onto row 10
wp_part dta a(101*16), a(9*16), a(91*16), a(3*16)      ; left of the Everclear, the exit beyond
        .endif

; objlist[0].x = kx (entering a level from the world map)
set_slot0x
        lda kx
        sta OB_X
        lda kx+1
        sta OB_X1
        lda kx+2
        sta OB_X2
        rts
