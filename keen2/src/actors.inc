; ===========================================================================
;  actors.inc - Episode 2's Grunt, Youth, Scrub and platform, Keen riding and
;  stunned (logic bank)
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEEN2ACT.C
;  SpawnGrunt .. SpawnPlatformX, GruntWalk/Jump/Stand, YouthWalk/Jump,
;  ScrubWalk*/Fall, PlatformMove/Turn, KeenFrozen, the contact routines;
;  KEENACTS.C KeenContact and RideObj.
; ===========================================================================
T_GWALK     = 13
T_GJUMP     = 14
T_GSTAND    = 15
T_YWALK     = 16
T_YJUMP     = 17
T_SCRUB     = 18                    ; + 0 left, 1 down, 2 right, 3 up
T_SCFALL    = 22
T_PMOVE     = 23
T_PTURN     = 24
T_FROZEN    = 25

C_GRUNT     = 3                     ; the three that a shot kills
C_YOUTH     = 4
C_SCRUB     = 5

SH_SICLE1   = 28
SH_MELT     = 31
SH_YLEFT1   = 48
SH_YRIGHT1  = 52
SH_YDIE1    = 56
SH_GLEFT1   = 74
SH_GRIGHT1  = 78
SH_GSTAND1  = 82
SH_GJUMPL   = 84
SH_GJUMPR   = 85
SH_GDIE1    = 86
SH_SCRUBL1  = 102
SH_SCRUBU1  = 104
SH_SCRUBR1  = 106
SH_SCRUBD1  = 108
SH_SCSHOT   = 110
SH_PLAT1    = 126

; ---- spawning (by info value 1-7) --------------------------------------------
sp_cls  dta 0, CL_GRUNT, CL_YOUTH, CL_ELITE, CL_SCRUB, CL_GUARD, CL_PLATFORM, CL_SPARK
sp_thk  dta 0, T_GWALK, T_YWALK, T_EWALK, T_SCRUB, T_UMOVE, T_PMOVE, T_SPARK
sp_con  dta 0, C_GRUNT, C_YOUTH, C_ELITE, C_SCRUB, C_NULL, C_NULL, C_SPARK
sp_shp  dta 0, SH_GSTAND1, SH_YLEFT1, SH_ELEFT1, SH_SCRUBL1, SH_USTAND1, SH_PLAT1, SH_SPARK1
sp_xs   dta 0, 90, 250, 100, 0, 100, 75, 0
spawn_actor
        ldy stype
        lda sp_cls,y
        bne spa_1
        rts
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
        lda #0
        jsr spawn_xy
        lda stype
        cmp #6
        bne spa_3
        lda OB_Y1,x                 ; platform: y - 4 px
        sec
        sbc #4
        sta OB_Y1,x
        lda OB_Y2,x
        sbc #0
        sta OB_Y2,x
        rts
spa_3   cmp #4
        bcs spa_x                   ; 1-3: towards Keen (his old x if he isn't
        lda OB_X                    ; spawned yet, as in the original)
        cmp OB_X,x
        lda OB_X1
        sbc OB_X1,x
        lda OB_X2
        sbc OB_X2,x
        bcs spa_x
        lda #0                      ; x > Keen's: to the left
        sec
        sbc OB_XS,x
        sta OB_XS,x
        lda #$FF
        sta OB_XS1,x
spa_x   rts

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
        lda lightson
        beq gw_2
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
;  Scrub: the four walks (left on floors, down, right on ceilings, up) are
;  the same routine a quarter turn apart
; ===========================================================================
scr_shp dta SH_SCRUBL1, SH_SCRUBD1, SH_SCRUBR1, SH_SCRUBU1
scr_xs  dta <-80, 80, 80, <-80
scr_xsh dta $FF, 0, 0, $FF
scr_ys  dta 80, 80, <-80, <-80
scr_ysh dta 0, 0, $FF, $FF
scr_off dta 4, 4, <-4, <-4              ; first step towards the wall: 4 px
scr_frt dta BLOCK_LEFT, BLOCK_DOWN, BLOCK_RIGHT, BLOCK_UP
scr_sup dta BLOCK_DOWN, BLOCK_RIGHT, BLOCK_UP, BLOCK_LEFT

