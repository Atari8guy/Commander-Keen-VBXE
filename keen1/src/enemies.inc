; ===========================================================================
;  enemies.inc - M4b: spawning, Rnd, Yorps, Gargs, the dying (logic bank)
;
;  From the reconstructed Keen 1 v1.31 source (GPL v2): KEEN1ACT.C LoadLevel,
;  SpawnYorp, SpawnGarg, YorpWalk, YorpStand, YorpStunned, YorpContact,
;  GargWalk, GargStand, GargContact; KEENACTS.C KeenContact, HurtKeen,
;  DyingThink, DeadThink; IDASM.ASM InitRnd/Rnd.
; ===========================================================================
T_YWALK     = 10
T_YSTAND    = 11
T_YSTUN     = 12
T_GWALK     = 13
T_GSTAND    = 14
T_DYING     = 15
T_DEADOBJ   = 16

CL_YORP     = 2
CL_GARG     = 3
CL_ESHOT    = 11

C_YORP      = 3
C_GARG      = 4

SH_YSTAND1  = 48
SH_YRIGHT1  = 52
SH_YLEFT1   = 54
SH_YSTUN1   = 56
SH_YCORPSE  = 58
SH_GSTAND1  = 60
SH_GRIGHT1  = 64
SH_GLEFT1   = 66
SH_GCORPSE  = 68

; ===========================================================================
;  LoadLevel: the spawn list in scan order (rows, then columns)
; ===========================================================================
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
        cmp #1
        bne sa_2
        jsr spawn_yorp
        jmp sa_n
sa_2    cmp #2
        bne sa_v
        jsr spawn_garg
        jmp sa_n
sa_v    cmp #3
        bne sa_b
        jsr spawn_vort
        jmp sa_n
sa_b    cmp #4
        bne sa_t
        jsr spawn_butler
        jmp sa_n
sa_t    cmp #5
        bne sa_c
        jsr spawn_tank
        jmp sa_n
sa_c    cmp #10
        beq sa_ch
        bcs sa_3
        jsr spawn_cannon            ; 6-9
        jmp sa_n
sa_ch   jsr spawn_chain
        jmp sa_n
sa_3    cmp #255
        bne sa_n                    ; others: later milestones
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

spawn_yorp
        jsr find_free
        bcs sy_0
        rts
sy_0    lda #CL_YORP
        sta OB_CLS,x
        lda #8
        jsr spawn_xy
        lda #T_YWALK
        sta OB_THK,x
        lda OB_X,x                  ; towards objlist[0] (whatever its x is now)
        cmp OB_X
        lda OB_X1,x
        sbc OB_X1
        lda OB_X2,x
        sbc OB_X2
        lda #<60
        ldy #>60
        bcc sy_1
        lda #<-60
        ldy #>-60
sy_1    sta OB_XS,x
        tya
        sta OB_XS1,x
        lda #C_YORP
        sta OB_CON,x
        lda #SH_YSTAND1
        sta OB_SHP,x
        rts

spawn_garg
        jsr find_free
        bcs sg_0
        rts
sg_0    lda #CL_GARG
        sta OB_CLS,x
        lda #0
        jsr spawn_xy
        lda #T_GSTAND
        sta OB_THK,x
        lda #C_GARG
        sta OB_CON,x
        lda #SH_GSTAND1
        sta OB_SHP,x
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

; ===========================================================================
;  Yorps
; ===========================================================================
th_ywalk
        lda yspd                    ; neither jumping nor falling?
        ora yspd+1
        bne yw_2
        jsr rnd
        cmp #TICS
        bcs yw_1
        jsr rnd128                  ; hop: yspeed = -Rnd(128)
        lda #0
        sec
        sbc rv
        sta yspd
        lda #0
        sbc rv+1
        sta yspd+1
        jmp yw_2
yw_1    jsr rnd
        cmp #TICS
        bcs yw_2
        lda #T_YSTAND
        sta think
        lda #0
        sta temp1
        sta temp1+1
yw_2    lda #SH_YLEFT1
        jsr xsign
        bmi yw_3
        beq yw_3
        lda #SH_YRIGHT1
        bne yw_4
yw_3    lda #SH_YLEFT1
yw_4    sta shape
        jsr anim2
        jsr gravity
        jsr move_obon
turn60  sta block                   ; walls turn it round at 60
        and #BLOCK_RIGHT
        beq yw_5
        lda #<-60
        sta xspd
        lda #>-60
        sta xspd+1
