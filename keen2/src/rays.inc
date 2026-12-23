; ===========================================================================
;  rays.inc - Elites, Guard Robots, enemy shots, the spark and the Tantalus
;  Ray's break-up, the shaking screen (logic bank)
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEEN2ACT.C EliteWalk
;  .. EliteContact, GuardMove .. GuardStand, SparkThink, SparkContact,
;  ExplodeTile, TantalusExplode; KEENACTS.C SpawnEnemyShot, EnemyShotContact,
;  ToggleSwitch.
; ===========================================================================
T_EWALK     = 26
T_ESHOOT    = 27
T_EJUMP     = 28
T_UMOVE     = 29                    ; (U: the Guard Robot)
T_USHOOT    = 30
T_USTAND    = 31
T_SPARK     = 32

C_ELITE     = 6
C_SPARK     = 7
C_ESHOT     = 8

SH_ELEFT1   = 88
SH_ERIGHT1  = 92
SH_EFIREL   = 96
SH_EFIRER   = 97
SH_EJUMPL   = 98
SH_EJUMPR   = 99
SH_EDIE1    = 100
SH_ULEFT1   = 112
SH_URIGHT1  = 116
SH_USTAND1  = 120
SH_TSHOT    = 123
SH_SPARK1   = 128

LV_RAY      = 19                    ; level header: the tiles of a broken ray
LV_I546     = LV_RAY                ; 546, 547, 548: the broken dome
LV_I506     = LV_RAY+3
LV_I492     = LV_RAY+4
LV_I505     = LV_RAY+5
LV_I549     = LV_RAY+6
LV_I533     = LV_RAY+7

; ===========================================================================
;  Vorticon Elite (temp3 = health)
; ===========================================================================
th_ewalk
        ldy #SH_ELEFT1
        jsr xsign
        cmp #1
        bne yew_1
        ldy #SH_ERIGHT1
yew_1    tya
        jsr shape4
        jsr rnd                     ; RndT() < tics*2 && lightson: jump
        cmp #TICS*2
        bcs yew_2
        lda lightson
        beq yew_2
        lda #<300
        ldx #>300
        jsr neg_rnd
        lda #T_EJUMP
        sta think
        bne yew_5
yew_2    jsr rnd                     ; charge if level with Keen, else walk to him
        cmp #TICS*2
        bcs yew_4
        lda ky                      ; y + 8 px == Keen's y
        cmp OB_Y
        bne yew_s
        lda ky+1
        clc
        adc #8
        tax
        lda ky+2
        adc #0
        cmp OB_Y2
        bne yew_s
        cpx OB_Y1
        bne yew_s
        lda #200
        dta $2C
yew_s    lda #100
        sta xspd
        lda #0
        sta xspd+1
        lda OB_X                    ; x > Keen's: to the left
        cmp kx
        lda OB_X1
        sbc kx+1
        lda OB_X2
        sbc kx+2
        bcs yew_5
        lda #0
        sec
        sbc xspd
        sta xspd
        lda #$FF
        sta xspd+1
        bne yew_5
yew_4    jsr rnd
        cmp #TICS*2
        bcs yew_5
        lda #T_ESHOOT
        sta think
        lda #0
        sta temp1
        sta temp1+1
        sta temp2
        sta temp2+1
yew_5    jsr gravity
        jsr move_obon
        ldx #100
        jsr turn_x
        lda block
        and #BLOCK_DOWN
        bne yew_x
        lda #T_EJUMP
        sta think
yew_x    rts

th_eshoot
        ldy #SH_EFIRER
        lda xspd+1
        bpl yes_1
        dey                         ; SH_EFIREL
yes_1    sty shape
        jsr t1_tics
        lda temp1
        cmp #30
        bcc yew_x
        lda temp2
        bne yes_2
        inc temp2
        lda #0                      ; y - 1 px
        ldx #1
        jsr fire_shot
yes_2    lda temp1
        cmp #51
        bcc yes_x
        lda #T_EWALK
        sta think
yes_x    rts

th_ejump
        ldy #SH_EJUMPR
        jsr xsign
        cmp #1
        bne yej_1
        dey                         ; SH_EJUMPL
yej_1    sty shape
        jsr gravity
        jsr move_obon
        ldx #100
        jsr turn_x
        lda block
        and #BLOCK_DOWN
        beq yes_x
        lda #T_EWALK
        sta think
        rts

; ===========================================================================
;  Guard Robot (nothing hurts it; no gravity)
; ===========================================================================
guard_shape
        ldy #SH_URIGHT1
        jsr xsign
        cmp #1
        bne ygu_1
        ldy #SH_ULEFT1              ; (the names are swapped in the original)
ygu_1    tya
        jmp shape4

th_umove
        jsr guard_shape
        jsr rnd                     ; RndT() < tics: a burst
        cmp #TICS
        bcs yum_1
        lda #T_USHOOT
        sta think
        lda #0
        sta temp1
        sta temp1+1
        sta temp2
        sta temp2+1
