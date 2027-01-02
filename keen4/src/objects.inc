; ===========================================================================
;  objects.inc - everything that is not Keen (ck_play.c CK_PlayLoop, ck_obj.c),
;  and what Keen does with the level: poles, doors, switches, gems, things to
;  pick up (ck_keen.c; Omnispeak, GPL v2 or later)
;
;  The rules in keenlogic.inc work on one set of variables. An object that has
;  to move is copied there, and back again. Number 0 is Keen's own copy.
; ===========================================================================
NUMOBJ=96
OBJ=$7000                   ; (the same place as TILETAB, which is for loading)
oz_pos=OBJ                  ; 14 bytes: posx ... y2
o_x0=OBJ
o_x1h=OBJ+5*NUMOBJ
o_x2h=OBJ+7*NUMOBJ
o_y1h=OBJ+11*NUMOBJ
o_y2h=OBJ+13*NUMOBJ
oz_var=OBJ+14*NUMOBJ        ; 24 bytes: act ... deltay, and at OBJ2 deltax ... user3
OBJ2=$BAE0                  ; (to $BEFF)
o_act=oz_var
o_tim=oz_var+NUMOBJ
o_chunk=oz_var+2*NUMOBJ
o_vis=oz_var+3*NUMOBJ
o_dir=oz_var+4*NUMOBJ
o_diry=oz_var+5*NUMOBJ
o_clip=oz_var+6*NUMOBJ
o_zlay=oz_var+7*NUMOBJ
o_topti=oz_var+8*NUMOBJ
o_velx=oz_var+12*NUMOBJ
o_vely=oz_var+13*NUMOBJ
o_user1=oz_var+14*NUMOBJ
o_user2=oz_var+16*NUMOBJ
o_dy=oz_var+17*NUMOBJ
o_dx=OBJ2
o_wait=OBJ2+2*NUMOBJ
o_box=OBJ2+10*NUMOBJ        ; 1: see box in keenlogic.inc
o_free=OBJ2+8*NUMOBJ        ; = frees: a platform with no walls around it
o_lim=OBJ2+9*NUMOBJ         ; ... as far as this column or row
o_was=OBJ2+5*NUMOBJ         ; a stunned creature: what it was (W_...), for its stars
al=OBJ2+6*NUMOBJ            ; (collide) objects awake
cl=OBJ2+7*NUMOBJ            ; ... which of them have a rule for what they touch
o_kind=OBJ+33*NUMOBJ        ; K_...: what Keen and the shots have to know
o_on=OBJ+34*NUMOBJ          ; 0 asleep, 1 awake, 2 never sleeps, 3 gone when far away
; Keen's copy
kx=OBJ
ky=OBJ+2*NUMOBJ
kx1=OBJ+4*NUMOBJ
kx2=OBJ+6*NUMOBJ
ky2=OBJ+12*NUMOBJ
olist=OBJ+35*NUMOBJ         ; objects in the order they came
ofree=OBJ+36*NUMOBJ         ; numbers not in use
sq=OBJ+37*NUMOBJ            ; objects in this picture
cv=OBJ+38*NUMOBJ            ; cells under the sprites: 4 bytes each, 40 at most
CVMAX=40
INF=$A100                   ; from the level: map places with a number, 160 at most
inf_x=INF
inf_y=INF+160
inf_lo=INF+320
inf_hi=INF+480
chg_fl=INF+640              ; foreground tiles that turn into another one (64)
chg_fh=INF+704
chg_tl=INF+768
chg_th=INF+832
INFSAVE=$A500               ; ... as they were

; ---- the variables <-> object X -------------------------------------------------
objsave
        .rept 14,#
        lda posx+:1
        sta oz_pos+:1*NUMOBJ,x
        .endr
        .rept 19,#
        lda act+:1
        sta oz_var+:1*NUMOBJ,x
        .endr
        .rept 5,#
        lda deltax+:1
        sta OBJ2+:1*NUMOBJ,x
        .endr
        lda box
        sta o_box,x
        rts
objload
        .rept 14,#
        lda oz_pos+:1*NUMOBJ,x
        sta posx+:1
        .endr
        .rept 19,#
        lda oz_var+:1*NUMOBJ,x
        sta act+:1
        .endr
        .rept 5,#
        lda OBJ2+:1*NUMOBJ,x
        sta deltax+:1
        .endr
        lda o_box,x
        sta box
        rts

; no objects, then those of the level
spawn   lda #0
        sta o_kind                  ; (Keen: K_FRIEND)
        sta nobs
        sta cur
        ldx #NUMOBJ-2
sw_1    txa                         ; free: 1 ... NUMOBJ - 1, the lowest first
        eor #$FF
        clc
        adc #NUMOBJ
        sta ofree,x
        dex
        bpl sw_1
        lda #NUMOBJ-1
        sta nfree
        ldx #0
        ldy #0
sw_2    .rept 4,#
        lda INFSAVE+:1*256,x
        sta INF+:1*256,x
        .endr
        inx
        bne sw_2
        lda HDR+28
        sta ninf
        stx spi
sw_3    ldx spi
        cpx HDR+28
        bcs sw_e
        lda inf_hi,x
        jne sw_n
        lda inf_lo,x
        cmp #34                     ; shots for those who have few
        bne sw_4
        lda shots
        cmp #5
        jcs sw_n
        lda #68
sw_4    sec
        sbc #57
        cmp #12
        bcc sw_5
        adc #56                     ; (C=1) not a thing: a creature?
        jsr LVCODE
        jmp sw_n
sw_5    sta spn
        jsr newobj
        ldy spi
        lda inf_x,y
        sta o_x0+NUMOBJ,x
        lda inf_y,y
        sta o_x0+3*NUMOBJ,x
        lda spn
        sta o_user1,x
        tay
        lda it_spr,y
        sta o_chunk,x
        lda #2
        sta o_zlay,x
        lda #0
        sta o_clip,x
        lda #1
        sta o_kind,x
        lda #A_ITEM1
        jsr osetact
        lda #0
        sta o_on,x
sw_n    inc spi
        bne sw_3
sw_e    lda HDR+26
        cmp #2
        jeq LVCODE+14               ; the map: the flags
sw_x    rts
spi     dta 0
spn     dta 0
nobs    dta 0
nfree   dta 0
ninf    dta 0
cur     dta 0                       ; the object in the variables
diffic  dta 1                       ; 0 easy, 1 normal, 2 hard
oact    dta 0

; X = a new object (C=1: there is no room)
newobj  lda nfree
        jeq no_full
        dec nfree
        ldy nfree
        ldx ofree,y
        ldy nobs
        txa
        sta olist,y
        inc nobs
        lda #0
        .rept 35,#
        sta OBJ+:1*NUMOBJ,x
        .endr
        .rept 6,#
        sta OBJ2+:1*NUMOBJ,x
        .endr
        sta o_free,x
        sta o_box,x
        lda #NONE
        sta o_act,x
        sta o_chunk,x
        sta o_diry,x                ; (up)
        lda #1
        sta o_clip,x
        sta o_on,x
        clc
        rts
no_full sec
        rts

; object X gets action A like CK_SetAction (osetact2: CK_SetAction2). X stays
osetact sta oact
        ldy #0
        beq os_1
osetact2
        sta oact
        ldy #1
os_1    sty osk
        lda cur
        pha
        txa
        pha
        ldx cur
        jsr objsave
        pla
        sta cur
        pha
        tax
        jsr objload
        lda osk
        bne os_2
        lda oact
        sta act
        jsr setchunk
        lda clipd
        sta osk
        lda #0
        sta clipd
        jsr nextzero
        jsr phys
        lda osk
        sta clipd
        beq os_3
        jsr phys
        jmp os_3
os_2    lda oact
        jsr setact2