yw_5    lda block
        and #BLOCK_LEFT
        beq yw_x
        lda #60
        sta xspd
        lda #0
        sta xspd+1
yw_x    rts

; shape += (inttime >> 4) & 1
anim2   lda inttime
        lsr @
        lsr @
        lsr @
        lsr @
        and #1
        clc
        adc shape
        sta shape
        rts

; A = (inttime >> 5) & 3
anim4   lda inttime
        lsr @
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
        rts

; temp1 += tics
t1_tics lda temp1
        clc
        adc #TICS
        sta temp1
        bcc tt_x
        inc temp1+1
tt_x    rts

; xspeed = +-60 towards Keen (objlist[0].x): + if x < Keen's
towards60
        lda kx
        cmp OB_X
        lda kx+1
        sbc OB_X1
        lda kx+2
        sbc OB_X2
        lda #<60
        ldx #>60
        bcc tw60_1
        lda #<-60
        ldx #>-60
tw60_1  sta xspd
        stx xspd+1
        rts

th_ystand
        lda #0
        sta xspd
        sta xspd+1
        jsr anim4
        clc
        adc #SH_YSTAND1
        sta shape
        jsr t1_tics
        lda temp1+1                 ; >= 200: walk towards Keen
        bne ys_1
        lda temp1
        cmp #200
        bcc ys_2
ys_1    jsr towards60
        lda #T_YWALK
        sta think
ys_2    jsr gravity
        jmp move_obon

th_ystun
        lda #SH_YSTUN1
        sta shape
        jsr anim2
        jsr t1_tics
        lda temp1+1                 ; >= 800: up again
        cmp #>800
        bcc yt_1
        bne yt_0
        lda temp1
        cmp #<800
        bcc yt_1
yt_0    lda #0
        sta temp1
        sta temp1+1
        lda #T_YSTAND
        sta think
yt_1    lda #0
        sta xspd
        sta xspd+1
        jsr gravity
        jmp move_obon

; ===========================================================================
;  Gargs
; ===========================================================================
th_gwalk
        lda yspd                    ; not in the air, not running: may stop
        ora yspd+1
        bne gw_1
        lda xspd+1                  ; -220 < xspeed < 220
        bmi gw_n
        bne gw_1
        lda xspd
        cmp #220
        bcs gw_1
        bcc gw_r
gw_n    cmp #$FF
        bne gw_1
        lda xspd
        cmp #<-219
        bcc gw_1
gw_r    jsr rnd
        cmp #TICS
        bcs gw_1
        lda #T_GSTAND
        sta think
        lda #0
        sta temp1
        sta temp1+1
gw_1    jsr xsign
        bmi gw_2
        beq gw_2
        lda #SH_GRIGHT1
        bne gw_3
gw_2    lda #SH_GLEFT1
gw_3    sta shape
        jsr anim2
        jsr gravity
        jsr move_obon
        jsr turn60
        lda block
        and #BLOCK_DOWN
        beq gw_4
        lda #0                      ; on the ground: may jump again
        sta temp1
        sta temp1+1
        rts
gw_4    lda temp1                   ; running (|xspeed| = 220), not jumping yet
        ora temp1+1
        bne gw_x
        lda xspd+1
        bmi gw_5
        bne gw_x
        lda xspd
        cmp #220
        bne gw_x
        beq gw_6
gw_5    cmp #$FF
        bne gw_x
        lda xspd
        cmp #<-220
        bne gw_x
gw_6    lda #1
        sta temp1
        lda #<-200
        sta yspd
        lda #>-200
        sta yspd+1
gw_x    rts

th_gstand
        lda #0
        sta xspd
        sta xspd+1
        jsr anim4
        clc
        adc #SH_GSTAND1
        sta shape
        jsr t1_tics
        jsr gravity
        jsr move_obon
        lda temp1+1                 ; >= 80: off towards Keen
        bne gs_1
        lda temp1
        cmp #80
        bcs gs_1
        rts
gs_1    lda ky+1                    ; y + 8 px == Keen's y: run
        clc
        adc #8
        sta tmp
        lda ky+2
        adc #0
        sta tmp+1
        lda ky
        cmp OB_Y
        bne gs_walk
        lda tmp
        cmp OB_Y1
        bne gs_walk
        lda tmp+1
        cmp OB_Y2
        bne gs_walk
        lda #220
        bne gs_2
