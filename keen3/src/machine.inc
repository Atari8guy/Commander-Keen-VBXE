; ===========================================================================
;  machine.inc - Mortimer's Mangling Machine, level 16 (logic bank)
;
;  From the reconstructed Keen 3 v1.31 source (GPL v2): KEEN3ACT.C SpawnArm,
;  SpawnFoot, SparkThink, SparkContact, HeartThink, HeartContact, ExplodeTile,
;  DestroyArms, DestroyManglingMachine, ArmThink, FootThink, FootIdle.
;
;  Arms and feet are map tiles. The original erases all of an arm and draws it
;  again a tile further; here only the cells that change for good are written
;  (the queue of changed cells holds 48). The map ends up the same.
; ===========================================================================
T_SPARK     = 34
T_HEART     = 35
C_SPARK     = 10
C_HEART     = 11
P_ARM       = 5                     ; t1 direction (1 down, $FF up), t2 timer, t3 delay
P_FOOT      = 6                     ; t1 direction, t2 timer, t3 side ($FF left)
P_FOOTI     = 7                     ; FootIdle
P_DARMS     = 8                     ; DestroyArms: y, t2 timer
P_DMACH     = 9                     ; DestroyManglingMachine
SH_SPARK1   = 114
SH_HEART1   = 146

; the machine's tiles: the converter puts their indices at lvtab+32
MM_AIR      = 0                     ; 169 what is left
MM_ROD      = 1                     ; 597 the pole over an arm or a foot
MM_618      = 2
MM_619      = 3
MM_620      = 4
MM_621      = 5
MM_622      = 6
MM_623      = 7
MM_471      = 8                     ; under an arm at its lowest
MM_430      = 9                     ; the ground
MMT         = lvtab+32

; ---- sparks and the heart --------------------------------------------------
th_spark
        .ifdef TESTKEYS
        jsr zap
        .endif
        lda inttime
        lsr @
        lsr @
        lsr @
        and #3
        clc
        adc #SH_SPARK1
        sta shape
        rts
th_heart
        .ifdef TESTKEYS
        lda sparks                  ; (K: the six sparks first)
        cmp #6
        bne th_h1
        jsr zap
th_h1
        .endif
        ldy #24
        jsr halves
        lda #SH_HEART1
        adc #0
        sta shape
        rts

; C = (inttime / Y) & 1
halves  sty amt
        tya
        asl @
        sta amt+1
        lda inttime
        sta gp
        lda inttime+1
        sta gp+1
        lda #0
        ldx #16
hv_1    asl gp
        rol gp+1
        rol @
        cmp amt+1
        bcc hv_2
        sbc amt+1
hv_2    dex
        bne hv_1
        cmp amt
        rts

        .ifdef TESTKEYS
; K: a shot right here
zap     lda krq
        beq zp_x
        jsr find_free
        bcc zp_x
        lda #0
        sta krq
        lda #2                      ; (and about 8 seconds of Ankh)
        sta ankht+1
        lda #CL_SHOT
        ldy #0
        jsr ob_here
        lda #T_SHOT
        sta OB_THK,x
        lda #C_SHOT
        sta OB_CON,x
        lda #SH_SHOT
        sta OB_SHP,x
zp_x    rts
        .endif

; SparkContact, HeartContact: X = ob, Y = hit, A = the routine
mach_contact
        sta ctmp
        lda OB_CLS,y
        cmp #CL_SHOT
        bne mc_x
        lda #CL_NOTHING
        sta OB_CLS,x
        lda #P_FLASH
        ldy #0
        jsr new_pobj
        lda #3                      ; 1000 points
        jsr give_points
        lda ctmp
        cmp #C_SPARK
        bne mc_h
        inc sparks
        lda sparks
        cmp #6
        bne mc_x
        lda #P_ARM                  ; the last one: the arms stop and blow up
        tay
        jsr kill_pobj
        lda #P_DARMS
        ldy #6
        bne new_pobj