os_3    pla
        pha
        tax
        jsr objsave
        pla
        tay
        pla
        sta cur
        tya
        pha
        ldx cur
        jsr objload
        pla
        tax
        rts
osk     dta 0

; ---- wake the objects near the picture, run those awake -------------------------------
objects lda nobs
        jeq sw_x
        ldx #0
        jsr objsave
        lda scrx+1                  ; (the border keeps these above 0)
        tax
        dex
        stx wx0
        clc
        adc #21
        sta wx1
        adc #3
        sta ax1
        lda scrx+1
        sec
        sbc #4
        bcs ob_1
        lda #0
ob_1    sta ax0
        lda scry+1
        tax
        dex
        stx wy0
        clc
        adc #14
        sta wy1
        adc #3
        sta ay1
        lda scry+1
        sec
        sbc #4
        bcs ob_2
        lda #0
ob_2    sta ay0
        lda tt
        asl @
        sta tt2
        lda #0
        sta obi
ob_l    ldy obi
        cpy nobs
        jcs ob_x
        ldx olist,y
        lda o_box,x
        jne ob_bx
        lda o_on,x
        bne ob_3
        lda o_x2h,x                 ; asleep
        cmp wx0
        jcc ob_n
        lda wx1
        cmp o_x1h,x
        jcc ob_n
        lda o_y2h,x
        cmp wy0
        jcc ob_n
        lda wy1
        cmp o_y1h,x
        jcc ob_n
        inc o_on,x
        bne ob_5
ob_3    cmp #2
        beq ob_5
        lda o_x2h,x
        cmp ax0
        bcc ob_4
        lda ax1
        cmp o_x1h,x
        bcc ob_4
        lda o_y2h,x
        cmp ay0
        bcc ob_4
        lda ay1
        cmp o_y1h,x
        bcs ob_5
ob_4    lda o_on,x
        cmp #3
        jeq ob_del
        jsr rnd                     ; far away
        ldy dark                    ; (at the start all of them)
        bne ob_9
        cmp tt2
        bcs ob_5
ob_9    lda #0
        sta o_on,x
        beq ob_n
ob_5    lda o_act,x
        cmp #A_ITEM1
        jeq ob_i
        cmp #A_ITEM2
        jeq ob_i
        cmp LVCODE+5                ; a platform that waits for Keen
        bne ob_8
        cpx plat
        beq ob_6
        lda #0
        sta o_dy,x
        sta o_dy+NUMOBJ,x
        beq ob_7
ob_8    cmp LVCODE+6                ; one that moves, and not into another tile
        bne ob_6
        lda o_free,x
        cmp frees
        bne ob_6
        jsr fastp
        bcc ob_n
ob_6    stx cur
        jsr objload
        jsr run_action
        ldx cur
        lda act
        cmp #NONE
        jeq ob_del
        jsr objsave                 ; (nx, ny stay: see pushy)
        lda act
        cmp LVCODE+6
        bne ob_n
        jsr isfree
        jmp ob_n
ob_7    jsr nextzero
ob_n    inc obi
        jmp ob_l
ob_bx   jsr boxrect                 ; its tiles are t1, t1+1, t2, t2+1
        lda o_on,x
        bne ob_b2
        lda t1+1
        cmp wx0
        bcc ob_n
        lda wx1
        cmp t1
        bcc ob_n
        lda t2+1
        cmp wy0
        bcc ob_n
        lda wy1
        cmp t2
        bcc ob_n
        inc o_on,x
        jmp ob_5
ob_b2   lda t1+1
        cmp ax0
        jcc ob_4
        lda ax1
        cmp t1
        jcc ob_4
        lda t2+1
        cmp ay0
        jcc ob_4
        lda ay1
        cmp t2
        jcc ob_4
        jmp ob_5
boxrect jsr boxof                   ; columns t1 to t1+1, rows t2 to t2+1 of object X
        clc
        lda o_x0,x
        adc bx_wl,y
        lda o_x0+NUMOBJ,x
        sta t1
        adc bx_wh,y
        sta t1+1
        clc
        lda o_x0+2*NUMOBJ,x
        adc bx_hl,y
        lda o_x0+3*NUMOBJ,x
        sta t2
        adc bx_hh,y
        sta t2+1
        rts
ob_i    jsr nextzero
        lda o_tim,x                 ; things to pick up: two pictures, 20 tics each
        clc
        adc tt
        cmp #20
        bcc ob_i1
        sbc #20
        pha
        lda o_act,x
        eor #A_ITEM1^A_ITEM2
        sta o_act,x
        ldy o_user1,x
        lda it_spr,y
        cmp o_chunk,x
        bne ob_i2
        clc
        adc #1
ob_i2   sta o_chunk,x
        pla
ob_i1   sta o_tim,x
        jmp ob_n
ob_del  jsr objdel                  ; it is over
        jmp ob_l

; platform X moves with no walls around and nothing that stops it: what t_axis and
; phys would do. o_lim: how far this is known, see isfree. C=1: it has to be looked at
fastp   lda tt                      ; 12 a tic
        asl @
        adc tt
        asl @
        asl @
        sta fpd
        ldy #0
        lda o_dir,x
        jeq fq_v
        bmi fq_l
        lda o_x2h-NUMOBJ,x          ; right
        adc fpd
        lda o_x2h,x
        adc #0
        cmp o_lim,x
        beq fq_r
        bcs fq_x
fq_r    lda fpd
        jmp fq_h
fq_l    jsr fpneg
        lda o_x1h-NUMOBJ,x
        adc fpd
        lda o_x1h,x
        adc #$FF
        cmp o_lim,x
        bcc fq_n
        lda fpd
fq_h    sta nx
        sty nx+1
        sta o_dx,x
        tya
        sta o_dx+NUMOBJ,x
        ldy #0
        sty ny
        sty ny+1
        FQADD OBJ,nx                ; posx, x1, x2, xm
        FQADD OBJ+4*NUMOBJ,nx
        FQADD OBJ+6*NUMOBJ,nx
        FQADD OBJ+8*NUMOBJ,nx
        clc
fq_x    rts
fq_n    sec
        rts
fq_v    lda o_diry,x
        bmi fq_u
        lda o_y2h-NUMOBJ,x          ; down
        adc fpd
        lda o_y2h,x
        adc #0
        cmp o_lim,x
        beq fq_d
        bcs fq_x
fq_d    lda fpd
        jmp fq_w
fq_u    jsr fpneg
        lda o_y1h-NUMOBJ,x
        adc fpd
        lda o_y1h,x
        adc #$FF
        cmp o_lim,x
        bcc fq_n
        lda fpd
fq_w    sta ny
        sty ny+1
        sta o_dy,x
        tya
        sta o_dy+NUMOBJ,x
        ldy #0
        sty nx
        sty nx+1
        FQADD OBJ+2*NUMOBJ,ny       ; posy, y1, y2
        FQADD OBJ+10*NUMOBJ,ny
        FQADD OBJ+12*NUMOBJ,ny
        clc
        rts
fpneg   lda #0                      ; fpd = -fpd, Y = its high byte, C=0
        sec
        sbc fpd
        sta fpd
        ldy #$FF
        clc
        rts
.macro FQADD
        clc
        lda :1,x
        adc :2
        sta :1,x
        lda :1+NUMOBJ,x
        adc :2+1
        sta :1+NUMOBJ,x
.endm

; the platform in the variables: if nothing around it stops anything, o_free = frees
; and o_lim = the last column or row its front may get to (four more at most).
; Foreground tiles that change by themselves count as walls
isfree  lda #0
        sta o_free,x
        lda topti
        ora botti
        ora leftti
        ora rightti
        jne fq_x
        lda x1+1
        sta fx0
        lda x2+1
        sta fx1
        ldy y1+1                    ; rows: what clipvert and cliphorz look at
        ldx y2+1
        cpx y1+1
        bne if_1
        dey
        inx