yum_1    jsr move_obon
        ldx #100
        ldy #0
        lsr @                       ; BLOCK_LEFT
        bcs yum_2
        and #BLOCK_RIGHT/2
        beq yum_x
        ldx #<-100
        dey
yum_2    stx temp2
        sty temp2+1
        lda #0
        sta temp1
        sta temp1+1
        lda #T_USTAND
        sta think
yum_x    rts

th_ushoot
        jsr guard_shape
        jsr t1_tics
        lda temp1
        cmp #50
        bcc yum_x
        cmp #151
        bcc yuh_1
        lda #T_UMOVE
        sta think
yuh_1    lda temp2                   ; a shot every 24 tics
        clc
        adc #TICS
        sta temp2
        cmp #21
        bcc yum_x
        lda #0
        sta temp2
        ldx #4                      ; y - 4 px
        jmp fire_shot

th_ustand
        jsr t1_tics
        lda temp1
        cmp #51
        bcc yus_1
        lda #T_UMOVE
        sta think
        lda temp2
        sta xspd
        lda temp2+1
        sta xspd+1
yus_1    lda inttime                 ; STAND1 + ((inttime >> 4) & 1)
        lsr @
        lsr @
        lsr @
        lsr @
        and #1
        clc
        adc #SH_USTAND1
        sta shape
        rts

; ---- SpawnEnemyShot(x, y - X px, 350 or -350 as it faces) --------------------
fire_shot
        stx ctmp
        lda #S_TANKFIRE
        jsr play_snd
        jsr find_free
        bcs yfs_0
        rts
yfs_0    stx sv_x
        lda #CL_ESHOT
        sta OB_CLS,x
        lda #T_SHOT
        sta OB_THK,x
        lda #C_ESHOT
        sta OB_CON,x
        lda #SH_TSHOT
        sta OB_SHP,x
        lda kx
        sta OB_X,x
        lda kx+1
        sta OB_X1,x
        lda kx+2
        sta OB_X2,x
        lda ky                      ; the y it is given
        sta OB_Y,x
        lda ky+1
        sec
        sbc ctmp
        sta rdi
        lda ky+2
        sbc #0
        sta rdi+1
        lda rdi                     ; the shot starts 9 px lower
        clc
        adc #9
        sta OB_Y1,x
        lda rdi+1
        adc #0
        sta OB_Y2,x
        lda rdi                     ; the tile row below that y
        lsr @
        lsr @
        lsr @
        lsr @
        sta ttmp
        lda rdi+1
        asl @
        asl @
        asl @
        asl @
        ora ttmp
        tay
        iny
        lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        TILEOF kx
        tay
        ldx sv_x
        lda xspd+1
        bmi yfs_l
        lda #<350                   ; right: the next tile's east wall?
        sta OB_XS,x
        lda #>350
        sta OB_XS1,x
        iny
        lda (gp),y
        tay
        lda tflag,y
        and #4
        bne yfs_wall
        rts
yfs_l    lda #<-350                  ; left: this tile's west wall?
        sta OB_XS,x
        lda #>-350
        sta OB_XS1,x
        lda (gp),y
        tay
        lda tflag,y
        and #16
        bne yfs_wall
        rts
yfs_wall jmp sw_wall                 ; a splash at once (its contact stays)

; ===========================================================================
;  contacts (X = the object, Y = what it touches, A = C_ELITE..)
; ===========================================================================
ray_contact
        beq elite_contact
        cmp #C_SPARK
        beq spark_contact
        lda OB_CLS,y                ; EnemyShotContact
        cmp #CL_GUARD
        beq yrc_x
        cmp #CL_DEAD
        beq yrc_x
        cmp #CL_ELITE
        beq yrc_x
        jmp shc_go
yrc_x    rts

elite_contact
        lda OB_CLS,y
        cmp #CL_SHOT                ; (its friends' shots don't hurt it)
        bne yrc_x
        inc OB_T3,x                 ; the third one kills
        lda OB_T3,x
        cmp #3
        bcc yrc_x
        lda #C_ELITE
        sta ctmp
        jmp ac_1

; SparkContact: any touch saves the city, a shot sets off the ray
spark_contact
        stx sv_x
        sty sv_y
        ldx #7
ysc_c    lda ray_lev,x
        cmp level
        beq ysc_got
        dex
        bpl ysc_c
        bmi ysc_no
ysc_got  lda parts
        ora city_bit,x
        sta parts
ysc_no   ldy sv_y
        lda OB_CLS,y
        cmp #CL_SHOT
        bne yrc_x
        ldx sv_x
        lda #CL_NOTHING
        sta OB_CLS,x
        lda #PTS_PART               ; 10000 points
        jsr give_points
        ldx sv_x
        jsr tile_xy_tab
        jsr find_free_pobj
        bcc yrc_x
        lda #P_TANT
        sta po_type,x
        lda txs
        sta po_x,x
        lda tys
        sta po_y,x
        jsr find_free_pobj
        bcc yrc_x
        lda #P_FLASH
        sta po_type,x
        rts