mc_h    lda #P_FOOT                 ; the heart: so do the feet and the rest,
        ldy #P_FOOTI
        jsr kill_pobj
        lda #1                      ; everybody but Keen is gone
        sta numobj
        lda #P_DMACH
        ldy #2
; a new pobj: type A, y = Y
new_pobj
        sta stype
        jsr find_free_pobj
        bcc mc_x
        lda stype
        sta po_type,x
        tya
        sta po_y,x
mc_x    rts
; the pobjs of type A and Y are gone
kill_pobj
        sta stype
        sty ttmp
        ldx pobjcount
kp_l    dex
        bmi mc_x
        lda po_type,x
        cmp stype
        beq kp_1
        cmp ttmp
        bne kp_l
kp_1    lda #P_NOTHING
        sta po_type,x
        beq kp_l

; ---- helpers for the pobjs (X = pobj) ----------------------------------------
; timer t2 += tics; C=1 and t2 -= A if it got there
tick2   sta ttmp
        lda po_t2,x
        clc
        adc #TICS
        sta po_t2,x
        sec
        sbc ttmp
        bcc tk_x
        sta po_t2,x
tk_x    rts
; its tile -> sptx, spty
mm_xy   lda po_x,x
        sta sptx
        lda po_y,x
        sta spty
        rts
; A = map cell (sptx, spty + A), Z=1 if it is the tile Y
mm_cell clc
        adc spty
        sty ttmp
        tay
        lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        ldy sptx
        lda (gp),y
        ldy ttmp
        cmp MMT,y
        rts
; the cells of list Y around sptx, spty
mm_put  lda mm_tab,y                ; dx, then dy * 16 + tile
        cmp #$80
        beq tk_x
        clc
        adc sptx
        sta ctx
        lda mm_tab+1,y
        pha
        lsr @
        lsr @
        lsr @
        lsr @
        clc
        adc spty
        sta ttmp
        pla
        and #15
        tax
        iny
        iny
        tya
        pha
        lda MMT,x
        ldy ttmp
        jsr settile
        pla
        tay
        bne mm_put
mm_tab  dta 0                       ; (no list starts at 0)
ML_AD   = *-mm_tab                  ; an arm goes down: what it leaves
        dta -1,MM_AIR, 1,MM_AIR, 0,MM_ROD, $80
ML_AU   = *-mm_tab                  ; ... up
        dta 0,MM_AIR, -1,$20+MM_AIR, 1,$20+MM_AIR, $80
ML_ARM  = *-mm_tab
        dta 0,MM_ROD, -1,MM_618, -1,$10+MM_620, -1,$20+MM_619
        dta 1,MM_618, 1,$10+MM_620, 1,$20+MM_619, $80
ML_FL   = *-mm_tab                  ; the left foot, then what it leaves (up, down)
        dta 0,MM_622, -1,MM_623, -2,MM_623, -3,MM_621, $80
ML_FU   = *-mm_tab
        dta 0,MM_AIR, -1,MM_AIR, -2,MM_AIR, -3,MM_AIR, $80
ML_FD   = *-mm_tab
        dta 0,MM_ROD, -1,MM_AIR, -2,MM_AIR, -3,MM_AIR, $80
ML_FR   = *-mm_tab                  ; the right foot: the same three
        dta 0,MM_621, 1,MM_623, 2,MM_623, 3,MM_622, $80
        dta 0,MM_AIR, 1,MM_AIR, 2,MM_AIR, 3,MM_AIR, $80
        dta 0,MM_ROD, 1,MM_AIR, 2,MM_AIR, 3,MM_AIR, $80

; ---- one pobj of the machine (X = pobj, A = type) ------------------------------
mach_think
        .ifdef TESTKEYS
        ldy numobj                  ; K wakes the sparks: it can get them all
mt_l    dey
        beq mt_x
        lda OB_THK,y
        cmp #T_SPARK
        bne mt_l
        lda krq
        beq mt_x
        lda #1
        sta OB_ACT,y
        bne mt_l
mt_x    lda po_type,x
        .endif
        cmp #P_FOOT
        bcc arm_think
        jeq foot_think
        cmp #P_DARMS
        jeq dst_arms
        jcs dst_mach