if_1    sty fy0
        stx fy1
        jsr clean
        jcs fq_x
        ldx cur
        lda frees
        sta o_free,x
        lda #4
        sta fpn
        lda dir
        beq if_v
        bmi if_l
        lda x2+1
if_2    sta o_lim,x                 ; right
        cmp HDR
        beq if_x
        adc #1
        jsr if_col
        bcs if_x
        lda fx0
        ldx cur
        dec fpn
        bpl if_2
if_x    rts
if_l    lda x1+1
if_3    sta o_lim,x
        cmp #1
        beq if_x
        sbc #1
        jsr if_col
        bcs if_x
        lda fx0
        ldx cur
        dec fpn
        bpl if_3
        rts
if_col  sta fx0                     ; column A ahead: C=1 something is there
        sta fx1
        tax
        ldy y1+1
        jsr stops
        beq if_s
        jmp clean
if_s    sec
        rts
if_v    lda diry
        bmi if_u
        lda y2+1                    ; down: the tile below the front counts, too
if_4    sta o_lim,x
        sta fpc2
        clc
        adc #1
        ldx x1+1
        tay
        jsr stops
        beq if_x
        ldy fpc2
        iny
        iny
        jsr if_row
        bcs if_x
        ldy fpc2
        iny
        tya
        ldx cur
        dec fpn
        bpl if_4
        rts
if_u    lda y1+1
if_5    sta o_lim,x
        sta fpc2
        cmp #3
        bcc if_x
        sbc #1
        ldx x1+1
        tay
        jsr stops
        beq if_x
        ldy fpc2
        dey
        dey
        jsr if_row
        bcs if_x
        ldy fpc2
        dey
        tya
        ldx cur
        dec fpn
        bpl if_5
        rts
if_row  cpy HDR+1
        bcs if_s
        sty fy0
        sty fy1
; C=0: nothing in columns fx0-fx1, rows fy0-fy1 stops anything
clean   lda fy0
        sta fpy
cn_1    lda fx0
        sta fpc
cn_2    ldx fpc
        ldy fpy
        jsr fgat
        lda (ptop),y
        ora (pbot),y
        ora (pleft),y
        ora (pright),y
        jne if_s
        jsr fgtim
        tax
        beq cn_3
        lda tim_plane-1,x
        jne if_s
cn_3    inc fpc
        lda fx1
        cmp fpc
        bcs cn_2
        inc fpy
        lda fy1
        cmp fpy
        bcs cn_1
        clc
        rts
; Z=1: the place in column X, row Y stops platforms
stops   jsr infoat
        jne sto_1
        lda inf_lo,x
        cmp #$1F
        jne sto_1
        lda inf_hi,x
sto_1    rts
frees   dta 1                       ; another number after each change of a foreground tile or such a place
fpd     dta 0
fpn     dta 0
fpc     dta 0
fpc2    dta 0
fpy     dta 0
fx0     dta 0
fx1     dta 0
fy0     dta 0
fy1     dta 0

objdel  ldy nfree                   ; object X, number obi in the list, goes
        txa
        sta ofree,y
        inc nfree
        ldy obi
ob_d1   iny
        cpy nobs
        bcs ob_d2
        lda olist,y
        sta olist-1,y
        jmp ob_d1
ob_d2   dec nobs
        rts
; object X goes, if it is there; obi stays at the same one
objdrop ldy #0
or_1    cpy nobs
        bcs or_x
        txa
        cmp olist,y
        beq or_2
        iny
        bne or_1
or_2    lda obi
        pha
        sty obi
        jsr objdel
        pla
        cmp obi
        beq or_3
        bcc or_3
        sbc #1
or_3    sta obi
or_x    rts
ob_x    lda #0
        sta cur
        tax
        jmp objload
obi     dta 0
wx0     dta 0
wx1     dta 0
wy0     dta 0
wy1     dta 0
ax0     dta 0
ax1     dta 0
ay0     dta 0
ay1     dta 0
tt2     dta 0

; ---- after the moves: gone at the bottom of the map; shots that hit something --------------
objdraw lda #0
        sta obi
        ldx HDR+1
        dex
        stx wy1
od_l    ldy obi
        cpy nobs
        bcs od_x
        ldx olist,y
        lda o_on,x
        beq od_n
        lda o_box,x
        beq od_3
        jsr boxrect
        lda t2+1
        jmp od_4
od_3    lda o_y2h,x
od_4    cmp wy1
        bcc od_1
        jsr objdel
        jmp od_l
od_1    lda o_vis,x
        beq od_n
        lda #0
        sta o_vis,x
        ldy o_act,x
        lda a_draw,y
        beq od_n
        tay
        lda JT_DRAW,y
        sta od_2+1
        lda JT_DRAW+1,y
        sta od_2+2
        txa
        pha
        ldx #0
        jsr objsave
        pla
        tax
        stx cur
        jsr objload
od_2    jsr $FFFF
        ldx cur
        jsr objsave
        txa
        pha
        ldx #0
        stx cur
        jsr objload
        pla
        tax
        lda o_act,x
        cmp #NONE
        bne od_n
        jsr objdel                  ; (at a wall)
        jmp od_l
od_n    inc obi
        bne od_l
od_x    rts

; ===========================================================================
;  what touches what (CK_PlayLoop): Keen and all others, then the others
; ===========================================================================
collide lda #0
        sta cpi
cp_1    ldy cpi
        cpy nobs
        jcs cp_2
        ldx olist,y
        lda o_on,x
        jeq cp_n
        ldy act                     ; one of them needs a rule
        lda a_col,y
        bne cp_3
        ldy o_act,x
        lda a_col,y
        jeq cp_n
cp_3    lda o_x1h,x                 ; (high bytes first: most are far away)
        cmp x2+1
        beq cp_4
        jcs cp_n
cp_4    lda o_x2h,x
        cmp x1+1
        bcc cp_n
        lda o_y1h,x
        cmp y2+1
        beq cp_5
        bcs cp_n
cp_5    lda o_y2h,x
        cmp y1+1
        bcc cp_n
        lda o_x1h-NUMOBJ,x          ; x1 of it < x2 of Keen ...
        cmp x2
        lda o_x1h,x
        sbc x2+1
        bcs cp_n
        lda x1
        cmp o_x2h-NUMOBJ,x
        lda x1+1
        sbc o_x2h,x
        bcs cp_n
        lda o_y1h-NUMOBJ,x
        cmp y2
        lda o_y1h,x
        sbc y2+1
        bcs cp_n
        lda y1
        cmp o_y2h-NUMOBJ,x
        lda y1+1
        sbc o_y2h,x
        bcs cp_n
        stx slf
        stx cpa
        ldy act                     ; Keen's rule, then the other's
        lda a_col,y
        jsr rule
        ldx cpa
        stx slf
        lda eaten
        bne cp_n
        sta oth
        ldy o_act,x
        lda a_col,y
        jsr rule
        ldy cpi
        cpy nobs
        bcs cp_2
        lda olist,y
        cmp cpa                     ; (not if it is gone)
        jne cp_1
cp_n    inc cpi
        jmp cp_1

cp_2    jsr clists                  ; the others: a pair needs one with a rule
        lda #0
        sta cpi
cp_i    ldy cpi
        cpy nal
        bcs cp_x
        ldx al,y
        sty cpj
        stx cpa
        ldy o_act,x
        lda a_col,y
        sta cpr
        beq cp_j
        cmp #2*CJ_LETHAL            ; (that one is for Keen only)
        bne cp_j
        lda #0
        sta cpr
cp_j    lda cpr
        beq cp_6
        inc cpj                     ; it has one: all after it
        ldy cpj
        cpy nal
        bcc cp_7
cp_in   inc cpi
        bne cp_i
