; ===========================================================================
;  objects.inc - M4a: the object list, the second button, KeenShoot,
;  KeenPogoAir, KeenPogoGround, the player's shots (logic bank code)
;
;  Ported from the reconstructed Keen 3 v1.31 source (GPL v2), KEENACTS.C:
;  PlayLoop's object loop, FindFreeObj, RemoveInactive, ObjectsCollide,
;  AccelerateY, KeenShoot, KeenPogoAir, KeenPogoGround, SpawnPlayerShot,
;  ShotThink, ShotSplash, ShotContact.
;
;  Each object lives in a slot of the table at OB (objfields.inc). Its think
;  runs on the working copy "obon" (kx, ky, xspd ... in main RAM), so the
;  physics code is the same for every object, as in the original.
; ===========================================================================

; think routines (T_WALK .. T_JUMP are in keengame.inc, T_DEAD/T_EXIT in keenm3)
T_SHOOT     = 5
T_POGOA     = 6
T_POGOG     = 7
T_SHOT      = 8
T_SPLASH    = 9

; object classes (KEENDEF.H, episode 3)
CL_NOTHING  = 0
CL_KEEN     = 1
CL_GRUNT    = 2
CL_YOUTH    = 3
CL_WOMAN    = 4
CL_MEEP     = 5
CL_NINJA    = 6
CL_FOOB     = 7
CL_BALL     = 8
CL_JACK     = 9
CL_PLATFORM = 10
CL_HEART    = 12
CL_SPARK    = 13
CL_VOLATILE = 14
CL_SHOT     = 15
CL_ESHOT    = 16
CL_WAVE     = 17
CL_SPLASH   = 18
CL_DEAD     = 19

; contact routines
C_NULL      = 0
C_KEEN      = 1
C_SHOT      = 2

SH_SHOOTR   = 20
SH_SHOOTL   = 21
SH_POGOR1   = 24
SH_POGOL1   = 26
SH_SHOT     = 102
SH_SPLASHR  = 105
SH_SPLASHL  = 106
SH_HALO     = 61                    ; GODHALO, BYEHALO

        icl 'objfields.inc'

; ---- signed 16-bit: N=1 if a < b ------------------------------------------
.macro SLT16
        lda :1
        cmp :2
        lda :1+1
        sbc :2+1
        bvc *+4
        eor #$80
.endm

; ===========================================================================
;  one logic update (PlayLoop)
; ===========================================================================
logic
        lda inttime                 ; the timer keeps running: 6 tics
        clc
        adc #TICS
        sta inttime
        jcc lg_0
        inc inttime+1
lg_0    jsr windows
        lda #0
        sta npl                     ; tiles placed by this update
        lda cdir
        sta cdir0                   ; the input as read (KeenPogoAir reads again)
        ldx #0
lo_l    stx cur
        cpx numobj
        jcs lo_end
        lda OB_CLS,x
        jeq lo_n
        lda OB_ACT,x
        jeq lo_in                   ; inactive: checked from the table
        jsr ob_loadt
        lda cur                     ; Keen always runs, and so do platforms
        jeq lo_run
        lda obclass
        cmp #CL_PLATFORM
        beq lo_run
        jsr rem_inactive
        jcs lo_sv
lo_run  jsr run_think
lo_sv   ldx cur
        jsr ob_save
lo_n    ldx cur
        inx
        jmp lo_l
lo_in   lda OB_X1,x                 ; inactive: wake up near the screen?
        cmp WA_X0                   ; ox-2 < tx < ox+23, oy-2 < ty < oy+12,
        lda OB_X2,x                 ; as x / 256 against (tile << 4) bounds
        sbc WA_X0+1
        bvc li_1
        eor #$80
li_1    jmi lo_n
        lda OB_X1,x
        cmp WA_X1
        lda OB_X2,x
        sbc WA_X1+1
        bvc li_2
        eor #$80
li_2    jpl lo_n
        lda OB_Y1,x
        cmp WA_Y0
        lda OB_Y2,x
        sbc WA_Y0+1
        bvc li_3
        eor #$80