th_scrub
        lda think
        sec
        sbc #T_SCRUB
        sta sdir
        tay
        lda scr_shp,y
        jsr shape2
        ldy sdir
        lda scr_xs,y
        sta xspd
        lda scr_xsh,y
        sta xspd+1
        lda scr_ys,y
        sta yspd
        lda scr_ysh,y
        sta yspd+1
        lda temp1
        bne sc_1
        tya                         ; (xmove, ymove are 0 before the think)
        lsr @
        lda scr_off,y
        bcs sc_0
        sta ymv+1                   ; left, right: up or down
        bcc sc_1
sc_0    sta xmv+1                   ; down, up: sideways
sc_1    jsr move_obon
        sta block
        ldy sdir
        and scr_frt,y               ; a wall ahead: climb it
        beq sc_2
        dey
        tya
        jmp sc_turn
sc_2    lda block
        and scr_sup,y
        bne sc_5
        lda temp1
        beq sc_4
        lda sdir                    ; round the edge, 1 px further
        lsr @
        bcs sc_3
        lda ky+1
        ldx #ky-kx
        bne sc_3a
sc_3    ldx #0
sc_3a   lda sdir
        cmp #2
        bcs sc_3m
        inc kx+1,x
        bne sc_3b
        inc kx+2,x
        jmp sc_3b
sc_3m   lda kx+1,x
        bne sc_3n
        dec kx+2,x
sc_3n   dec kx+1,x
sc_3b   iny
        tya
sc_turn and #3
        clc
        adc #T_SCRUB
        sta think
        lda #0
        sta temp1
        rts
sc_4    lda #T_SCFALL
        sta think
sc_5    lda #1
        sta temp1
        rts

th_scfall
        lda #SH_SCRUBL1
        jsr shape2
        lda #0
        sta xspd
        sta xspd+1
        jsr gravity
        jsr move_obon
        and #BLOCK_DOWN
        beq sf_x
        lda #T_SCRUB
        sta think
        lda #0
        sta temp1
sf_x    rts

; ===========================================================================
;  moving platform
; ===========================================================================
th_pmove
        lda #SH_PLAT1
        jsr shape2
        jsr move_obon
        ldx #75
        ldy #0
        lsr @                       ; BLOCK_LEFT
        bcs pm_1
        and #BLOCK_RIGHT/2
        beq pm_x
        ldx #<-75
        dey
pm_1    stx temp2
        sty temp2+1
        lda #0
        sta temp1
        sta temp1+1
        sta xspd
        sta xspd+1
        lda #T_PTURN
        sta think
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
        lda #T_PMOVE
        sta think
pn_x    rts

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
; Grunt, Youth, Scrub (A = C_GRUNT..): any shot kills
die_shp dta SH_GDIE1, SH_YDIE1, SH_SCSHOT, SH_EDIE1
actor_contact
        cmp #C_ELITE
        bcc ac_0
        jmp ray_contact
ac_0
        sta ctmp
        lda OB_CLS,y
        cmp #CL_SHOT
        beq ac_1
        cmp #CL_ESHOT
        bne ac_x
ac_1    lda ctmp
        cmp #C_SCRUB
        beq ac_2                    ; (a Scrub dies quietly)
        lda #S_VORTSCREAM
        stx sv_x
        jsr play_snd
        ldx sv_x
ac_2    ldy ctmp
        lda die_shp-C_GRUNT,y
        sta OB_SHP,x
        lda #0
        sta OB_T1,x
        sta OB_T11,x
        sta OB_T21,x
        lda #2
        sta OB_T2,x
        lda #C_NULL
        sta OB_CON,x
        lda #T_DYING
        sta OB_THK,x
ac_x    rts

; KeenContact (Keen is slot 0 and always X)
keen_contact
        lda OB_CLS,y
        cmp #CL_SCRUB
        beq ride
        cmp #CL_PLATFORM
        beq ride
        cmp #CL_YOUTH
        beq kc_youth
        cmp #CL_GRUNT
        beq kc_hurt
        cmp #CL_ELITE
        beq kc_hurt
        cmp #CL_GUARD
        beq kc_hurt
        cmp #CL_ESHOT
        bne kc_x
kc_hurt jmp hurt_keen0
kc_youth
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
