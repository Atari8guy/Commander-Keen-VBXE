; ===========================================================================
;  actors.inc - the Grunt, Youth, Ball, Jack, platforms and turrets, Keen riding
;  and stunned (logic bank). Grunts and Youths follow the same rules as in Episode 2, but enemy
;  shots don't kill a Youth.
;
;  From the reconstructed Keen 3 v1.31 source (GPL v2): KEEN3ACT.C
;  SpawnGrunt .. SpawnTurretS, GruntWalk/Jump/Stand, YouthWalk/Jump, BallThink,
;  JackThink, TurretE/SThink, PlatformThink/Turn, KeenFrozen, the contact routines;
;  KEENACTS.C KeenContact and RideObj.
; ===========================================================================
T_GWALK     = 13
T_GJUMP     = 14
T_GSTAND    = 15
T_YWALK     = 16
T_YJUMP     = 17
T_PMOVE     = 18
T_PTURN     = 19
T_FROZEN    = 20
T_BALL      = 21
T_JACK      = 22

C_GRUNT     = 3                     ; the two that a shot kills
C_YOUTH     = 4

SH_SICLE1   = 28
SH_MELT     = 30
SH_YLEFT1   = 47
SH_YRIGHT1  = 51
SH_YDIE1    = 55
SH_GLEFT1   = 63
SH_GRIGHT1  = 67
SH_GSTAND1  = 71
SH_GJUMPL   = 73
SH_GJUMPR   = 74
SH_GDIE1    = 75
SH_TSHOT    = 103                   ; TANKSHOT, VTANKSHOT
SH_PLAT1    = 107
SH_BALL     = 109
SH_JACK1    = 110

; ---- spawning (by info value 1-18; a class of 0: none) ----------
; class $80+: a turret, an invisible object of that type
sp_cls  dta 0, CL_GRUNT, CL_YOUTH, CL_WOMAN, CL_MEEP, CL_NINJA, CL_FOOB, CL_BALL, CL_JACK, CL_PLATFORM, CL_PLATFORM, CL_GRUNT
        dta CL_SPARK, CL_HEART, $80+P_TURE, $80+P_TURS, $80+P_ARM, $80+P_FOOT, $80+P_FOOT
sp_thk  dta 0, T_GWALK, T_YWALK, T_WWALK, T_MWALK, T_NSTAND, T_FWALK, T_BALL, T_JACK, T_PMOVE, T_PMOVE, T_GWALK, T_SPARK, T_HEART, 0, 0, 0, 0, 0
sp_con  dta 0, C_GRUNT, C_YOUTH, C_WOMAN, C_MEEP, C_NINJA, C_FOOB, 0, 0, C_NULL, C_NULL, C_GRUNT, C_SPARK, C_HEART, 0, 0, 0, 0, 0
sp_shp  dta 0, SH_GSTAND1, SH_YLEFT1, SH_WOMANL1, SH_MEEPL1, SH_NINJAL1, SH_FOOBL1, SH_BALL, SH_JACK1, SH_PLAT1, SH_PLAT1, SH_GSTAND1, SH_SPARK1, SH_SPARK1, 0, 0, 0, 0, 0
sp_xs   dta 0, 90, 250, 50, 65, 1, 50, 0, 0, 75, 0, 90, 0, 0, 0, 0, 0, 0, 0
sp_hp   dta 5, 0, 4                 ; hits: Woman 5, (Meep 1), Ninja 4; 0 is 1 too
spawn_actor
        ldy stype
        lda sp_cls,y
        beq spa_x0
        bpl spa_1
        and #$7F                    ; SpawnTurretE, SpawnTurretS
        pha
        jsr find_free_pobj
        pla
        bcc spa_x0
        sta po_type,x
        lda sptx
        sta po_x,x
        lda spty
        sta po_y,x
        lda stype                   ; 16 an arm, 17 the left foot, 18 the right one
        sbc #16                     ; (C=1)
        bcc spa_x0
        beq spa_ar
        asl @
        sbc #2                      ; (C=0: 1 -> -1, 2 -> 1)
        sta po_t3,x
        bne spa_t1