li_3    jmi lo_n
        lda OB_Y1,x
        cmp WA_Y1
        lda OB_Y2,x
        sbc WA_Y1+1
        bvc li_4
        eor #$80
li_4    jpl lo_n
        ldx cur
        jsr ob_loadt
        lda #1
        sta active
lo_in2  jsr run_think
        jmp lo_sv

lo_end  ldx #0                      ; ScrollScreen with Keen
        jsr ob_load
        lda think
        cmp #T_DEAD
        bcc lo_sc
        cmp #T_SHOOT
        bcc lo_ns                   ; dead or exiting: no scrolling
lo_sc   jsr scroll
lo_ns   jsr collisions
        TILEOF ox3                  ; ox, oy for the next update
        sta oxt
        TILEOF oy3
        sta oyt
        jsr sprite_list
        ldx #0
        jsr ob_load
        jsr check_tiles
        ldx #0
        jsr ob_save
        jsr pobj_think
        lda btn1                    ; ctrl2 = ctrl
        sta pbtn1
        lda btn2
        sta pbtn2
        lda level                   ; level 16: after the first update Mortimer
        cmp #15                     ; talks (BossLevelIntro, fin.inc)
        bne lg_nb
        lda lticks
        ora lticks+1
        bne lg_nb
        lda #3
        sta mapmode
        lda #$FF
        sta menter
lg_nb   ldx #0                      ; leave Keen in obon for the rest
        jmp ob_load

; hitbox, think, move by xmove/ymove, hitbox
run_think
        jsr hitbox
        lda #0
        sta xmv
        sta xmv+1
        sta ymv
        sta ymv+1
        jsr think_go
        ADD24S kx, xmv
        ADD24S ky, ymv
        jmp hitbox

think_go
        lda think
        asl @
        tax
        lda thk_tab+1,x
        pha
        lda thk_tab,x
        pha
        rts
thk_tab dta a(th_walk-1), a(th_start-1), a(th_jump-1), a(th_dead-1), a(th_exit-1)
        dta a(th_shoot-1), a(th_pogoa-1), a(th_pogog-1), a(th_shot-1), a(th_splash-1)
        dta a(th_dying-1), a(th_deadobj-1), a(th_null-1)
        dta a(th_gwalk-1), a(th_gjump-1), a(th_gstand-1), a(th_ywalk-1), a(th_yjump-1)
        dta a(th_pmove-1), a(th_pturn-1), a(th_frozen-1)
        dta a(th_ball-1), a(th_jack-1)
        dta a(th_wwalk-1), a(th_wshoot-1), a(th_wshot-1), a(th_mwalk-1), a(th_msing-1), a(th_mwave-1)
        dta a(th_nstand-1), a(th_njump-1), a(th_fwalk-1), a(th_frun-1), a(th_fyell-1)
        dta a(th_spark-1), a(th_heart-1)

; txs, tys = signed tile of slot X's x, y (without loading it)
tile_xy_tab
        lda OB_X1,x
        lsr @
        lsr @
        lsr @
        lsr @
        sta ttmp
        lda OB_X2,x
        asl @
        asl @
        asl @
        asl @
        ora ttmp
        sta txs
        lda #0
        ldy OB_X2,x
        bpl txt_1
        lda #$FF
txt_1   sta txs+1
        lda OB_Y1,x
        lsr @
        lsr @
        lsr @
        lsr @
        sta ttmp
        lda OB_Y2,x
        asl @
        asl @
        asl @
        asl @
        ora ttmp
        sta tys
        lda #0
        ldy OB_Y2,x
        bpl tyt_1
        lda #$FF
tyt_1   sta tys+1
        rts

; txs, tys = signed tile of kx, ky
tile_xy TILEOF kx
        sta txs
        lda kx+2
        and #$80
        beq tx_p
        lda #$FF
tx_p    sta txs+1
        TILEOF ky
        sta tys
        lda ky+2
        and #$80
        beq ty_p
        lda #$FF
ty_p    sta tys+1
        rts