; FootIdle
        lda #201
        jsr tick2
        bcc am_x
        lda #0
        sta po_t2,x
        lda #P_FOOT
        sta po_type,x
am_x    rts

arm_think
        lda po_t3,x
        jsr tick2
        bcc am_x
        jsr mm_xy
        lda po_t1,x
        bmi am_up
        lda #3                      ; down, until the block
        ldy #MM_471
        jsr mm_cell
        beq am_tu
        ldy #ML_AD
        jsr mm_down
        jmp am_put
am_tu   lda #$FF
        sta po_t1,x
        lda #40
        bne am_t3
am_up   lda #$FF                    ; up, as long as there is pole
        ldy #MM_ROD
        jsr mm_cell
        bne am_td
        ldy #ML_AU
        jsr mm_up
        jmp am_put
am_td   lda #1
        sta po_t1,x
        lda #15
am_t3   sta po_t3,x
am_put  ldy #ML_ARM
        jmp mm_put

; list Y, then a tile down / up (sptx, spty and the pobj)
mm_down jsr mm_put
        inc spty
        bne mm_sty
mm_up   jsr mm_put
        dec spty
mm_sty  ldx pbc
        lda spty
        sta po_y,x
        rts

foot_think
        lda #35
        jsr tick2
        bcc am_x
        jsr mm_xy
        ldy #0
        lda po_t3,x
        bmi ft_1
        ldy #ML_FR-ML_FL
ft_1    sty mside
        lda po_t1,x
        bmi ft_up
        lda #1                      ; down, until the ground
        ldy #MM_430
        jsr mm_cell
        beq ft_gr
        lda #ML_FD
        clc
        adc mside
        tay
        jsr mm_down
        jmp ft_put
ft_gr   lda #$FF
        sta po_t1,x
        lda #0
        sta po_t2,x
        lda #P_FOOTI
        sta po_type,x
        lda #S_FOOTSLAM
        jsr play_snd
        jmp ft_put
ft_up   lda #$FF                    ; up, as long as there is pole
        ldy #MM_ROD
        jsr mm_cell
        bne ft_td
        lda #ML_FU
        clc
        adc mside
        tay
        jsr mm_up
        jmp ft_put
ft_td   lda #1
        sta po_t1,x
ft_put  lda #ML_FL
        clc
        adc mside
        tay
        jmp mm_put

; DestroyArms: a row every 30 tics, 7 to 18
dst_arms
        lda #30
        jsr tick2
        bcc da_x
        inc po_y,x
        lda po_y,x
        cmp #19
        beq da_off
        sta spty
        lda #5
        ldy #7
        jsr blow
        lda #17
        ldy #19
        bne blow
da_off  lda #P_NOTHING
        sta po_type,x
da_x    rts
; DestroyManglingMachine: a row every 20 tics, 3 to 18; done at 24
dst_mach
        lda #20
        jsr tick2
        bcc da_x
        inc po_y,x
        lda po_y,x
        cmp #24
        bne dm_1
        lda #1
        sta done
        bne da_off
dm_1    cmp #19
        bcs da_x
        sta spty
        lda #8
        ldy #16
; ExplodeTile on the cells A to Y of row spty that aren't gone yet
blow    sta sptx
        sty mside
bw_l    lda #0
        ldy #MM_AIR
        jsr mm_cell
        beq bw_n
        lda #S_SHOTHIT
        jsr play_snd
        jsr find_free
        bcc bw_s
        lda #T_SPLASH
        sta OB_THK,x
        lda #CL_DEAD
        sta OB_CLS,x
        lda #0
        jsr spawn_xy
        stx sv_x
        jsr splash_pick
        ldx sv_x
        sta OB_SHP,x
bw_s    lda sptx
        sta ctx
        ldy spty
        lda MMT+MM_AIR
        jsr settile
bw_n    lda sptx
        inc sptx
        cmp mside
        bcc bw_l
        rts
mside   dta 0
