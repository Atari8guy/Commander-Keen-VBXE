; ===========================================================================
;  actors2.inc - the Vorticon Woman, the Meep, the Ninja and the Foob (logic bank)
;
;  From the reconstructed Keen 3 v1.31 source (GPL v2): KEEN3ACT.C WomanWalk,
;  WomanShoot, SpawnWomanShot, WomanShotThink, MeepWalk, MeepSing, MeepWaveThink,
;  NinjaStand, NinjaJump, FoobWalk, FoobRun, FoobYell. Their contact routines are
;  in actors.inc.
; ===========================================================================
T_WWALK     = 23
T_WSHOOT    = 24
T_WSHOT     = 25
T_MWALK     = 26
T_MSING     = 27
T_MWAVE     = 28
T_NSTAND    = 29
T_NJUMP     = 30
T_FWALK     = 31
T_FRUN      = 32
T_FYELL     = 33

C_WOMAN     = 5
C_MEEP      = 6
C_NINJA     = 7
C_FOOB      = 8
C_WSHOT     = 9

SH_WFIREL1  = 57
SH_WFIRER1  = 59
SH_NINJAL1  = 77
SH_NINJUMPL = 81
SH_NINDIE1  = 83
SH_WOMANL1  = 85
SH_WOMANBL  = 89
SH_WOMDIE1  = 91
SH_FOOBL1   = 93
SH_FOOBYELL = 97
SH_FOOBDIE1 = 99
SH_MEEPR1   = 118
SH_MEEPL1   = 120
SH_MSINGR   = 122
SH_MEEPDIE1 = 124
SH_WAVER1   = 126
SH_WAVEL1   = 128

; ---- helpers ---------------------------------------------------------------
; shape = A (to the left) or A + 2 (to the right), + 1 if inttime has bit(s) Y
face    sta shape
        jsr xsign
        cmp #1
        bne fc_1
        inc shape
        inc shape
        bne fc_1
; shape = A, + 1 if inttime has bit(s) Y
blink   sta shape
fc_1    tya
        and inttime
        beq fc_x
        inc shape
fc_x    rts

; stand still, temp1 = temp2 = 0, think = A; sing: remember the speed first
sing    ldx xspd
        stx temp3
        ldx xspd+1
        stx temp3+1
        lda #T_MSING
halt_a  sta think
        lda #0
        sta temp1
        sta temp1+1
        sta temp2
        sta temp2+1
        sta xspd
        sta xspd+1
        rts
; go on with the speed in temp3, think = A
go_on   sta think
        lda temp3
        sta xspd
        lda temp3+1
        sta xspd+1
        rts
; xspeed = 250 (C=1) or -250
sp_250  lda #250
        ldx #0
        bcs s25_1
        lda #<-250
        dex
s25_1   sta xspd
        stx xspd+1
        rts
; xspeed = -xspeed
neg_xs  lda #0
        sec
        sbc xspd
        sta xspd
        lda #0
        sbc xspd+1
        sta xspd+1
        rts
; C=1 if objlist[0].x > x
keen_rt lda kx
        cmp OB_X
        lda kx+1
        sbc OB_X1
        lda kx+2
        sbc OB_X2
        lda #0
        bcs kr_1
        sec
        rts
kr_1    clc
        rts

; ===========================================================================
;  Woman: walks, turns at edges, stops to throw fire
; ===========================================================================
th_wwalk
        lda #SH_WOMANL1
        ldy #$10
        jsr face
        jsr rnd                     ; RndT() < tics
        cmp #TICS
        bcs ww_1
        jsr neg_xs                  ; (she turns round when she walks on)
        jsr sing
        lda #T_WSHOOT
        sta think
ww_1    jsr gravity
        jsr move_obon
        sta block
        and #BLOCK_DOWN
        bne ww_2
        jsr neg_xs                  ; over an edge: back, twice the speed
        lda xspd
        asl @
        sta amt
        lda xspd+1
        rol @
        sta amt+1
        ADD24S kx, amt
ww_2    lda block
        ldx #50
        jmp turn_x

th_wshoot
        ldx #SH_WOMANBL
        lda temp3+1
        bmi wo_1
        inx
wo_1    stx shape
        jsr t1_tics
        lda temp1
        cmp #30
        bcc wo_x
        lda temp2
        bne wo_2
        inc temp2
        lda #S_TANKFIRE
        jsr play_snd
        jsr spawn_wshot
wo_2    lda temp1
        cmp #51
        bcc wo_x
        lda #T_WWALK
        jmp go_on
wo_x    rts

; SpawnWomanShot(x, y - 1 pixel): 13 pixels below that
spawn_wshot
        jsr find_free
        bcc wo_x
        lda #CL_ESHOT
        ldy #12
        jsr ob_here
        lda #T_WSHOT
        sta OB_THK,x
        lda #C_WSHOT
        sta OB_CON,x
        stx sv_x
        lda ky+1                    ; the tile row below y - 1 pixel
        sec
        sbc #1
        sta ttmp
        lda ky+2
        sbc #0
        asl @
        asl @
        asl @
        asl @
        sta gp
        lda ttmp
        lsr @
        lsr @
        lsr @
        lsr @
        ora gp
        tay
        lda rowlo+1,y
        sta gp
        lda rowhi+1,y
        sta gp+1
        TILEOF kx
        tay
        ldx sv_x
        lda temp3+1
        bmi wsh_l
        lda #150
        sta OB_XS,x
        lda #SH_WFIRER1
        sta OB_SHP,x
        sta OB_T1,x
        iny                         ; right: the next tile's east wall?
        lda (gp),y
        tay
        lda tflag,y
        and #4
        beq wsh_x