; ---- RemoveInactive (v1.31): C=1 if the object is skipped this update --------
rem_inactive
        lda ky+1
        sta ry1
        lda ky+2
        sta ry2
        lda ky+2                    ; y < 0: y = 0
        bpl ri_0
        lda #0
        sta ky
        sta ky+1
        sta ky+2
ri_0    lda kx+2                    ; x < 0 or x > monxmax or y > monymax: gone
        jmi ri_gone
        lda monx
        cmp kx
        lda monx+1
        sbc kx+1
        lda monx+2
        sbc kx+2
        jcc ri_gone
        lda mony
        cmp ky
        lda mony+1
        sbc ky+1
        lda mony+2
        sbc ky+2
        jcc ri_gone
        lda kx+1                    ; far off screen? (tile bounds << 4)
        cmp WF_X0                   ; tx < ox-8
        lda kx+2
        sbc WF_X0+1
        bvc rfa_1
        eor #$80
rfa_1    bmi ri_far
        lda ry1                     ; ty < oy-8 (y before the clamp)
        cmp WF_Y0
        lda ry2
        sbc WF_Y0+1
        bvc rfa_2
        eor #$80
rfa_2    bmi ri_far
        lda kx+1                    ; tx > ox+28
        cmp WF_X1
        lda kx+2
        sbc WF_X1+1
        bvc rfa_3
        eor #$80
rfa_3    bpl ri_far
        lda ry1                     ; ty > oy+18
        cmp WF_Y1
        lda ry2
        sbc WF_Y1+1
        bvc rfa_4
        eor #$80
rfa_4    bpl ri_far
        clc
        rts
ri_far  lda obclass
        cmp #CL_VOLATILE
        bcs ri_gone
        lda #0                      ; stop updating it for now
        sta active
        sec
        rts
ri_gone lda #CL_NOTHING
        sta obclass
        sec
        rts

; ---- the wake-up and far-away windows for this update, as tile << 4 --------
WA_X0 = wtab                        ; ox - 1
WA_X1 = wtab+2                      ; ox + 23
WA_Y0 = wtab+4                      ; oy - 1
WA_Y1 = wtab+6                      ; oy + 12
WF_X0 = wtab+8                      ; ox - 8
WF_X1 = wtab+10                     ; ox + 29
WF_Y0 = wtab+12                     ; oy - 8
WF_Y1 = wtab+14                     ; oy + 19
windows ldx #14
wn_l    lda wdelta,x
        sta wdel
        lda wbase,x
        tay
        lda oxt,y                   ; (oxt, oyt are next to each other)
        ldy #0
        clc
        adc wdel
        bcc wn_1
        iny
wn_1    sta wtab,x
        lda wdel
        bpl wn_2
        dey
wn_2    tya
        sta wtab+1,x
        asl wtab,x
        rol wtab+1,x
        asl wtab,x
        rol wtab+1,x
        asl wtab,x
        rol wtab+1,x
        asl wtab,x
        rol wtab+1,x
        dex
        dex
        bpl wn_l
        rts
wdelta  dta -1, 0, 23, 0, -1, 0, 12, 0, -8, 0, 29, 0, -8, 0, 19, 0
wbase   dta 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 1, 0

; ---- FindFreeObj: X = a cleared slot (active), C=0 if the table is full ------
find_free
        ldx #1
ff_l    cpx numobj
        bcs ff_new
        lda OB_CLS,x
        beq ff_got
        inx
        bne ff_l
ff_new  cpx #MAXOBJ
        bcs ff_full
        inc numobj
ff_got  jsr ob_clear
        lda #1
        sta OB_ACT,x
        sec
        rts
ff_full clc
        rts

; ---- object vs object (ObjectsCollide and the contact calls) ----------------
collisions
        lda #0
        sta nhot
        ldy #0                      ; the live objects with a hitbox, in slot order
        ldx #0                      ; (contacts never change active or