cp_x    rts
cp_6    ldx #0                      ; it has none: those with one
cp_8    cpx ncl
        beq cp_in
        lda cl,x
        cmp cpj
        beq cp_9
        bcs cp_a
cp_9    inx
        bne cp_8
cp_a    sta cpj
        tay
cp_7    lda al,y
        tay
        ldx cpa
        jsr overlap
        bcs cp_j
        sty cpb
        stx slf                     ; the earlier one's rule first
        sty oth
        ldy o_act,x
        lda a_col,y
        jsr rule
        lda cpb
        sta slf
        tax
        lda cpa
        sta oth
        ldy o_act,x
        lda a_col,y
        jsr rule
        jsr clists
        ldx cpa
        ldy o_act,x
        lda a_col,y
        sta cpr
        jmp cp_j
cpi     dta 0
cpj     dta 0
cpa     dta 0
cpb     dta 0
cpr     dta 0
nal     dta 0
ncl     dta 0
slf     dta 0                       ; a rule: what it is for, and what that touches (0: Keen)
oth     dta 0

; rule A of object X
rule    tay
        beq cp_x
        lda JT_COL,y
        sta ru_1+1
        lda JT_COL+1,y
        sta ru_1+2
ru_1    jmp $FFFF

clists  ldy #0
        sty nal
        sty ncl
        sty t0
cz_1    cpy nobs
        jeq cp_x
        ldx olist,y
        lda o_on,x
        beq cz_2
        txa
        ldx nal
        sta al,x
        inc nal
        stx t0+1
        tax
        lda o_act,x
        tax
        lda a_col,x
        beq cz_2
        cmp #2*CJ_LETHAL
        beq cz_2
        ldx ncl
        lda t0+1
        sta cl,x
        inc ncl
cz_2    iny
        bne cz_1

; C=0: the hitboxes of objects X and Y overlap. X, Y stay
overlap lda o_x1h-NUMOBJ,x
        cmp o_x2h-NUMOBJ,y
        lda o_x1h,x
        sbc o_x2h,y
        bcs ov_x
        lda o_x1h-NUMOBJ,y
        cmp o_x2h-NUMOBJ,x
        lda o_x1h,y
        sbc o_x2h,x
        bcs ov_x
        lda o_y1h-NUMOBJ,x
        cmp o_y2h-NUMOBJ,y
        lda o_y1h,x
        sbc o_y2h,y
        bcs ov_x
        lda o_y1h-NUMOBJ,y
        cmp o_y2h-NUMOBJ,x
        lda o_y1h,y
        sbc o_y2h,x
ov_x    rts

; ---- CK_KeenSpecialColFunc: looking, on a pole, at an edge
c_busy  lda o_kind,x
        cmp #K_DEADLY
        jeq kill
        cmp #K_BERKELOID
        jeq kill
        cmp #K_PLAT
        jeq cq_2
        cmp #K_BOUNDER
        bne ov_x
        lda #1
        sta zlay
cq_2    lda #1
        sta clipd
        lda #A_FALL1
        jsr setact2
        lda #0
        sta jmpt
        sta velx
        sta vely
        ldx slf
        lda o_kind,x
        cmp #K_PLAT
        beq pushy
        jmp pushxy
; ---- CK_KeenColFunc
c_keen  lda o_kind,x
        cmp #K_ITEM
        jeq take
        cmp #K_PLAT
        beq ck_1
        cmp #K_BOUNDER
        jeq pushxy
        cmp #K_LINDSEY
        bne ck_7
        lda #M_LINDSEY
ck_8    sta msgq
        jmp objdrop
ck_7
        cmp #K_FOOT
        bne ck_5
        lda #2
        bne ck_6
ck_5
        cmp #K_COUNCIL
        bne ck_4
        ldy topti
        jeq c_none
        lda LVCODE+7                ; the janitor
        beq ck_9
        lda #M_JANITOR
        bne ck_8
ck_9    inc council
        SND COUNCIL
        lda #M_COUNCIL
        sta msgq
        lda #1
ck_6    sta leave
        rts
ck_4    cmp #K_STUNNED
        jne c_none
        lda o_was,x
        cmp #W_BOUNDER
        jne ov_x
ck_1    lda plat
        jne ov_x
; ---- CK_PhysPushY: object X carries Keen
pushy   sec
        lda y2
        sbc o_y1h-NUMOBJ,x
        sta t1
        lda y2+1
        sbc o_y1h,x
        sta t1+1
        jmi ov_x
        jsr relf
        SCMP t2,t1
        jmi ov_x
        stx plat
        sec
        lda #0
        sbc t1
        sta ny
        lda #0
        sbc t1+1
        sta ny+1
        ldx act                     ; not down to the ground now
        lda a_stick,x
        pha
        lda #0
        sta a_stick,x
        jsr phys
        ldx act
        pla
        sta a_stick,x
onplat  lda botti
        bne py_x
        lda #$19
        sta topti
py_x    rts
relf    sec                         ; t2 = how much more he came down than X
        lda deltay
        sbc o_dy,x
        sta t2
        lda deltay+1
        sbc o_dy+NUMOBJ,x
        sta t2+1
        rts

; ---- CK_PhysPushXY: ... or pushes him
pushxy  jsr nextzero
        sec                         ; pxd = 1 + its way to the right less Keen's
        lda o_dx,x
        sbc deltax
        sta pxd
        lda o_dx+NUMOBJ,x
        sbc deltax+1
        sta pxd+1
        inw pxd
        sec                         ; from the left: x2 - Keen's x1 (they overlap: above 0)
        lda o_x2h-NUMOBJ,x
        sbc x1
        sta t1
        lda o_x2h,x
        sbc x1+1
        sta t1+1
        jmi pq_1
        ora t1
        jeq pq_1
        SCMP pxd,t1
        jmi pq_1
        mwa t1 nx
        lda #0
        sta velx
        jsr simple
        lda #1
        sta rightti
        rts
pq_1    sec                         ; from the right
        lda x2
        sbc o_x1h-NUMOBJ,x
        sta t1
        lda x2+1
        sbc o_x1h,x
        sta t1+1
        bmi pq_2
        ora t1
        beq pq_2
        sec                         ; (1 - way = 2 - pxd)
        lda #2
        sbc pxd
        sta t2
        lda #0
        sbc pxd+1
        sta t2+1
        SCMP t2,t1
        bmi pq_2
        mwa t1 nx
        NEGW nx
        lda #0
        sta velx
        jsr simple
        lda #1
        sta leftti
        rts
pq_2    jsr relf                    ; on top of it
        sec
        lda y2
        sbc o_y1h-NUMOBJ,x
        sta t1
        lda y2+1
        sbc o_y1h,x
        sta t1+1
        bmi pq_3
        SCMP t2,t1
        bmi pq_3
        stx plat
        mwa t1 ny
        NEGW ny
        jsr simple
        jmp onplat
pq_3    sec                         ; below it
        lda o_y2h-NUMOBJ,x
        sbc y1
        sta t1
        lda o_y2h,x
        sbc y1+1
        sta t1+1
        bmi pq_x
        SCMP t2,t1
        bmi pq_x
        mwa t1 ny
        jsr phys
        lda #$19
        sta botti
pq_x    rts
pxd     dta a(0)

; ---- CK_KeenRidePlatform (X = plat)
ride    lda x2
        cmp o_x1h-NUMOBJ,x
        lda x2+1
        sbc o_x1h,x
        bcc rp_off
        lda o_x2h-NUMOBJ,x
        cmp x1
        lda o_x2h,x
        sbc x1+1
        bcc rp_off
        bit deltay+1
        bpl rp_1
        lda o_dy+NUMOBJ,x           ; he jumps: with its push
        bpl rp_off
        sta ny+1
        lda o_dy,x
        sta ny
        lda #0
        sta nx
        sta nx+1
        jsr simple