ray_lev dta 3, 5, 6, 8, 10, 12, 14, 15      ; levels 4, 6, 7, 9, 11, 13, 15, 16
city_bit dta 1, 2, 4, 8, 16, 32, 64, 128    ; London .. Washington D.C.

th_spark
        lda inttime                 ; SPARK1 + ((inttime >> 3) & 3)
        lsr @
        lsr @
        lsr @
        and #3
        clc
        adc #SH_SPARK1
        sta shape
        jmp move_obon               ; (its xspeed is always 0)

; ===========================================================================
;  TantalusExplode (pobj X): a step every 40 tics
; ===========================================================================
tant_think
        lda po_t1,x
        clc
        adc #TICS
        sta po_t1,x
        cmp #40
        bcs tn2_1
        rts
tn2_1   sbc #40
        sta po_t1,x
        inc po_t2,x
        lda po_x,x
        sta btx
        lda po_y,x
        sta bty
        lda po_t2,x
        sta rdp
        cmp #1
        beq tn2_dome
        cmp #4
        bcc tn2_elec
        cmp #7
        bcc tn2_shaft
        cmp #11
        bcc tn2_heat
        lda #P_NOTHING              ; last: static on the city's picture
        sta po_type,x
        ldx #8
tn2_s   stx rdd
        lda st_dx,x
        ldy st_dy,x
        ldx #LV_I533
        jsr ray_tile
        ldx rdd
        dex
        bpl tn2_s
        rts
tn2_dome
        ldx #6                      ; the dome is broken, and the switch
tn2_d   stx rdd
        ldy dm_t,x
        sty rdi
        lda dm_dx,x
        ldy dm_dy,x
        ldx rdi
        jsr ray_tile
        ldx rdd
        dex
        bpl tn2_d
        rts
tn2_elec                            ; 2, 3: the left, the right electrode
        asl @                       ; (2 -> -2, 3 -> 2)
        asl @
        sec
        sbc #10
        ldy #0
        ldx #LV_I492
        jmp explode_tile
tn2_shaft                           ; 4-6: the shaft, y + 3 .. 5
        tay
        dey
        lda #0
        ldx #LV_I505
        jmp explode_tile
tn2_heat                            ; 7-10: the heat panel, a column at a time
        ldy #3
tn2_h   sty rdd
        lda rdp
        sec
        sbc #4
        ldx #LV_I549
        jsr explode_tile
        ldy rdd
        iny
        cpy #6
        bne tn2_h
        rts
dm_dx   dta <-1, 0, 1, <-1, 0, 1, <-3
dm_dy   dta <-1, <-1, <-1, 0, 0, 0, 4
dm_t    dta LV_I143, LV_I143, LV_I143, LV_I546, LV_I546+1, LV_I546+2, LV_I506
st_dx   dta <-7, <-6, <-5, <-7, <-6, <-5, <-7, <-6, <-5
st_dy   dta 2, 2, 2, 3, 3, 3, 4, 4, 4

; SETTILE(x + A, y + Y, the tile whose index is at lvtab+X)
ray_tile
        clc
        adc btx
        sta ctx
        tya
        clc
        adc bty
        sta spty
        tay
        lda lvtab,x
        jmp settile

; ExplodeTile: the same with a splash and a bang
explode_tile
        jsr ray_tile                ; (ctx = its column, spty = its row)
        lda #S_SHOTHIT
        jsr play_snd
        jsr find_free
        bcc yet_x
        stx sv_x
        lda #CL_DEAD
        sta OB_CLS,x
        lda #T_SPLASH
        sta OB_THK,x
        lda ctx
        sta sptx
        lda #0
        jsr spawn_xy
        jsr splash_pick
        ldx sv_x
        sta OB_SHP,x
yet_x    rts

; ===========================================================================
;  the screen shakes (ToggleSwitch): one picture with Keen alone, the camera
;  up to 32 px off each way. dorg = where the camera was
; ===========================================================================
shake_step
        jsr shake_rnd
        lda dorgx
        clc
        adc rdd
        sta ox3+1
        lda dorgx+1
        adc rdd+1
        sta ox3+2
        jsr shake_rnd
        lda dorgy
        clc
        adc rdd
        sta oy3+1
        lda dorgy+1
        adc rdd+1
        sta oy3+2
        lda #1
        sta nspr
        lda OB_X1
        sta spx_lo
        lda OB_X2
        sta spx_hi
        lda OB_Y1
        sta spy_lo
        lda OB_Y2
        sta spy_hi
        lda OB_SHP
        sta sps
        lda #0
        sta npl
        rts
; rdd = 32 - Rnd(64)
shake_rnd
        lda #$7F
        sta rmask
        lda #64
        sta rmax
        lda #0
        sta rmask+1
        sta rmax+1
        jsr rnd_gen
        lda #32
        sec
        sbc rv
        sta rdd
        lda #0
        sbc #0
        sta rdd+1
        rts