cl_a    cpx numobj                  ;  hitboxes; a shot spark's class goes to 0)
        bcs cl_b
        lda OB_CLS,x
        beq cl_an
        lda OB_ACT,x
        beq cl_an
        lda OB_L,x                  ; no hitbox yet (left = 0): never collides
        ora OB_L1,x
        ora OB_L2,x
        beq cl_an
        txa
        sta alist,y
        lda OB_CLS,x                ; can it do something to an enemy? shots,
        cmp #CL_SHOT                ; and what splashes or explodes (a shot in a
        beq cl_h1                   ; wall, a spark)
        cmp #CL_ESHOT
        beq cl_h1
        lda OB_CON,x
        cmp #C_SHOT
        beq cl_h1
        cmp #C_WSHOT
        beq cl_h1
        lda #0
        beq cl_h2
cl_h1   inc nhot
        lda #1
cl_h2   sta ahot,y
        iny
cl_an   inx
        bne cl_a
cl_b    sty nalist
        lda #0
        sta ai
cl_i    ldy ai
        cpy nalist
        jcs cls_x
        ldx alist,y
        lda OB_CLS,x
        beq cl_ni
        stx ca
        lda #1                      ; Keen meets everything; an enemy only what
        cpx #0                      ; can hurt it (their other contacts are empty)
        beq cl_i1
        lda ahot,y
        bne cl_i1
        lda nhot
        beq cl_ni
        lda #0
cl_i1   sta ihot
        lda OB_R,x                  ; ob's right and bottom, for the quick tests
        sta cq_r
        lda OB_R1,x
        sta cq_r+1
        lda OB_R2,x
        sta cq_r+2
        sty aj
cl_j    inc aj
        ldy aj
        cpy nalist
        bcs cl_ni
        lda ihot
        ora ahot,y
        beq cl_j
        lda alist,y
        tay
        lda OB_CLS,y
        beq cl_j
        lda cq_r                    ; ob.right < ob2.left: apart
        cmp OB_L,y
        lda cq_r+1
        sbc OB_L1,y
        lda cq_r+2
        sbc OB_L2,y
        bcc cl_j
        ldx ca
        jsr collide2
        bcc cl_j
        sty cb
        jsr do_contact              ; ob->contact(ob, ob2)
        ldx cb
        ldy ca
        jsr do_contact              ; ob2->contact(ob2, ob)
        ldy numobj                  ; (the heart shot: only Keen is left)
        dey
        jne cl_j
        rts
cl_ni   inc ai
        jmp cl_i
cls_x   rts

; the other three tests of collide (X = ob, Y = ob2)
collide2
        lda OB_BT,x                 ; X.bottom < Y.top
        cmp OB_TP,y
        lda OB_BT1,x
        sbc OB_TP1,y
        lda OB_BT2,x
        sbc OB_TP2,y
        bcc c2_no
        lda OB_R,y                  ; X.left > Y.right
        cmp OB_L,x
        lda OB_R1,y
        sbc OB_L1,x
        lda OB_R2,y
        sbc OB_L2,x
        bcc c2_no
        lda OB_BT,y                 ; X.top > Y.bottom
        cmp OB_TP,x
        lda OB_BT1,y
        sbc OB_TP1,x
        lda OB_BT2,y
        sbc OB_TP2,x
        bcc c2_no
        sec
        rts
c2_no   clc
        rts

; X's contact routine with Y (X, Y kept)
do_contact
        lda OB_CON,x
        cmp #C_SHOT
        beq shot_contact
        cmp #C_KEEN
        bne dc_1
        jmp keen_contact
dc_1    cmp #C_NULL
        beq dc_x
        jmp actor_contact
dc_x    rts

; ShotContact: splash on anything but Keen and the dead
shot_contact
        lda OB_CLS,y
        cmp #CL_KEEN
        beq shc_x
        cmp #CL_DEAD
        beq shc_x
shc_go  lda #S_SHOTHIT
        jsr play_snd
        lda #T_SPLASH
        sta OB_THK,x
        lda #C_NULL
        sta OB_CON,x
        lda #0
        sta OB_T1,x
        sta OB_T11,x
        stx sv_x
        sty sv_y
        jsr splash_pick
        ldx sv_x
        ldy sv_y
        sta OB_SHP,x
shc_x    rts