wsh_w   jmp sw_wall
wsh_l    lda #<-150
        sta OB_XS,x
        lda #>-150
        sta OB_XS1,x
        lda #SH_WFIREL1
        sta OB_SHP,x
        sta OB_T1,x
        lda (gp),y                  ; left: this tile's west wall?
        tay
        lda tflag,y
        and #16
        bne wsh_w
wsh_x   rts

th_wshot
        lda temp1
        ldy #$08
        jsr blink
        jmp th_shot

; ===========================================================================
;  Meep: walks, sings; the note goes through walls
; ===========================================================================
th_mwalk
        jsr xsign
        cmp #1
        lda #SH_MEEPL1
        bcc mw_0                    ; 0
        ldx xspd+1
        bmi mw_0
        lda #SH_MEEPR1
mw_0    ldy #$10
        jsr blink
        jsr rnd
        cmp #TICS
        bcs mw_1
        jsr sing
mw_1    jsr gravity
        jsr move_obon
        sta block
        and #BLOCK_DOWN
        bne mw_2
        jsr sing
mw_2    lda block
        ldx #65
        jmp turn_x

th_msing
        ldx #SH_MSINGR
        lda temp3+1
        bpl mg_1
        inx
mg_1    stx shape
        jsr t1_tics
        lda temp1
        cmp #60
        bcc mg_x
        lda temp2
        bne mg_3
        inc temp2
        lda #S_MEEP
        jsr play_snd
        jsr find_free
        bcc mg_3
        lda #CL_WAVE
        ldy #4
        jsr ob_here
        lda #T_MWAVE
        sta OB_THK,x
        lda temp3+1
        bmi mg_l
        lda OB_X1,x                 ; a tile to the right
        clc
        adc #$10
        sta OB_X1,x
        bcc mg_r
        inc OB_X2,x
mg_r    lda #200
        sta OB_XS,x
        lda #SH_WAVER1
        bne mg_2
mg_l    lda #<-200
        sta OB_XS,x
        lda #>-200
        sta OB_XS1,x
        lda #SH_WAVEL1
mg_2    sta OB_SHP,x
        sta OB_T1,x
mg_3    lda temp1
        cmp #81
        bcc mg_x
        lda #T_MWALK
        jmp go_on
mg_x    rts

th_mwave
        lda temp1
        ldy #$08
        jsr blink
        lda #<(200*TICS)
        ldx #>(200*TICS)
        ldy xspd+1
        bpl mv_1
        lda #<-(200*TICS)
        ldx #>-(200*TICS)
mv_1    sta xmv
        stx xmv+1
        rts

; ===========================================================================
;  Ninja: faces Keen, jumps at him when he is about as high
; ===========================================================================
th_nstand
        jsr keen_rt
        jsr sp_250
        lda #SH_NINJAL1
        ldy #$20
        jsr face
        lda OB_Y                    ; more than 5 tiles above or below: wait
        sec
        sbc ky
        tax
        lda OB_Y1
        sbc ky+1
        tay
        lda OB_Y2
        sbc ky+2
        beq ns_1
        cmp #$FF
        bne ns_x
        cpy #$B0
        bcs ns_2
        rts
ns_1    cpy #$50
        bcc ns_2
        bne ns_x
        txa
        bne ns_x
ns_2    jsr rnd                     ; RndT() < tics*3
        cmp #TICS*3
        bcs ns_x
        lda #<350
        ldx #>350
        jsr neg_rnd
        lda #T_NJUMP
        sta think
ns_x    rts

th_njump
        ldy #SH_NINJUMPL
        jsr xsign
        cmp #1
        bne nj_1
        iny
nj_1    sty shape
        jsr gravity
        jsr move_obon
        and #BLOCK_DOWN
        beq ns_x
        lda #T_NSTAND
        sta think
        rts

; ===========================================================================
;  Foob: yells when it is on screen, then runs away from Keen
; ===========================================================================
th_fwalk
        lda #SH_FOOBL1
        ldy #$20
        jsr face
        TILEOF kx                   ; tx > ox && ty > oy && ox + 19 > tx
        sta sptx
        TILEOF ky
        sta spty
        lda oxt
        cmp sptx
        bcs fw_1
        adc #19
        cmp sptx
        bcc fw_1
        beq fw_1
        lda oyt
        cmp spty
        bcs fw_1
        jsr rnd                     ; RndT() < tics*2, and oy + 12 > ty
        cmp #TICS*2
        bcs fw_1
        lda oyt
        adc #12
        cmp spty
        bcc fw_1
        beq fw_1
        lda #0
        sta temp1
        sta temp1+1
        lda #T_FYELL
        sta think
        lda #S_YORPSCREAM
        jsr play_snd
fw_1    jsr gravity
        jsr move_obon
        ldx #50
        jmp turn_x

th_frun lda #SH_FOOBL1
        ldy #$08
        jsr face
        jsr gravity
        jsr move_obon
        lsr @                       ; BLOCK_LEFT: xspeed = -1
        bcc fu_1
        lda #$FF
        sta xspd
        sta xspd+1
        rts
fu_1    and #BLOCK_RIGHT/2          ; BLOCK_RIGHT: 1
        beq fu_x
        lda #1
        sta xspd
        lda #0
        sta xspd+1
fu_x    rts

th_fyell
        ldy #10                     ; FOOBYELL1 + ((inttime / 10) & 1)
        jsr halves
        lda #SH_FOOBYELL
        adc #0
        sta shape
        jsr t1_tics
        lda temp1
        cmp #25
        bcc fu_x
        lda OB_X                    ; x > Keen's: to the right
        cmp kx
        lda OB_X1
        sbc kx+1
        lda OB_X2
        sbc kx+2
        lda #T_FRUN
        sta think
        lda #0
        rol @
        eor #1
        lsr @
        jmp sp_250