rp_off  lda #0
        sta plat
        rts
rp_1    lda o_dx,x
        sta nx
        lda o_dx+NUMOBJ,x
        sta nx+1
        clc                         ; y1 - y2 - 16
        lda o_y1h-NUMOBJ,x
        sbc y2
        sta ny
        lda o_y1h,x
        sbc y2+1
        sta ny+1
        sbw ny #15
        jsr simple
        ldx plat
        lda o_x0,x
        and #31
        ora posx
        sta posx
        lda botti
        bne rp_off
        lda #$19
        sta topti
        rts

; ---- shots
isshot  ldy oth                     ; Z=1: a shot touches it
        lda o_kind,y
        cmp #K_SHOT
        rts
shothit ldx oth                     ; CK_ShotHit
        SND HIT
        lda #K_FRIEND
        sta o_kind,x
        lda #A_HIT1
        jmp osetact2
stun    sta stact                   ; CK_StunCreature: object slf gets action A, stars Y
        sty stwas
        jsr shothit
        ldx slf
        lda stwas
        sta o_was,x
stun2   lda #0
        sta o_user1,x
        sta o_user1+NUMOBJ,x
        sta o_user2,x
        lda stact
        jsr osetact2
        lda #K_STUNNED
        sta o_kind,x
        lda o_vely,x                ; up a bit
        sec
        sbc #$18
        bpl sn_2
        cmp #<[-$30]
        bcs sn_2
        lda #<[-$30]
sn_2    sta o_vely,x
c_none  rts
stact   dta 0
stwas   dta 0

c_lethal
        lda oth                     ; CK_LethalCol, CK_DeadlyCol
        bne c_none
        jmp kill
c_deadly
        lda oth
        jeq kill
        jsr isshot
        bne c_none
        jmp shothit

; ---- CK_BasicDrawFunc2, 3: turn round at walls and edges (3: and at dangerous ground)
d_walk3 ldy #2
        ldx #8
        bne wk_1
d_walkb ldy #2
        bne wk_0
d_walk2 ldy #1
wk_0    ldx #$FF
wk_1    lda dir
        cmp #1
        bne wk_2
        lda leftti
        bne wk_t1
        beq wk_3
wk_2    lda rightti
        bne wk_t1
wk_3    lda topti
        beq wk_t
        stx t0
        cmp t0
        bcc c_none
        bcs wk_t
wk_t1   ldy #1
wk_t    sbw posx deltax
        dey
        bne wk_t
        jsr turnd
        jsr rnd
        lsr @
        lsr @
        lsr @
        lsr @
        lsr @
        sta wait
        lda act
        jmp setact2
turnd   lda #0
        sec
        sbc dir
        sta dir
        rts

; ---- CK_BasicDrawFunc4: a stunned creature
d_stunned
        lda #0
        ldy topti
        bne su_1
        ldy leftti
        bne su_2
        ldy rightti
        beq su_3
su_2    sta velx
su_3    ldy botti
        beq su_4
        sta vely
        bne su_4                    ; (Y)
su_1    sta velx
        sta vely
        ldx act
        lda a_next,x
        cmp #NONE
        beq su_4
        jsr setact2
su_4    lda user1                   ; the stars' pictures
        clc
        adc tt
        cmp #11
        bcc su_5
        sbc #10
        ldx user2
        inx
        cpx #3
        bcc su_6
        ldx #0
su_6    stx user2
su_5    sta user1
        rts

take
        lda #0
        sta o_kind,x
        lda #3
        sta o_zlay,x
        ldy o_user1,x
        lda it_taken,y
        sta o_chunk,x
        txa
        pha
        tya
        jsr gain
        pla
        tax
        lda #A_NOTIFY
        jmp osetact2

; Keen gets thing A: 0-3 gems, 4-9 points, 10 a life, 11 shots
gain    tay
        lda it_snd,y
        jsr play
        cpy #4
        bcs ga_1
        lda gems,y
        adc #1
        sta gems,y
        rts
ga_1    cpy #10
        beq ga_life
        bcs ga_shot
        sed                         ; points, in hundreds
        clc
        lda score
        adc it_pts,y
        sta score
        lda score+1
        adc #0
        sta score+1
        lda score+2
        adc #0
        sta score+2
        lda score                   ; a life at 20,000, 40,000, 80,000 ...
        cmp nextlife
        lda score+1
        sbc nextlife+1
        lda score+2
        sbc nextlife+2
        bcc ga_2
        inc lives
        SND EXTRA
        clc
        lda nextlife
        adc nextlife
        sta nextlife
        lda nextlife+1
        adc nextlife+1
        sta nextlife+1
        lda nextlife+2
        adc nextlife+2
        sta nextlife+2
ga_2    cld
        rts
ga_life inc lives
        rts
ga_shot lda #5
        ldy diffic
        bne ga_s1
        lda #8
ga_s1   clc
        adc shots
        sta shots
        rts
gems    dta 0,0,0,0
score   dta 0,0,0                   ; hundreds, decimal
nextlife dta 0,2,0
drops   dta 0
lives   dta 3
shots   dta 5

; ---- CK_KeenCheckSpecialTileInfo: the tiles Keen is in ------------------------------------
special lda HDR+26
        cmp #2
        jeq LVCODE+11               ; the map
        lda moon
        cmp #1
        bne sc_0
        dec moon
sc_0    jsr tbox
        lda tby
        sta sprow
sc_1    lda tby+1
        cmp sprow
        bcc sc_x
        lda tbx
        sta spcol
sc_2    lda tbx+1
        cmp spcol
        bcc sc_nr
        ldx spcol
        ldy sprow
        jsr fgat
        lda (pmisc),y
        and #$7F
        beq sc_n
        cmp #3
        beq sc_kill
        bcc sc_n
        cmp #5
        jcc sc_drop
        cmp #7
        bcc sc_n
        cmp #11
        bcc sc_gem
        cmp #16
        beq sc_moon
        cmp #21
        bcc sc_n
        cmp #30
        bcc sc_item
sc_n    inc spcol
        bne sc_2
sc_nr   inc sprow
        bne sc_1
sc_x    rts
sc_kill jsr kill
        jsr tbox                    ; (another hitbox)
        jmp sc_n
sc_moon lda moon
        bne sc_n
        inc moon
        bne sc_n
moon    dta 0                       ; 1: he is where he can see it, 2: has seen it
sc_gem  sbc #6                      ; a place for gem A (C=0: - 7)
        sta spn
        lda sprow
        cmp tby+1
        bne sc_x
        lda topti
        beq sc_x
        lda act
        cmp #A_PLACEGEM
        beq sc_x
        ldx spn
        lda gems,x
        beq sc_x
        ldy spcol                     ; he stands at x * 256 - 64
        dey
        cpy posx+1
        bne sc_g1
        lda posx
        cmp #$C0
        bne sc_g1
        dec gems,x
        lda #A_PLACEGEM
        jmp setact2
sc_g1   sty user1+1
        lda #$C0
        sta user1
        lda #A_SLIDE
        sta act
        rts
sc_item sbc #16                     ; thing A (C=0: - 17)
        sta spn
        jsr sc_zero
        lda spn
        jsr gain
        ldy spn
        lda it_taken,y
        jsr sc_note
        jmp sc_n
sc_drop jsr sc_zero                 ; a drop of water
        jsr sc_new
        bcs sc_d1
        lda #0
        sta o_clip,x
        sta o_diry,x
        lda #A_LIFE1
        jsr osetact
sc_d1   SND CENTILIFE
        inc drops
        lda drops
        cmp #100
        jne sc_n
        lda #0
        sta drops
        inc lives
        SND EXTRA
        lda #SPLASH
        jsr sc_note
        jmp sc_n
sc_zero ldx spcol                     ; the tile goes
        ldy sprow
        lda #0
        sta chl
        sta chh
        jmp change