; A = SHOTSPLASHR if RndT() > 128, else SHOTSPLASHL
splash_pick
        jsr rnd
        cmp #129
        lda #SH_SPLASHR
        bcs sp_x
        lda #SH_SPLASHL
sp_x    rts

; ---- sprites for the renderer: every live object, last slot first ----------
sprite_list
        lda #0
        sta nspr
        ldx numobj
sl_l    dex
        bmi sl_x
        lda OB_CLS,x
        beq sl_l
        lda OB_ACT,x
        beq sl_l
        txa                         ; Keen always gets a place
        beq sl_add
        jsr tile_xy_tab             ; others only near the view (2 tiles out)
        lda txs+1
        bne sl_l
        lda txs
        clc
        adc #2
        cmp oxt
        bcc sl_l
        lda oxt
        clc
        adc #23
        cmp txs
        bcc sl_l
        lda tys+1
        bne sl_l
        lda tys
        clc
        adc #2
        cmp oyt
        bcc sl_l
        lda oyt
        clc
        adc #16
        cmp tys
        bcc sl_l
        ldy nspr
        cpy #MAXSPR-2               ; (Keen's and the halo's)
        bcs sl_l
sl_add  ldy nspr
        lda OB_X1,x                 ; pixel position = global >> 8
        sta spx_lo,y
        lda OB_X2,x
        sta spx_hi,y
        lda OB_Y1,x
        sta spy_lo,y
        lda OB_Y2,x
        sta spy_hi,y
        lda OB_SHP,x
        sta sps,y
        inc nspr
        jmp sl_l
; the Ankh's halo, over Keen: it blinks for the last 250 tics
sl_x    lda ankht
        ora ankht+1
        beq sl_xx
        lda inttime
        lsr @
        lsr @
        lsr @
        lsr @
        ldx ankht+1
        bne sl_h1
        ldx ankht
        cpx #251
        bcs sl_h1
        lsr @                       ; (inttime >> 4) & 1: shown,
        bcc sl_h2                   ; as (inttime >> 5) & 1
sl_h1   and #1
        clc
        adc #SH_HALO
        ldy nspr
        sta sps,y
        lda OB_X1                   ; 8 pixels left of and above Keen
        sec
        sbc #8
        sta spx_lo,y
        lda OB_X2
        sbc #0
        sta spx_hi,y
        lda OB_Y1
        sec
        sbc #8
        sta spy_lo,y
        lda OB_Y2
        sbc #0
        sta spy_hi,y
        inc nspr
sl_h2   lda ankht
        sec
        sbc #TICS
        sta ankht
        lda ankht+1
        sbc #0
        sta ankht+1
        bcs sl_xx
        lda #0
        sta ankht
        sta ankht+1
sl_xx   rts

; ---- level start: Keen in slot 0, nothing else --------------------------------
; empty table, Keen's slot keeps only his last x, y (spawning compares with it)
objects_clear
        ldx #MAXOBJ-1
ocl_l   jsr ob_clear
        dex
        bpl ocl_l
        lda #1
        sta numobj
        jmp set_slot0x

; Keen into slot 0 (after spawn_all and reset_keen)
objects_init
        lda #CL_KEEN
        sta obclass
        lda #1
        sta active
        lda #C_KEEN
        sta contact
        lda #0
        sta temp4
        sta temp4+1
        sta pbtn1
        sta pbtn2
        ldx #0
        jsr ob_save
        TILEOF ox3
        sta oxt
        TILEOF oy3
        sta oyt
        lda #1                      ; the first frame shows Keen only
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
        sta sps
        lda lvtab                   ; monxmax = (width - 2) tiles
        sec
        sbc #2
        jsr tile24
        COPY24 monx, t24
        lda lvtab+1                 ; monymax = height tiles
        jsr tile24
        COPY24 mony, t24
        rts

; ===========================================================================
;  Keen with the second button
; ===========================================================================
; edge of button 2 (pressed now, not last update): Z=0
b2_edge lda btn2
        beq be_x
        lda pbtn2
        eor #1
be_x    rts

; both buttons pressed now, neither last update: Z=0
both_edge
        lda btn1
        and btn2
        beq bo_x
        lda pbtn1
        ora pbtn2
        eor #1