spa_ar  lda #15
        sta po_t3,x
        lda #1
spa_t1  sta po_t1,x
spa_x0  rts
spa_1   jsr find_free
        bcs spa_2
        rts
spa_2   lda sp_cls,y
        sta OB_CLS,x
        lda sp_thk,y
        sta OB_THK,x
        lda sp_con,y
        sta OB_CON,x
        lda sp_shp,y
        sta OB_SHP,x
        lda sp_xs,y
        sta OB_XS,x
        cpy #6
        bcs spa_2a
        cpy #3
        bcc spa_2a
        lda sp_hp-3,y
        sta OB_HP,x
spa_2a  lda #0
        cpy #4                      ; Meep: 8 pixels down
        bne spa_2b
        lda #8
spa_2b  jsr spawn_xy
        lda stype
        cmp #9
        bne spa_3
        lda OB_Y1,x                 ; platform: y - 4 px
        sec
        sbc #4
        sta OB_Y1,x
        lda OB_Y2,x
        sbc #0
        sta OB_Y2,x
        rts
spa_3   cmp #10
        bne spa_4
        lda #75                     ; SpawnPlatformY
        sta OB_YS,x
        rts
spa_4   cmp #7
        beq spa_b
        cmp #8
        beq spa_b
        jsr kx_ge                   ; Grunt, Youth: towards Keen (his old x if he
        bcs spa_x                   ; isn't spawned yet, as in the original)
        lda #0                      ; x > Keen's: to the left
        sec
        sbc OB_XS,x
        sta OB_XS,x
        lda #$FF
        sta OB_XS1,x
spa_x   rts
spa_b   jsr kx_ge                   ; Ball, Jack: towards him both ways
        jsr sp_400
        sta OB_XS,x
        tya
        sta OB_XS1,x
        lda OB_Y
        cmp OB_Y,x
        lda OB_Y1
        sbc OB_Y1,x
        lda OB_Y2
        sbc OB_Y2,x
        bit OB_Y2                   ; (after a death his old y can be above the map)
        bpl spa_b1
        clc
spa_b1  jsr sp_400
        sta OB_YS,x
        tya
        sta OB_YS1,x
        rts
; C=1 if Keen's x >= slot X's
kx_ge   lda OB_X
        cmp OB_X,x
        lda OB_X1
        sbc OB_X1,x
        lda OB_X2
        sbc OB_X2,x
        rts
; A, Y = 400 (C=1) or -400
sp_400  lda #<400
        ldy #>400
        bcs s4_x
        lda #<-400
        ldy #>-400
s4_x    rts

; ---- helpers ---------------------------------------------------------------
; shape = A + ((inttime >> 4) & 3)
shape4  sta shape
        lda inttime
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
sh_add  clc
        adc shape
        sta shape
        rts
; shape = A + ((inttime >> 5) & 1)
shape2  sta shape
        lda inttime
        and #$20
        beq sh_add
        lda #1
        bne sh_add

; A = -Rnd(300 / 400) into yspeed (X/A = max hi/lo)
neg_rnd sta rmax
        stx rmax+1
        lda #$FF
        sta rmask
        lda #1
        sta rmask+1
        jsr rnd_gen
        lda #0
        sec
        sbc rv
        sta yspd
        lda #0
        sbc rv+1
        sta yspd+1
        rts

; the walls turn it round: block in A, speed in X (90 or 250)
turn_x  sta block
        and #BLOCK_RIGHT
        beq tn_1
        stx amt
        lda #0
        sec
        sbc amt
        sta xspd
        lda #$FF
        sta xspd+1
tn_1    lda block
        and #BLOCK_LEFT
        beq tn_x
        stx xspd
        lda #0
        sta xspd+1
tn_x    rts

; ===========================================================================
;  Vorticon Grunt
; ===========================================================================
th_gwalk
        jsr xsign
        cmp #1
        lda #SH_GLEFT1
        bcc gw_1                    ; 0
        ldx xspd+1
        bmi gw_1
        lda #SH_GRIGHT1
gw_1    jsr shape4
        jsr rnd                     ; RndT() < tics*2 && lightson
        cmp #TICS*2
        bcs gw_2
        lda #<300
        ldx #>300
        jsr neg_rnd
        lda #T_GJUMP
        sta think
        bne gw_3
gw_2    jsr rnd                     ; 90 <-> 120, -90 <-> -120
        cmp #TICS*2
        bcs gw_3
        lda xspd
        ldx #3
gw_l    cmp gw_from,x
        bne gw_n
        lda xspd+1
        cmp gw_hi,x
        bne gw_3
        lda gw_to,x
        sta xspd
        jmp gw_3
gw_n    dex
        bpl gw_l
gw_3    jsr gravity
        jsr move_obon
        ldx #90
        jsr turn_x
        lda block
        and #BLOCK_DOWN
        bne gw_x
        lda #T_GJUMP
        sta think
gw_x    rts
gw_from dta <-90,<-120,90,120
gw_to   dta <-120,<-90,120,90
gw_hi   dta $FF,$FF,0,0

th_gjump
        ldy #SH_GJUMPR
        jsr xsign
        cmp #1
        bne gj_1
        dey                         ; SH_GJUMPL
gj_1    sty shape
        jsr gravity
        jsr move_obon
        ldx #90
        jsr turn_x
        lda block
        and #BLOCK_DOWN
        beq gj_x
        lda #T_GSTAND
        sta think
        lda #0
        sta temp1
        sta temp1+1
gj_x    rts

th_gstand
        lda #0
        sta xspd
        sta xspd+1
        lda inttime                 ; STAND1 + ((inttime >> 5) & 3)
        asl @
        rol @
        rol @
        rol @
        and #3
        clc
        adc #SH_GSTAND1
        sta shape
        jsr t1_tics
        lda temp1
        cmp #80
        bcc gs_1
        lda #90                     ; walk towards Keen
        sta xspd
        lda OB_X
        cmp kx
        lda OB_X1
        sbc kx+1
        lda OB_X2
        sbc kx+2
        bcs gs_2
        lda #<-90
        sta xspd
        lda #$FF
        sta xspd+1
gs_2    lda #T_GWALK
        sta think
gs_1    jsr gravity
        jmp move_obon

; ===========================================================================
;  Youth
; ===========================================================================
th_ywalk
        ldy #SH_YLEFT1
        jsr xsign
        cmp #1
        bne yw_1
        ldy #SH_YRIGHT1
yw_1    tya
        jsr shape4
        jsr rnd                     ; RndT() < tics*3: jump
        cmp #TICS*3
        bcs yw_2
        lda #<400
        ldx #>400
        jsr neg_rnd
        lda #T_YJUMP
        sta think
yw_2    jsr gravity
        jsr move_obon
        ldx #250
        jsr turn_x
        lda block
        and #BLOCK_DOWN
        bne yw_x
        lda #T_YJUMP
        sta think
yw_x    rts

th_yjump
        ldy #SH_YLEFT1+3
        jsr xsign
        cmp #1
        bne yj_1
        ldy #SH_YRIGHT1+3
yj_1    sty shape
        jsr gravity
        jsr move_obon
        ldx #250
        jsr turn_x
        lda block
        and #BLOCK_DOWN
        beq yj_x
        lda #T_YWALK
        sta think
yj_x    rts

; ===========================================================================
;  moving platform
; ===========================================================================
th_pmove
        lda #SH_PLAT1
        jsr shape2
        jsr move_obon
        sta block
        ldx #75
        ldy #0
        lsr @                       ; BLOCK_LEFT
        bcs pm_1
        and #BLOCK_RIGHT/2
        beq pm_2
        ldx #<-75
        dey
pm_1    stx temp2                   ; the speed after the turn
        sty temp2+1
        lda #0
        sta temp3
        sta temp3+1
        sta xspd
        sta xspd+1
        jsr pm_turn
pm_2    lda block
        and #BLOCK_UP
        beq pm_3
        lda #75
        sta temp3
        lda #0
        sta temp3+1
        sta temp2
        sta temp2+1
        sta yspd
        sta yspd+1
pm_turn lda #0
        sta temp1
        sta temp1+1
        lda #T_PTURN
        sta think
        rts
pm_3    lda block                   ; at the bottom it goes back up at once
        and #BLOCK_DOWN
        beq pm_x
        lda #<-75
        sta yspd
        lda #>-75
        sta yspd+1
pm_x    rts

th_pturn
        jsr t1_tics
        lda temp1
        cmp #76
        bcc pn_x
        lda temp2
        sta xspd
        lda temp2+1
        sta xspd+1
        lda temp3
        sta yspd
        lda temp3+1
        sta yspd+1
        lda #T_PMOVE
        sta think
pn_x    rts

; ===========================================================================
;  Ball and Jack: straight on, back from every wall
; ===========================================================================
th_jack lda inttime                 ; JACK1 + ((inttime >> 3) & 3)
        lsr @
        lsr @
        lsr @
        and #3
        clc
        adc #SH_JACK1
        sta shape
th_ball jsr move_obon
        sta block
        and #BLOCK_LEFT+BLOCK_RIGHT
        beq bj_1
        and #BLOCK_LEFT             ; (one of them at most)
        cmp #1
        jsr sp_400
        sta xspd
        sty xspd+1
bj_1    lda block
        and #BLOCK_UP+BLOCK_DOWN
        beq bj_x
        cmp #BLOCK_UP               ; (8; DOWN is 2)
        jsr sp_400
        sta yspd
        sty yspd+1
bj_x    rts

; ===========================================================================
;  turrets: a shot every 400 tics, on screen or not (pobj X, type in A)
; ===========================================================================
turret_think
        sta stype
        lda po_t1,x
        clc
        adc #TICS
        sta po_t1,x
        bcc tu_0
        inc po_t1h,x
tu_0    lda po_t1,x
        cmp #<400
        lda po_t1h,x
        sbc #>400
        bcc tu_x
        sta po_t1h,x
        lda po_t1,x
        sbc #<400                   ; (C=1)
        sta po_t1,x
        lda po_x,x
        sta sptx
        lda po_y,x
        sta spty
        lda #S_TANKFIRE
        jsr play_snd
        jsr find_free
        bcc tu_x
        lda #CL_ESHOT
        sta OB_CLS,x
        lda #T_SHOT                 ; (TankShotThink is the same as ShotThink)
        sta OB_THK,x
        lda stype
        cmp #P_TURS
        beq tu_s
        lda #SH_TSHOT               ; to the right, 3 pixels down
        sta OB_SHP,x
        lda #<400
        sta OB_XS,x
        lda #>400
        sta OB_XS1,x
        lda #3
        jmp spawn_xy
tu_s    lda #SH_TSHOT+1             ; down, 4 pixels to the right
        sta OB_SHP,x
        lda #<400
        sta OB_YS,x
        lda #>400
        sta OB_YS1,x
        lda #0
        jsr spawn_xy
        lda OB_X1,x                 ; (a tile's x: no carry)
        ora #4
        sta OB_X1,x
tu_x    rts

; ===========================================================================
;  Keen stunned by a Youth
; ===========================================================================
th_frozen
        lda #SH_SICLE1
        jsr shape2
        lda temp1
        sec
        sbc #TICS
        sta temp1
        lda temp1+1
        sbc #0
        sta temp1+1
        bpl fz_1
        lda #SH_MELT
        sta shape
        lda temp1                   ; < -40: up again
        cmp #<-40
        bcs fz_1
        lda #T_WALK
        sta think
fz_1    lda #3
        jsr friction
        jsr gravity
        jsr move_obon
        jmp borders

; ===========================================================================
;  contacts (X = the object, Y = what it touches)
; ===========================================================================
; Grunt, Youth (A = C_GRUNT..): Keen's shots kill; enemy shots only Grunts
; Woman, Meep, Ninja: Keen's shots, after enough hits. Foob: both, and Keen himself.
die_shp dta SH_GDIE1, SH_YDIE1, SH_WOMDIE1, SH_MEEPDIE1, SH_NINDIE1, SH_FOOBDIE1
actor_contact
        cmp #C_WSHOT
        beq wshot_contact
        bcc ac_0
        jmp mach_contact            ; a spark, the heart
ac_0
        sta ctmp
        lda OB_CLS,y
        cmp #CL_SHOT
        beq ac_1
        cmp #CL_KEEN
        beq ac_fo
        cmp #CL_ESHOT
        bne ac_x
        lda ctmp
        cmp #C_GRUNT
        beq ac_1
ac_fo    lda ctmp
        cmp #C_FOOB
        bne ac_x
ac_1    lda OB_HP,x
        beq ac_2
        dec OB_HP,x
        bne ac_x
ac_2    lda #2
        sta OB_T2,x
        ldy ctmp
        lda #S_VORTSCREAM
        cpy #C_FOOB
        bne ac_3
        inc OB_T2,x                 ; (three pictures)
        lda #S_YORPSCREAM
ac_3    jsr play_snd
        lda die_shp-C_GRUNT,y
        sta OB_SHP,x
        lda #0
        sta OB_T1,x
        sta OB_T11,x
        sta OB_T21,x
        lda #C_NULL
        sta OB_CON,x
        lda #T_DYING
        sta OB_THK,x
ac_x    rts
; WomanShotContact: a splash on anything but Women and the dead
wshot_contact
        lda OB_CLS,y
        cmp #CL_WOMAN
        beq ac_x
        cmp #CL_DEAD
        beq ac_x
        jmp shc_go

; KeenContact (Keen is slot 0 and always X)
keen_contact
        lda OB_CLS,y
        cmp #CL_BALL
        beq ride
        cmp #CL_PLATFORM
        beq ride
        cmp #CL_YOUTH
        beq kc_youth
        cmp #CL_GRUNT
        beq kc_hurt
        cmp #CL_NINJA
        beq kc_hurt
        cmp #CL_JACK
        beq kc_hurt
        cmp #CL_WAVE
        beq kc_hurt
        cmp #CL_ESHOT
        bne kc_x
kc_hurt lda ankht                   ; (HurtKeen: not with an Ankh)
        ora ankht+1
        bne kc_x
        jmp hurt_keen0
kc_youth
        lda ankht
        ora ankht+1
        bne kc_x
        lda OB_THK
        cmp #T_FROZEN
        beq kc_x
        lda #T_FROZEN               ; stunned, knocked along by the Youth
        sta OB_THK
        lda OB_XS,y
        sta OB_XS
        lda OB_XS1,y
        sta OB_XS1
        lda OB_YS,y
        sta OB_YS
        lda OB_YS1,y
        sta OB_YS1
        lda #<400
        sta OB_T1
        lda #>400
        sta OB_T11
kc_x    rts

; ---- RideObj: Keen (slot 0) and a solid object (slot Y) ----------------------
ride    sty rdp
        ldx #0
        jsr ob_load
        ldy rdp
        lda OB_Y,y                  ; dymove, yinto: seen from above or below
        cmp ky
        lda OB_Y1,y
        sbc ky+1
        lda OB_Y2,y
        sbc ky+2
        bcs rd_ab
        lda OB_YM,y                 ; it is higher: ymove(it) - ymove(Keen) + 2
        sec
        sbc ymv
        sta rdd
        lda OB_YM1,y
        sbc ymv+1
        sta rdd+1
        lda OB_BT,y                 ; its bottom - Keen's top + 1
        sec
        sbc kt
        sta rdi
        lda OB_BT1,y
        sbc kt+1
        sta rdi+1
        jmp rd_c
rd_ab   lda ymv
        sec
        sbc OB_YM,y
        sta rdd
        lda ymv+1
        sbc OB_YM1,y
        sta rdd+1
        lda kb                      ; Keen's bottom - its top + 1
        sec
        sbc OB_TP,y
        sta rdi
        lda kb+1
        sbc OB_TP1,y
        sta rdi+1
rd_c    lda rdd
        clc
        adc #2
        sta rdd
        bcc rd_c1
        inc rdd+1
rd_c1   inc rdi
        bne rd_c2
        inc rdi+1
rd_c2   lda #0
        sta xmv
        sta xmv+1
        sta ymv
        sta ymv+1
        lda rdd                     ; dymove >= yinto: it was a vertical meeting
        cmp rdi
        lda rdd+1
        sbc rdi+1
        bvc rd_c3
        eor #$80
rd_c3   bpl rd_v
        jmp rd_side

rd_v    lda ky                      ; its y > Keen's: he stands on it
        cmp OB_Y,y
        lda ky+1
        sbc OB_Y1,y
        lda ky+2
        sbc OB_Y2,y
        bcs rd_head
        lda OB_XM,y
        sta xmv
        lda OB_XM1,y
        sta xmv+1
        lda #<-128                  ; ymove = -yinto - half a pixel
        sec
        sbc rdi
        sta ymv
        lda #>-128
        sbc rdi+1
        sta ymv+1
        lda think
        cmp #T_JUMP
        bne rd_v1
        lda #T_WALK
        sta think
        beq rd_v2                   ; (T_WALK = 0)
rd_v1   cmp #T_POGOA
        bne rd_v2
        lda #T_POGOG
        sta think
        lda xspd
        sta temp2
        lda xspd+1
        sta temp2+1
        lda #0
        sta temp1
        sta temp1+1
        sta xspd
        sta xspd+1
rd_v2   lda #1                      ; riding
        sta temp4
        lda #0
        sta temp4+1
        lda OB_YS,y
        sta yspd
        lda OB_YS1,y
        sta yspd+1
        bpl rd_v3
        lda yspd                    ; upwards: half of it (/ 2 rounds to 0)
        clc
        adc #1
        sta yspd
        lda yspd+1
        adc #0
        cmp #$80
        ror @
        sta yspd+1
        ror yspd
rd_v3   jmp rd_go

rd_head lda rdi                     ; it is on his head: down
        sta ymv
        lda rdi+1
        sta ymv+1
        lda yspd                    ; yspeed at least its own
        cmp OB_YS,y
        lda yspd+1
        sbc OB_YS1,y
        bvc rd_h1
        eor #$80
rd_h1   bpl rd_v3
        lda OB_YS,y
        sta yspd
        lda OB_YS1,y
        sta yspd+1
        jmp rd_go

rd_side lda OB_X,y                  ; pushed sideways
        cmp kx
        lda OB_X1,y
        sbc kx+1
        lda OB_X2,y
        sbc kx+2
        bcs rd_r
        lda OB_R,y                  ; it is to the left: xinto = right - left + 1
        sec
        sbc kl
        sta rdi
        lda OB_R1,y
        sbc kl+1
        sta rdi+1
rd_pr   lda rdi                     ; Keen to the right
        clc
        adc #1
        sta xmv
        lda rdi+1
        adc #0
        sta xmv+1
        lda xspd                    ; xspeed at least its own
        cmp OB_XS,y
        lda xspd+1
        sbc OB_XS1,y
        bvc rd_p1
        eor #$80
rd_p1   bpl rd_go
rd_cpx  lda OB_XS,y
        sta xspd
        lda OB_XS1,y
        sta xspd+1
        jmp rd_go
rd_r    lda kr
        sec
        sbc OB_L,y
        sta rdi
        lda kr+1
        sbc OB_L1,y
        sta rdi+1
        lda OB_X,y                  ; the same x: Keen goes right after all
        cmp kx
        bne rd_r1
        lda OB_X1,y
        cmp kx+1
        bne rd_r1
        lda OB_X2,y
        cmp kx+2
        beq rd_pr
rd_r1   lda rdi                     ; Keen to the left: -(xinto + 1)
        eor #$FF
        sta xmv
        lda rdi+1
        eor #$FF
        sta xmv+1
        lda OB_XS,y                 ; xspeed at most its own
        cmp xspd
        lda OB_XS1,y
        sbc xspd+1
        bvc rd_r2
        eor #$80
rd_r2   bmi rd_cpx

rd_go   jsr clip
        ADD24S kx, xmv
        ADD24S ky, ymv
        jsr hitbox
        ldx #0
        jsr ob_save
        lda kr                      ; the collision loop's copy of his right edge
        sta cq_r
        lda kr+1
        sta cq_r+1
        lda kr+2
        sta cq_r+2
        jmp scroll