sc_new  jsr newobj                  ; a new object there, in front of everything
        bcs sc_y
        lda spcol
        sta o_x0+NUMOBJ,x
        lda sprow
        sta o_x0+3*NUMOBJ,x
        lda #3
        sta o_zlay,x
sc_y    rts
sc_note pha                         ; picture A goes up
        jsr sc_new
        pla
        bcs sc_y
        sta o_chunk,x
        lda #A_NOTIFY
        jsr osetact
        lda #0
        sta o_clip,x
        rts
spcol     dta 0
sprow    dta 0
tbx     dta 0,0
tby     dta 0,0
; the tiles Keen touches; swimming, he has another box
tbox    lda clipd
        cmp #2
        beq tb_s
        lda x1+1
        sta tbx
        lda x2+1
        sta tbx+1
        lda y1+1
        sta tby
        lda y2+1
        sta tby+1
        rts
tb_s    lda posx+1
        sta tbx
        lda posx
        cmp #$80
        lda posx+1
        adc #2
        sta tbx+1
        lda posy+1
        sta tby
        lda posy
        cmp #$80
        lda posy+1
        adc #1
        sta tby+1
        rts

; X = entry for column X, row Y of the numbered map places. Z=0: none, X = after the last
infoat  stx t1
        sty t1+1
        ldx #0
ia_1    cpx ninf
        beq ia_x
        lda inf_x,x
        cmp t1
        bne ia_2
        lda inf_y,x
        cmp t1+1
        beq ia_3
ia_2    inx
        bne ia_1
ia_x    lda #1
ia_3    rts

; its number as a place: t2 = row, t2+1 = column (0, 0 if there is none)
target  jsr infoat
        bne tg_0
        lda inf_lo,x
        sta t2
        lda inf_hi,x
        sta t2+1
        rts
tg_0    lda #0
        sta t2
        sta t2+1
        rts

; the tile that fgat found turns into the next one (chl, chh). C=0: it has none
nexttile
        sty t1
        lda ptop+1
        and #1
        sta t1+1
        ldx HDR+29
nt_1    dex
        bmi nt_no
        lda chg_fl,x
        cmp t1
        bne nt_1
        lda chg_fh,x
        cmp t1+1
        bne nt_1
        lda chg_tl,x
        sta chl
        lda chg_th,x
        sta chh
        sec
        rts
nt_no   clc
        rts

unfree  txa                         ; (X, Y stay)
        pha
        ldx #NUMOBJ-1
        lda #0
uf_1    sta o_free,x
        dex
        bpl uf_1
        lda #1
        sta frees
        pla
        tax
        rts

; the tile in column X, row Y turns into the next one. C=0: it has none
turn    stx tnx
        sty tny
        jsr fgat
        jsr nexttile
        bcc nt_no
        ldx tnx
        ldy tny
        jsr change
        sec
        rts
tnx     dta 0
tny     dta 0

; ===========================================================================
;  poles
; ===========================================================================
; column X, row Y: Z=1 if there is a pole
polat   jsr fgat
        lda (pmisc),y
        and #$7F
        cmp #1
        rts

climb   lda polew                   ; CK_KeenTryClimbPole: C=1 he holds on to one
        cmp #19
        bcc cb_no
        lda ydir
        bpl cb_1
        lda y1
        cmp #256-96
        lda y1+1
        adc #0
        tay
        jmp cb_2
cb_1    ldy y2+1
        iny
cb_2    ldx xm+1
        jsr polat
        bne cb_no
        ldx xm+1
        dex
        stx posx+1
        ldy #128
        sty posx
        lda #0
        sta nx
        sta nx+1
        sta clipd
        ldy #32
        ldx ydir
        bpl cb_3
        ldy #<[-32]
        lda #$FF
cb_3    sty ny
        sta ny+1
        lda #A_POLE
        sta act
        sec
        rts
cb_no   clc
        rts

polekeys                            ; CK_KeenPoleHandleInput
        lda xdir
        beq pk_1
        sta dir
pk_1    jsr newshot
        bcc pk_2
        ldx ydir
        inx
        lda polesh,x
        sta act
pk_2    lda jmpp
        beq pk_x
        lda jmpw
        bne pk_x
        inc jmpw
        jsr poleoff
        lda #<[-20]
        sta vely
        lda #1
        sta clipd
        sta diry
        lda #10
        sta jmpt
        lda #0
        sta polew
        lda #A_JUMP1
        sta act
        SND JUMP
pk_x    rts
poleoff ldx xdir                    ; 8 a tic to the side he goes
        beq pf_1
        ldx #8
        lda xdir
        bpl pf_1
        ldx #<[-8]
pf_1    stx velx
        rts

t_pole  lda ydir
        beq pz_1
        bmi pz_up
pz_down lda #A_POLEDN1
        sta act
        lda #1
        sta diry
        jmp t_poledn
pz_up   lda #A_POLEUP1
        sta act
        lda #$FF
        sta diry
        rts
pz_1    lda xdir                    ; on the ground: off to the side
        beq polekeys
        ldx xm+1
        ldy y2+1
        iny
        jsr fgat
        lda (ptop),y
        jeq polekeys
        lda #0
        sta velx
        sta diry
        inc diry
pz_fall SND FALL
        lda #0
        sta vely
        sta jmpt
        lda #1
        sta clipd
        lda #A_FALL1
        sta act
        rts

t_poleup
        ldx xm+1
        ldy y1+1
        jsr polat
        beq pz_u1
        lda #0                      ; the upper end
        sta ny
        sta ny+1
        lda #A_POLE
        sta act
        jmp polekeys
pz_u1    lda ydir
        jmi polekeys
        beq pz_u2
        jsr pz_down
        jmp polekeys
pz_u2    sta diry
        lda #A_POLE
        sta act
        jmp polekeys

t_poledn
        lda y2
        cmp #64
        lda y2+1
        sbc #0
        tay
        ldx xm+1
        jsr polat
        beq pd_1
        jsr poleoff                 ; the lower end
        jmp pz_fall
pd_1    lda ydir
        beq pz_u2
        bpl pd_2
        jsr pz_up
pd_2    jmp polekeys

d_poledn                            ; down to the ground?
        ldx xm+1
        ldy y2+1
        jsr fgat
        lda (ptop),y
        cmp #1
        jne pk_x
        lda y2                      ; - (y2 & 255) - 1
        eor #$FF
        sta t1
        lda #$FF
        sta t1+1
        jsr updy
        lda #1
        sta clipd
        lda #A_LOOKD1
        jmp setact2

; ===========================================================================
;  switches, doors, gems
; ===========================================================================
pressup ldx xm+1                    ; CK_KeenPressUp: C=1 there is something
        ldy y1+1
        jsr fgat
        lda (pmisc),y
        cmp #2
        beq ps_door
        cmp #5
        beq ps_sw
        cmp #6
        beq ps_sw
        cmp #15
        beq ps_sw
        clc
        rts
ps_sw   lda #A_SWITCH1
        sta t2
        ldx xm+1                    ; to x * 256 - 64
        dex
        lda #$C0
        bne ps_1
ps_door lda #A_DOOR0
        sta t2
        ldx xm+1
        dex
        ldy y1+1
        jsr fgat
        lda (pmisc),y
        ldx xm+1
        cmp #2                      ; a door two tiles wide: to its middle
        bne ps_2
        dex
ps_2    lda #96
ps_1    cpx posx+1
        bne ps_3
        cmp posx
        bne ps_3
        lda t2
        sta act
        cmp #A_DOOR0
        bne ps_4
        lda #110
        sta safe
        lda #0
        sta zlay
        beq ps_4
ps_3    sta user1
        stx user1+1
        lda #A_SLIDE
        sta act
ps_4    lda #1
        sta slid
        sec
        rts