bo_x    rts

shoot_setup
        lda #T_SHOOT
        sta think
        lda #0
        sta temp1
        sta temp1+1
        sta temp2
        sta temp2+1
        sta xmv
        sta xmv+1
        lda #SH_SHOOTR
        ldx ldir
        cpx #1
        beq ss_1
        lda #SH_SHOOTL
ss_1    sta shape
        rts

; ---- KeenShoot --------------------------------------------------------------
th_shoot
        lda temp1
        clc
        adc #TICS
        sta temp1
        bcc tsh_0
        inc temp1+1
tsh_0   lda temp2                   ; first update after 1 tic: fire
        ora temp2+1
        bne tsh_2
        lda temp1+1
        bne tsh_1
        lda temp1
        cmp #2
        bcc tsh_2
tsh_1   lda ammo
        ora ammo+1
        bne tsh_1f
        lda #S_GUNCLICK             ; no charge: a click
        jsr play_snd
        jmp tsh_1b
tsh_1f  lda #S_KEENFIRE
        jsr play_snd
        lda ammo
        bne tsh_1a
        dec ammo+1
tsh_1a  dec ammo
        jsr spawn_shot
tsh_1b  lda #1
        sta temp2
        lda #0
        sta temp2+1
tsh_2   lda temp1+1                 ; done after 30 tics and both released
        bne tsh_3
        lda temp1
        cmp #31
        bcc tsh_4
tsh_3   lda btn1
        ora btn2
        bne tsh_4
        lda #T_WALK
        sta think
tsh_4   lda #1
        jsr friction
        jsr gravity
        jsr move_obon
        jmp borders

; ---- AccelerateY(200, A = amount) -------------------------------------------
accy200 sta amt
        ldx #0
        ora #0
        bpl ay_0
        dex
ay_0    stx amt+1
        ldy #TICS
ay_l    lda yspd
        clc
        adc amt
        sta yspd
        lda yspd+1
        adc amt+1
        sta yspd+1
        bmi ay_n
        bne ay_max
        lda yspd
        cmp #201
        bcc ay_ok
ay_max  lda #200
        sta yspd
        lda #0
        sta yspd+1
        jmp ay_ok
ay_n    cmp #$FF                    ; >= -200?
        bne ay_min
        lda yspd
        cmp #<-200
        bcs ay_ok
ay_min  lda #<-200
        sta yspd
        lda #>-200
        sta yspd+1
ay_ok   cpy #1
        beq ay_nx
        lda ymv
        clc
        adc yspd
        sta ymv
        lda ymv+1
        adc yspd+1
        sta ymv+1
ay_nx   dey
        bne ay_l
        rts

; ---- KeenPogoAir --------------------------------------------------------------
th_pogoa
        lda cdir0                   ; ControlPlayer again: the input as read
        sta cdir
        lda #1
        jsr steer_a
        lda btn1                    ; holding jump: bounce higher
        beq tpa_1
        lda yspd+1
        bpl tpa_1
        lda #-1
        jsr accy200
tpa_1   jsr xsign
        beq tpa_2
        sta ldir
tpa_2   lda #SH_POGOR1
        ldx ldir
        bpl tpa_3
        lda #SH_POGOL1
tpa_3   sta bshape
        sta shape
        jsr gravity
        jsr move_obon
        sta block
        jsr blok_snd
        lda block
        and #BLOCK_DOWN
        beq tpa_4
        lda #T_POGOG                ; landed: compress the pogo
        sta think
        lda #0
        sta temp1
        sta temp1+1
        lda xspd
        sta temp2
        lda xspd+1
        sta temp2+1
        lda #0
        sta xspd
        sta xspd+1
tpa_4   lda block
        and #BLOCK_UP
        beq tpa_4b
        lda #S_BUMPHEAD
        jsr play_snd
tpa_4b  jsr borders
        jsr b2_edge
        beq tpa_5
        lda #T_JUMP                 ; pogo off
        sta think
tpa_5   lda btn1
        and btn2
        beq tpa_6
        jsr shoot_setup