gs_walk lda #60
gs_2    sta xspd
        lda #0
        sta xspd+1
        lda OB_X                    ; x > Keen's x: the other way
        cmp kx
        lda OB_X1
        sbc kx+1
        lda OB_X2
        sbc kx+2
        bcs gs_3
        lda #0
        sec
        sbc xspd
        sta xspd
        lda #0
        sbc #0
        sta xspd+1
gs_3    lda #T_GWALK
        sta think
        rts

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

; ===========================================================================
;  contacts (X = ob, Y = hit; both kept)
; ===========================================================================
; KeenContact
keen_contact
        lda OB_CLS,y
        cmp #CL_YORP
        beq kc_yorp
        cmp #CL_GARG
        jne kc_more
kc_hurt jmp hurt_keen0
kc_more cmp #CL_VORT
        beq kc_hurt
        cmp #CL_BUTLER
        jeq kc_push
        cmp #CL_TANK
        jeq kc_push
        cmp #CL_ESHOT
        beq kc_eshot
        cmp #CL_ICEBALL
        beq kc_ice
        rts
kc_eshot
        lda OB_THK,x                ; frozen: the shot breaks the ice
        cmp #T_FROZEN
        bne kc_hurt
        lda #0
        sta OB_T1,x
        sta OB_T11,x
        rts
kc_ice  lda #T_FROZEN               ; frozen, carried along by the ice ball
        sta OB_THK,x
        lda OB_XS,y
        sta OB_XS,x
        lda OB_XS1,y
        sta OB_XS1,x
        lda OB_YS,y
        sta OB_YS,x
        lda OB_YS1,y
        sta OB_YS1,x
        lda #<800
        sta OB_T1,x
        lda #>800
        sta OB_T11,x
        lda #S_KEENSICLE
        jmp play_snd
kc_yorp lda OB_THK,y                ; stunned Yorps don't matter
        cmp #T_YSTUN
        bne kc_y1
        rts
kc_y1   lda OB_YS1,x                ; Keen not falling: pushed
        bmi kc_push
        ora OB_YS,x
        beq kc_push
        lda OB_Y,x                  ; Keen's y + 8 px > Yorp's y: pushed
        sta tmp24
        lda OB_Y1,x
        clc
        adc #8
        sta tmp24+1
        lda OB_Y2,x
        adc #0
        sta tmp24+2
        lda OB_Y,y
        cmp tmp24
        lda OB_Y1,y
        sbc tmp24+1
        lda OB_Y2,y
        sbc tmp24+2
        bcc kc_push
        lda #T_YSTUN                ; landed on it: stunned
        sta OB_THK,y
        lda #0
        sta OB_T1,y
        sta OB_T11,y
        sta OB_YS,x
        sta OB_YS1,x
        lda #T_WALK
        sta OB_THK,x
        lda #S_YORPBOP
        jmp play_snd
kc_push lda #S_YORPBUMP
        jsr play_snd
        lda #0
        sta OB_YS,x
        sta OB_YS1,x
        lda OB_XS1,y                ; Yorp moving right: Keen goes right
        bmi kc_p1
        ora OB_XS,y
        beq kc_p1
        lda #240
        sta OB_XS,x
        lda #0
        sta OB_XS1,x
        rts
kc_p1   lda #<-240
        sta OB_XS,x
        lda #>-240
        sta OB_XS1,x
        rts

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

; YorpContact / GargContact: a shot kills it
enemy_contact
        lda OB_CLS,y
        cmp #CL_SHOT
        beq ec_hit
        cmp #CL_ESHOT
        beq ec_hit
        rts
ec_hit  lda #0
        sta OB_T1,x
        sta OB_T11,x
        sta OB_T21,x
        lda #2
        sta OB_T2,x
        lda OB_CON,x
        cmp #C_GARG
        bne ec_y
        lda #S_GARGSCREAM
        jsr play_snd
        lda #SH_GCORPSE
        bne ec_1
ec_y    lda #S_YORPSCREAM
        jsr play_snd
        lda #SH_YCORPSE
ec_1    sta OB_SHP,x
        lda #T_DYING
        sta OB_THK,x
        lda #C_NULL
        sta OB_CON,x
        lda #<-80
        sta OB_YS,x
        lda #>-80
        sta OB_YS1,x
        rts

; ---- RAM (main) is declared in keengame.inc; these live with the bank code