t_slide sbw user1 posx t1
        lda t1
        ora t1+1
        beq sl_at
        lda #16
        bit t1+1
        bpl sl_r
        lda #<[-16]
        jsr addnx
        SCMP t1,nx
        bpl sl_at
        rts
sl_r    jsr addnx
        SCMP nx,t1
        bmi sl_w
sl_at   mwa t1 nx
        lda #0
        sta user1
        sta user1+1
        jsr pressup
        bcs sl_w
        lda #A_STAND
        sta act
sl_w    rts

t_door0 lda #SN_WALK0
        jmp play
t_door1 lda #SN_WALK1
        jmp play
t_door  ldx x1+1
        ldy y2+1
        jsr target
        lda t2+1
        bne td_1
        inc leave                   ; the way out (the original puts him outside the
        rts                         ; map, and its camera ends the level)
td_1    sec                         ; row * 256 - 241
        lda #0
        sta posx
        sta clipd
        sbc #241
        sta posy
        lda t2
        sbc #0
        sta posy+1
        lda t2+1
        sta posx+1
        lda #1
        sta zlay
        ldx act
        lda a_next,x
        jsr setact2
        lda #1
        sta clipd
        jmp centre

t_switch
        SND NOAMMO
        ldx xm+1
        ldy y1+1
        jsr target
        mwa t2 tgy
        ldx xm+1
        ldy y1+1
        jsr fgat
        lda (pmisc),y
        pha
        ldx xm+1
        ldy y1+1
        jsr turn
        pla
        cmp #15
        bne ts_blk
        jsr ts_row                  ; a bridge: two rows, the lower one from a
        dec tgx                     ; column before
        inc tgy
ts_row  lda tgx
        sta tgc
ts_1    ldx tgc
        cpx HDR
        bcs ts_y
        ldy tgy
        jsr turn
        bcc ts_y
        inc tgc
        bne ts_1
ts_y    rts
ts_blk  jsr unfree                  ; (isfree has to look again)
        ldx tgx                     ; a block for moving platforms, there or not
        ldy tgy
        jsr infoat
        beq ts_2
        lda t1
        sta inf_x,x
        lda t1+1
        sta inf_y,x
        lda #0
        sta inf_lo,x
        sta inf_hi,x
        inc ninf
ts_2    lda inf_lo,x
        eor #$1F
        sta inf_lo,x
        rts
tgy     dta 0                       ; (in this order)
tgx     dta 0
tgc     dta 0

t_placegem
        SND GEMDOOR
        ldx xm+1
        ldy y2+1
        jsr target
        mwa t2 tgy
        ldx xm+1
        ldy y2+1
        jsr turn
        ldx tgx                     ; the door: as far down as it is the same tile
        ldy tgy
        jsr fgat
        sty t2
        lda ptop+1
        sta t2+1
        lda tgy
        sta tgc
pm_1    inc tgc
        ldx tgx
        ldy tgc
        jsr fgat
        cpy t2
        bne pm_2
        lda ptop+1
        cmp t2+1
        beq pm_1
pm_2    jsr newobj
        bcs ts_y
        lda tgx
        sta o_x0,x
        lda tgy
        sta o_x0+2*NUMOBJ,x
        lda tgc
        sec
        sbc tgy
        sta o_user1,x
        lda #0
        sta o_clip,x
        sta o_diry,x
        lda #2
        sta o_on,x
        lda #A_OPEN1
        jmp osetact

t_open  lda posy                    ; (an object: posx, posy are tiles here)
        sta tgc
        lda user1
        clc
        adc #2
        sta tgy
op_1    ldx posx
        ldy tgc
        jsr turn
        inc tgc
        dec tgy
        bne op_1
t_item  rts                         ; (see objects)

; ===========================================================================
;  shooting
; ===========================================================================
newshot lda shtp                    ; C=1: shoot pressed just now
        beq ns_no
        lda shtw
        bne ns_no
        inc shtw
        sec
        rts
ns_no   clc
        rts

shoot   jsr newshot                 ; on the ground. C=1: he shoots
        bcc ns_x
        lda #A_SHOOT1
        ldy ydir
        bpl sh_1
        lda #A_SHOOTU1
sh_1    sta act
ns_x    rts

airshoot
        jsr newshot                 ; the same in the air
        bcc ns_x
        ldx ydir
        inx
        lda airsh,x
        sta act
        rts
airsh   dta A_JSHOOTU1,A_JSHOOT1,A_JSHOOTD1
polesh  dta A_PSHOOTU1,A_PSHOOT1,A_PSHOOTD1

t_fall  jsr gravhigh                ; CK_Fall
        lda #0
        sta nx
        sta nx+1
        lda velx
        jmp addnx

t_shoot lda shots                   ; CK_KeenSpawnShot, CK_SpawnShot
        bne sh_0
        lda #SN_NOAMMO
        jmp play
sh_0
        ldy #7
sh_2    lda act
        cmp sh_act,y
        beq sh_3
        dey
        bpl sh_2
sh_3    sty shx
        jsr newobj
        bcs ns_x
        dec shots
        SND SHOOT
        ldy shx
        lda dir
        bmi sh_4
        lda sh_rl,y
        adc posx                    ; (C=0)
        sta o_x0,x
        lda sh_rh,y
        jmp sh_5
sh_4    lda sh_ll,y
        adc posx
        sta o_x0,x
        lda sh_lh,y
sh_5    adc posx+1
        sta o_x0+NUMOBJ,x
        clc
        lda sh_yl,y
        adc posy
        sta o_x0+2*NUMOBJ,x
        lda sh_yh,y
        adc posy+1
        sta o_x0+3*NUMOBJ,x
        lda sh_diry,y
        sta o_diry,x
        bne sh_6                    ; up or down
        lda dir
        sta o_dir,x
sh_6    lda #2
        sta o_kind,x
        sta o_on,x
        lda #A_SHOT1
        jsr osetact
        jmp nextzero
shx     dta 0
sh_act  dta A_SHOOT1,A_PSHOOT1,A_JSHOOT2,A_JSHOOTD2,A_JSHOOTU2,A_SHOOTU1,A_PSHOOTU1,A_PSHOOTD1
sh_rl   dta <256,<256,<256,<128,<80,<80,<96,<96                 ; x to the right, to the left; y
sh_rh   dta >256,>256,>256,>128,>80,>80,>96,>96
sh_ll   dta <[-128],<[-128],<0,<128,<80,<80,<192,<192
sh_lh   dta >[-128],>[-128],>0,>128,>80,>80,>192,>192
sh_yl   dta <64,<64,<32,<288,<[-160],<[-160],<64,<384
sh_yh   dta >64,>64,>32,>288,>[-160],>[-160],>64,>384
sh_diry dta 0,0,0,1,$FF,$FF,$FF,1

t_shot  lda x2+1                    ; CK_ShotThink: in the picture?
        cmp scrx+1
        jcc so_9
        lda y2+1
        cmp scry+1
        jcc so_9
        lda scrx+1
        adc #19                     ; (C=1)
        cmp x1+1
        jcc so_9
        lda scry+1
        clc
        adc #13
        cmp y1+1
        bcs so_x
so_9    lda x2+1                    ; gone when far from it
        clc
        adc #10
        cmp scrx+1
        bcc so_del
        lda scrx+1
        clc
        adc #30
        cmp x1+1
        bcc so_del
        lda y2+1
        adc #5                      ; (C=1: + 6)
        cmp scry+1
        bcc so_del
        lda scry+1
        adc #18                     ; (C=1: + 19)
        cmp y1+1
        bcs so_w
so_del  lda #NONE
        sta act
so_x    rts
so_w    ldx cur                     ; out of the picture it wakes what it hits
        jsr objsave
        lda #0
        sta cpi