tpa_6   lda temp4
        ora temp4+1
        beq tpa_x
        lda temp4
        bne tpa_7
        dec temp4+1
tpa_7   dec temp4
tpa_x   rts

; ---- KeenPogoGround -----------------------------------------------------------
th_pogog
        lda #0
        sta xmv
        sta xmv+1
        sta xspd
        sta xspd+1
        ldx bshape                  ; (from walking: baseshape is whatever it was)
        inx
        stx shape
        lda temp1
        clc
        adc #TICS
        sta temp1
        bcc tpg_0
        inc temp1+1
tpg_0   lda temp1+1
        bne tpg_1
        lda temp1
        cmp #23
        bcc tpg_2
tpg_1   lda #T_POGOA                ; spring off
        sta think
        lda #0
        sta temp4
        sta temp4+1
        lda yspd
        sec
        sbc #200
        sta yspd
        lda yspd+1
        sbc #0
        sta yspd+1
        lda temp2
        sta xspd
        lda temp2+1
        sta xspd+1
        lda #S_KEENJUMP
        jsr play_snd
tpg_2   jsr b2_edge
        beq tpg_3
        lda #T_WALK
        sta think
tpg_3   lda btn1
        and btn2
        beq tpg_4
        jsr shoot_setup
tpg_4   jsr move_obon
        lda #0
        sta temp4
        sta temp4+1
        rts

; ===========================================================================
;  the player's shots
; ===========================================================================
; SpawnPlayerShot(Keen's x, y): into the table directly, as in the original
spawn_shot
        jsr find_free
        bcs sw_0
        rts                         ; table full: no shot
sw_0    lda #CL_SHOT
        ldy #9
        jsr ob_here
        lda #T_SHOT
        sta OB_THK,x
        lda #C_SHOT
        sta OB_CON,x
        lda #SH_SHOT
        sta OB_SHP,x
        stx sv_x
        TILEOF ky                   ; the tile row below Keen's y
        tay
        iny
        lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        TILEOF kx
        tay
        ldx sv_x
        lda ldir
        bmi sw_l
        lda #<400                   ; right: the next tile's east wall?
        sta OB_XS,x
        lda #>400
        sta OB_XS1,x
        iny
        lda (gp),y
        tay
        lda tflag,y
        and #4
        bne sw_wall
        rts
sw_l    lda #<-400                  ; left: this tile's west wall?
        sta OB_XS,x
        lda #>-400
        sta OB_XS1,x
        lda (gp),y
        tay
        lda tflag,y
        and #16
        bne sw_wall
        rts
sw_wall lda #S_SHOTHIT
        jsr play_snd
        lda #CL_SPLASH              ; into a wall: a splash at once
        sta OB_CLS,x
        lda #T_SPLASH
        sta OB_THK,x
        lda #0
        sta OB_T1,x
        sta OB_T11,x
        jsr splash_pick
        ldx sv_x
        sta OB_SHP,x
        rts

; slot X: class A, at obon's place, Y pixels down
ob_here sta OB_CLS,x
        lda kx
        sta OB_X,x
        lda kx+1
        sta OB_X1,x
        lda kx+2
        sta OB_X2,x
        lda ky
        sta OB_Y,x
        tya
        clc
        adc ky+1
        sta OB_Y1,x
        lda ky+2
        adc #0
        sta OB_Y2,x
        rts

; ShotThink
th_shot jsr move_obon
        ora #0
        beq tst_x
        lda #S_SHOTHIT
        jsr play_snd
        lda #CL_SPLASH
        sta obclass
        lda #T_SPLASH
        sta think
        lda #0
        sta temp1
        sta temp1+1
        jsr splash_pick
        sta shape
tst_x   rts

; ShotSplash
th_splash
        lda #CL_DEAD
        sta obclass
        lda temp1
        clc
        adc #TICS
        sta temp1
        bcc tsp_0
        inc temp1+1
tsp_0   lda temp1+1
        bne tsp_1
        lda temp1
        cmp #21
        bcc tsp_x
tsp_1   lda #CL_NOTHING
        sta obclass
tsp_x   rts