so_1    ldy cpi
        cpy nobs
        bcs so_x
        ldx olist,y
        lda o_on,x
        bne so_2
        ldy o_act,x
        lda a_col,y
        beq so_2
        ldy cur
        jsr overlap
        bcs so_2
        stx slf
        sty oth
        ldy o_act,x
        lda a_col,y
        jsr rule
        ldx slf
        lda #1
        sta o_vis,x
        sta o_on,x
so_2    inc cpi
        bne so_1

d_shot  lda x1+1                    ; CK_ShotDrawFunc: it ends at a wall, but goes
        cmp x2+1                    ; through the holes for poles
        beq dt_5
        lda topti
        cmp #1
        bne dt_1
        ldx x2+1
        ldy y1+1
        dey
        jsr fgat
        lda (ptop),y
        cmp #17
        bne dt_2
        sta topti
        jsr dt_hole
        jmp dt_2
dt_1    cmp #17
        bne dt_2
        lda #0
        sta posx
dt_2    lda botti
        cmp #1
        bne dt_3
        ldx x2+1
        ldy y2+1
        iny
        jsr fgat
        lda (pbot),y
        cmp #17
        bne dt_5
        sta botti
        jsr dt_hole
        jmp dt_5
dt_3    cmp #17
        bne dt_5
        lda #0
        sta posx
dt_5    lda topti
        cmp #17
        beq dt_6
        lda botti
        cmp #17
        beq dt_6
        ora topti
        ora leftti
        ora rightti
        jeq so_x
        ldx cur
        lda #0
        sta o_kind,x
        SND HIT
        lda #A_HIT1
        jmp setact2
dt_hole lda #0
        sta posx
        inc posx+1
        rts
dt_6    lda diry                    ; on by 64 a tic
        jeq so_x
        lda tt
        sta t1+1
        lda #0
        lsr t1+1
        ror @
        lsr t1+1
        ror @
        sta t1
        lda diry
        bpl dt_7
        NEGW t1
dt_7    jmp updy

; ===========================================================================
;  Keen is hit
; ===========================================================================
kill    lda safe                    ; CK_KillKeen
        bne kl_x
        sta clipd
        sta moon
        lda #30
        sta safe
        sta still
        lda #3
        sta zlay
        jsr rnd
        asl @
        lda #A_DIE0
        adc #0
        ldy HDR+26
        beq kl_1
        adc #2
kl_1    jsr setact2
        lda #16
        sta velx
        lda #<[-40]
        sta vely
        SND DIE
kl_x    rts

t_die   jsr gravmid
        lda velx
        jsr addnx
        lda x2+1                    ; out of the picture
        cmp scrx+1
        bcc di_x
        lda y2+1
        cmp scry+1
        bcc di_x
        lda scrx+1
        adc #19                     ; (C=1)
        cmp x1+1
        bcc di_x
        lda scry+1
        clc
        adc #13
        cmp y1+1
        bcs kl_x
di_x    lda #1
        sta dead
        rts

; after that: a life less, or a new game
newgame lda #0
        sta council
        sta wetsuit
        sta mapx
        sta mapx+1
        sta last
        sta foot
        ldx #18
ng_2    sta done,x
        dex
        bpl ng_2
        ldx #8
ng_1    lda ng_tab,x
        sta score,x
        dex
        bpl ng_1
        rts
ng_tab  dta 0,0,0, 0,2,0, 0, 3, 5

; ===========================================================================
;  sprites in the picture: three layers behind the foreground tiles that cover
;  things, one before them
; ===========================================================================
sprites jsr topix0
        ldx #0
        jsr objsave
        lda #0
        sta nsq
        sta ncv
        ldy nobs
        beq sr_4
sr_1    dey
        sty obi
        ldx olist,y
        lda o_on,x
        beq sr_3
        lda o_chunk,x
        cmp #NONE
        beq sr_3
        lda o_x2h,x                 ; (pictures are larger than hitboxes)
        clc
        adc #2
        cmp scrx+1
        bcc sr_3
        lda scrx+1
        adc #21                     ; (C=1)
        cmp o_x1h,x
        bcc sr_3
        lda o_y2h,x
        clc
        adc #2
        cmp scry+1
        bcc sr_3
        lda scry+1
        adc #15
        cmp o_y1h,x
        bcc sr_3
        ldy nsq
        txa
        sta sq,y
        inc nsq
sr_3    ldy obi
        bne sr_1
sr_4    ldx chunk                   ; (eaten)
        inx
        beq sr_9
        ldy nsq                     ; Keen is the last: on top of his layer
        lda #0
        sta sq,y
        inc nsq
sr_9    lda #0
        sta slay
        jsr sr_lay
        jsr sr_lay
        jsr sr_lay
        jsr covers0
sr_lay  lda #0
        sta obi
sr_5    ldy obi
        cpy nsq
        jeq sr_a
        ldx sq,y
        lda o_zlay,x
        cmp slay
        bne sr_6
        lda o_x0,x
        sta spx
        lda o_x0+NUMOBJ,x
        sta spx+1
        lda o_x0+2*NUMOBJ,x
        sta spy
        lda o_x0+3*NUMOBJ,x
        sta spy+1
        lda o_kind,x
        cmp #K_BERKELOID
        bne sr_b
        clc                         ; it floats up and down
        lda spy
        adc o_user1,x
        sta spy
        lda spy+1
        adc o_user1+NUMOBJ,x
        sta spy+1
sr_b    lda o_chunk,x
        tax
        jsr sprite
sr_6    ldy obi
        ldx sq,y
        lda o_kind,x
        cmp #K_PLAT
        bne sr_7
        jsr flames
        jmp sr_8
sr_7    cmp #K_STUNNED
        bne sr_8
        lda slay
        cmp #3
        bne sr_8
        ldy o_was,x                 ; stars over it (0: none)
        beq sr_8
        lda o_user2,x
        clc
        adc LVCODE+3
        sta sfr
        lda st_xl,y
        sta t1
        lda st_xh,y
        sta t1+1
        lda st_yl,y
        sta t2
        lda st_yh,y
        sta t2+1
        jsr extra
sr_8    inc obi
        jne sr_5
sr_a    inc slay
        rts

; CK4_PlatformDraw: the flames of platform X in layer slay
flames  lda o_clip,x                ; (the ones that fall have none)
        jeq fm_x
        lda tlast
        lsr @
        lsr @
        and #1
        clc
        adc LVCODE+4
        sta sfr
        ldy #0
        lda o_dir,x
        beq fm_2
        bmi fm_1
        lda slay
        bne fm_x
        beq fm_3
fm_1    iny
        lda slay
        cmp #1
        bne fm_x
        beq fm_3
fm_2    lda slay
        bne fm_x
        lda o_diry,x
        bmi fm_4
        lda tlast
        and #4
        beq fm_x
fm_4    txa
        pha
        inc sfr
        inc sfr
        ldy #2
        jsr fm_3
        pla
        tax
        inc sfr
        inc sfr
        ldy #3
fm_3    lda fm_xl,y
        sta t1
        lda fm_xh,y
        sta t1+1
        lda fm_yl,y
        sta t2
        lda #0
        sta t2+1
; picture sfr at object X's place + t1, t2
extra   clc
        lda o_x0,x
        adc t1
        sta spx
        lda o_x0+NUMOBJ,x
        adc t1+1
        sta spx+1
        clc
        lda o_x0+2*NUMOBJ,x
        adc t2
        sta spy
        lda o_x0+3*NUMOBJ,x
        adc t2+1
        sta spy+1
        ldx sfr
        jmp sprite
fm_x    rts
fm_xl   dta <[-$10],<$300,<$2E0,<$20
fm_xh   dta >[-$10],>$300,>$2E0,>$20
fm_yl   dta $30,$50,$80,$90
sfr     dta 0
nsq     dta 0
slay    dta 0
ncv     dta 0
