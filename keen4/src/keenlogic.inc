; ===========================================================================
;  keenlogic.inc - Keen's movement: ck_play.c CK_RunAction, CK_NormalCamera;
;  ck_phys.c; ck_keen.c (Omnispeak, GPL v2 or later)
; ===========================================================================
act     dta 0                       ; (24 bytes in this order: see objects.inc)
atimer  dta 0
chunk   dta 0                       ; sprite shown
vis     dta 0                       ; moved: run the action's draw function
dir     dta 0                       ; 1 right, 255 left
diry    dta 0                       ; yDirection: 1 down, 255 up; only the actions' speeds use it
clipd   dta 0
zlay    dta 0
topti   dta 0
botti   dta 0
leftti  dta 0
rightti dta 0
velx    dta 0
vely    dta 0
user1   dta a(0)
user2   dta 0
deltay  dta a(0)
deltax  dta a(0)
wait    dta 0                       ; times not to think
user3   dta a(0)
box     dta 0                       ; 1: an object whose tiles are those of its box (see fullclip)
obox    dta 0
eaten   dta 0                       ; Keen is food
wetsuit dta 0                       ; he has it
council dta 0                       ; members of the council found
plat    dta 0                       ; what carries Keen: its number
jmpt    dta 0                       ; jumpTimer
still   dta 0                       ; the camera stays (Keen is hit)
safe    dta 0                       ; tics in which nothing hurts Keen
slid    dta 0                       ; up has done something and is still held
polew   dta 0                       ; tics since he jumped off a pole
scrx    dta a(0)
scry    dta a(0)
maxx    dta 0
maxy    dta 0
scrypx  dta 140
oldx    dta a(0)
oldy    dta a(0)
notplat dta 0
vd      dta a(0)
cx      dta 0
cy      dta 0
pact    dta 0
ochunk  dta 0
ttime   dta 0

nextzero
        lda #0
        sta nx
        sta nx+1
        sta ny
        sta ny+1
        rts

setchunk
        ldx act
        lda dir
        cmp #1
        beq sk_r
        lda a_left,x
        bcs sk_s                    ; (always)
sk_r    lda a_right,x
sk_s    cmp #NONE
        beq sk_n
        sta chunk
        rts
sk_n    lda chunk
        rts

; nx += A * tt (signed byte), ny += A * tt
addnx   sta t2
        ldy tt
an_1    lda t2
        ADDS nx
        dey
        bne an_1
        rts
addny   sta t2
        ldy tt
ay_1    lda t2
        ADDS ny
        dey
        bne ay_1
        rts

; ---- CK_RunAction ------------------------------------------------------------
run_action
        lda chunk
        sta ochunk
        lda #0
        sta deltay
        sta deltay+1
        sta deltax
        sta deltax+1
        jsr nextzero
        lda act
        sta pact
        lda tt
        jsr act_think
        sta ttime
        jsr ra_new
ra_l    lda ttime
        beq ra_d
        ldx pact
        cpx #NONE
        beq ra_x
        lda a_prot,x
        bne ra_1
        lda ttime
        cmp a_timer,x               ; timer > time left?
        bcc ra_1
        lda a_timer,x
        sec
        sbc #1
        jmp ra_2
ra_1    lda ttime
ra_2    jsr act_think
        sta ttime
        jsr ra_new
        jmp ra_l
ra_d    lda act
        cmp #NONE                   ; an object at its end
        beq ra_x
        jsr setchunk
        cmp ochunk
        bne ra_p
        lda nx
        ora nx+1
        ora ny
        ora ny+1
        bne ra_p
        lda topti
        cmp #$19
        bne ra_x
ra_p    jmp phys
ra_new  lda act
        cmp pact
        beq ra_x
        sta pact
        lda #0
        sta atimer
ra_x    rts

; CK_ActionThink: A = tics; returns the tics left over in A
act_think
        sta at_t
        ldx act
        stx at_a
        lda a_type,x
        cmp #2                      ; Frame: think every time
        bne at_1
        jsr think
        lda #0
        rts
at_1    lda a_timer,x
        beq at_2
        lda at_t
        clc
        adc atimer
        cmp a_timer,x
        bcs at_end
at_2    lda at_t                    ; the action goes on
        clc
        adc atimer
        sta atimer
        lda a_type,x
        cmp #1
        beq at_3
        cmp #4
        bne at_4
at_3    lda at_t
        jsr at_mul
at_4    ldx at_a
        lda a_type,x
        cmp #3
        bcc at_5
        jsr think
at_5    lda #0
        rts
at_end  sec                         ; its time is over
        sbc a_timer,x
        sta at_l
        lda a_timer,x
        sec
        sbc atimer
        sta at_t
        lda #0
        sta atimer
        lda a_type,x
        cmp #1
        beq at_6
        cmp #4
        beq at_6
        lda #1                      ; (not scaled: the speed once)
        bne at_7
at_6    lda at_t
at_7    jsr at_mul
        jsr think
        ldx act
        cpx at_a
        bne at_8
        lda a_next,x
        sta act
        lda at_l
        rts
at_8    ldx at_a
        lda a_timer,x
        cmp #250                    ; the first part of a longer one: it isn't over
        beq at_5
        lda at_l
        rts
at_t    dta 0
at_a    dta 0
at_l    dta 0

; nx += x speed * direction * A, ny += y speed * y direction * A
at_mul  sta cnt
        cmp #0
        beq am_x
am_1    ldx at_a
        lda a_velx,x
        beq am_2
        ldy dir
        beq am_2
        bpl am_6
        eor #$FF
        clc
        adc #1
am_3    ADDS nx
am_7    ldx at_a
am_2    lda a_vely,x
        beq am_4
        ldy diry
        beq am_4
        bpl am_5
        eor #$FF
        clc
        adc #1
am_5    ADDS ny
am_4    dec cnt
        bne am_1
am_x    rts
am_6    cmp #$80                    ; (128 is the one speed above 127; none is below -127)
        bne am_3
        adw nx #$80
        jmp am_7

think   ldx act
        ldy a_think,x
        beq t_none
        lda wait
        beq th_1
        dec wait
        rts
th_1    lda JT_THINK,y
        sta th+1
        lda JT_THINK+1,y
        sta th+2
th      jmp $FFFF

setact2 sta act                     ; CK_SetAction2
        lda #0
        sta atimer
        jsr setchunk
        lda #1
        sta vis
        jsr nextzero
        lda topti
        cmp #$19
        beq t_none
        jmp physn                   ; (even if clipd = 2)
d_none
t_none  rts

; ===========================================================================
;  CK_PhysUpdateNormalObj
; ===========================================================================
phys    lda clipd
        cmp #2
        jeq fullclip
physn   mwa posx oldx
        mwa posy oldy
        lda #0
        sta notplat
        ldx act
        lda a_stick,x
        beq ph_1
        lda topti
        cmp #$19
        bne ph_2
        mwa #145 ny
        jmp ph_1
ph_2    inc notplat                 ; ny = |nx| + 16
        mwa nx ny
        bit ny+1
        bpl ph_3
        NEGW ny
ph_3    adw ny #16
ph_1    lda #<239                   ; nx within -239..239
        sta lim
        jsr lim_nx
        bit ny+1                    ; ny within -239..255
        bmi ph_4
        lda ny+1
        beq ph_5
        mwa #255 ny
        jmp ph_5
ph_4    lda ny
        cmp #<[-239]
        lda ny+1
        sbc #>[-239]
        bcs ph_5
        mwa #-239 ny
ph_5    adw posx nx
        adw posy ny
        lda #1
        sta vis
        lda chunk
        cmp #NONE
        bne ph_0
        rts
ph_0    jsr rects
        lda #0
        sta topti
        sta botti
        sta leftti
        sta rightti
        lda clipd
        beq ph_nc
        jsr rectdif
        jsr clipvert
        lda cur                     ; (Keen only)
        bne ph_8
        lda topti
        bne ph_7
        lda dy2+1
        bmi ph_7
        ora dy2
        beq ph_7
        jsr clipdown
ph_7    lda botti
        bne ph_8
        bit dy1+1
        bpl ph_8
        jsr clipup
ph_8    jsr cliphorz
ph_nc   lda topti
        bne ph_9
        lda notplat
        beq ph_9
        clc                         ; walked off an edge: the height stays
        lda oldx
        adc nx
        sta posx
        lda oldx+1
        adc nx+1
        sta posx+1
        mwa oldy posy
        jsr resetclip
ph_9    clc                         ; deltaPosY += y - old y
        lda deltay
        adc posy
        sta deltay
        lda deltay+1
        adc posy+1
        sta deltay+1
        sbw deltay oldy
        clc
        lda deltax
        adc posx
        sta deltax
        lda deltax+1
        adc posx+1
        sta deltax+1
        sbw deltax oldx
        rts

; the hitbox, and the one before
rects   mwa x1 ox1
        mwa x2 ox2
        mwa xm oxm
        mwa y1 oy1
        mwa y2 oy2
        lda box
        sta obox
        jmp resetclip
rectdif sbw xm oxm dxm
        sbw y1 oy1 dy1
        sbw y2 oy2 dy2
        lda obox                    ; clipvert starts at the rows it was in
        beq rf_2
        jsr boxsize
        clc
        lda oldy
        adc bx_hl,y
        lda oldy+1
        sta oy1+1
        adc bx_hh,y
        sta oy2+1
rf_2
        bit dxm+1                   ; (only |dxm| is used)
        bpl rf_1
        NEGW dxm
rf_1    rts

; CK_PhysUpdateSimpleObj: walls stop him, but where he stands stays as it was
simple  mwa posx oldx
        mwa posy oldy
        adw posx nx
        adw posy ny
        lda #1
        sta vis
        jsr rects
        lda clipd
        jeq si_1
        jsr rectdif
        jsr clipvert
        jsr cliphorz
si_1    jmp ph_9
lim     dta 0
lim_nx  bit nx+1
        bmi ln_1
        lda nx+1
        bne ln_2
        lda nx
        cmp #240
        bcc ln_x
ln_2    mwa #239 nx
        rts
ln_1    lda nx
        cmp #<[-239]
        lda nx+1
        sbc #>[-239]
        bcs ln_x
        mwa #-239 nx
ln_x    rts

; CK_ResetClipRects: the hitbox of the sprite shown
resetclip
        lda #0
        sta box
        ldx chunk
        clc
        lda posx
        adc s_xll,x
        sta x1
        lda posx+1
        adc s_xlh,x
        sta x1+1
        clc
        lda posx
        adc s_xhl,x
        sta x2
        lda posx+1
        adc s_xhh,x
        sta x2+1
        clc
        lda posy
        adc s_yll,x
        sta y1
        lda posy+1
        adc s_ylh,x
        sta y1+1
        clc
        lda posy
        adc s_yhl,x
        sta y2
        lda posy+1
        adc s_yhh,x
        sta y2+1
        sbw x2 x1 xm
        lsr xm+1
        ror xm
        adw xm x1
        rts

; the object moves by t1 (signed word)
updx    adw posx t1
        adw x1 t1
        adw x2 t1
        rts
updy    adw posy t1
        adw y1 t1
        adw y2 t1
        rts

; slope height (word) in t2 for property A at pixel column midoff
slope   and #7
        jeq so_0
        asl @
        asl @
        asl @
        asl @
        ora midoff
        tax
        lda slopes,x
        sta t2
        lda #0
        sta t2+1
        rts
so_0    sta t2
        lda #1
        sta t2+1
        rts
midoff  dta 0

; ---- CK_PhysClipVert ------------------------------------------------------------
clipvert
        lda xm
        lsr @
        lsr @
        lsr @
        lsr @
        sta midoff
        clc                         ; vd = -(|dxm| + dy2 + 16)
        lda dxm
        adc dy2
        sta vd
        lda dxm+1
        adc dy2+1
        sta vd+1
        adw vd #16
        NEGW vd
        ldy oy2+1
        dey
        sty cy
cv_l    lda y2+1
        cmp cy
        bcc cv_2
        ldx xm+1
        ldy cy
        jsr fgat
        lda (ptop),y
        beq cv_n
        sta cx
        jsr slope                   ; dy = slope - (y2 - cy * 256) - 1
        sec
        lda t2
        sbc y2
        sta t1
        lda t2+1
        sbc y2+1
        clc
        adc cy
        sta t1+1
        dew t1
        bit t1+1
        bpl cv_n
        SCMP t1,vd
        bmi cv_n
        lda cx
        sta topti
        jmp updy
cv_n    inc cy
        bne cv_l
cv_2    sec                         ; vd = |dxm| - dy1 + 16
        lda dxm
        sbc dy1
        sta vd
        lda dxm+1
        sbc dy1+1
        sta vd+1
        adw vd #16
        ldy oy1+1
        iny
        sty cy
cv_3    lda cy
        cmp y1+1
        bcc cv_x
        ldx xm+1
        ldy cy
        jsr fgat
        lda (pbot),y
        beq cv_4
        sta cx
        jsr slope                   ; t1 = (cy + 1) * 256 - slope - y1
        sec
        lda #0
        sbc t2
        sta t1
        lda cy
        sbc t2+1
        sta t1+1
        inc t1+1
        sbw t1 y1
        lda t1+1
        bmi cv_4
        ora t1
        beq cv_4
        SCMP vd,t1
        bmi cv_4
        clc                         ; -256 < ny + t1 < 256
        lda ny
        adc t1
        sta t2
        lda ny+1
        adc t1+1
        beq cv_5
        cmp #$FF
        bne cv_4
        lda t2
        beq cv_4
cv_5    lda cx
        sta botti
        jsr updy
cv_4    dec cy
        jmp cv_3
cv_x    rts

; ---- CK_PhysKeenClipDown: a foot over the edge of something flat -------------
clipdown
        lda dir
        cmp #1
        bne cd_l
        sbw x2 xm vd
        lda x2+1
        jmp cd_1
cd_l    sbw x1 xm vd
        lda x1+1
cd_1    sta cx
        tax
        ldy y2+1
        dey
        dey
        jsr fgat
        jsr cd_side
        jne cd_x
        ldx cx
        ldy y2+1
        dey
        jsr fgat
        lda (ptop),y
        jne cd_x
        jsr cd_side
        jne cd_x
        ldx cx
        ldy y2+1
        jsr fgat
        lda (ptop),y
        cmp #1
        jne cd_x
        lda y2                      ; t1 = top - 1 - y2 (-256..-1)
        eor #$FF
        sta t1
        lda #$FF
        sta t1+1
        mwa dy2 t2
        NEGW t2
        SCMP t1,t2
        jmi cd_x
        lda #1
        sta topti
        jsr updy
        mwa vd t1
        jmp updx
cd_x    rts
cd_side lda dir                     ; the side Keen would hit
        cmp #1
        jne cs_1
        lda (pleft),y
        rts
cs_1    lda (pright),y
        rts

; ---- CK_PhysKeenClipUp ------------------------------------------------------------
clipup  lda dir
        cmp #1
        bne cu_l
        lda #0
        sta midoff
        lda x2+1
        jmp cu_1
cu_l    lda #15
        sta midoff
        lda x1+1
cu_1    sta cx
        tax
        ldy y1+1
        iny
        iny
        jsr fgat
        jsr cd_side
        bne cu_x
        ldx cx
        ldy y1+1
        iny
        iny
        iny
        jsr fgat
        jsr cd_side
        bne cu_x
        ldx cx
        ldy y1+1
        iny
        jsr fgat
        lda (pbot),y
        bne cu_x
        ldx cx
        ldy y1+1
        jsr fgat
        lda (pbot),y
        beq cu_x
        sta cx
        jsr slope                   ; t1 = (row + 1) * 256 - slope - y1
        sec
        lda #0
        sbc t2
        sta t1
        lda y1+1
        sbc t2+1
        sta t1+1
        inc t1+1
        sbw t1 y1
        bit t1+1
        bmi cu_x
        mwa dy1 t2
        NEGW t2
        SCMP t2,t1
        bmi cu_x
        lda cx
        sta botti
        jmp updy
cu_x    rts

; ---- CK_PhysClipHorz -----------------------------------------------------------------
cliphorz
        lda y1+1
        ldx botti
        cpx #2
        bcc ch_1
        adc #0                      ; (C=1)
ch_1    sta vd
        lda y2+1
        ldx topti
        cpx #2
        bcc ch_2
        sbc #1
ch_2    sta vd+1
        lda vd
        sta cy
ch_3    lda vd+1
        cmp cy
        bcc ch_4
        ldx x1+1
        ldy cy
        jsr fgat
        lda (pright),y
        sta rightti
        beq ch_5
        sec                         ; out to the right
        lda #0
        sbc x1
        sta t1
        lda #1
        sbc #0
        sta t1+1
        jmp updx
ch_5    inc cy
        bne ch_3
ch_4    lda vd
        sta cy
ch_6    lda vd+1
        cmp cy
        bcc ch_x
        ldx x2+1
        ldy cy
        jsr fgat
        lda (pleft),y
        sta leftti
        beq ch_7
        lda x2                      ; out to the left
        eor #$FF
        sta t1
        lda #$FF
        sta t1+1
        jmp updx
ch_7    inc cy
        bne ch_6
ch_x    rts

; ===========================================================================
;  speed (bit 0 of the clock: velocities change every other tic)
; ===========================================================================
; C=1 if this tic counts; call with the loop: cnt = tics left
odd     lda tlast                   ; tic = last - left
        sec
        sbc cnt
        lsr @
        rts

gravkeen
        lda diffic                  ; jumping and on the pogo stick: weaker in the easy game
        beq gravmid
gravhigh
        lda tt
        sta cnt
gh_1    jsr odd
        bcc gh_2
        lda vely
        bpl gh_3
        cmp #<[-4]
        bcc gh_3
        ADDS ny                     ; the top of the jump
        lda #0
        sta vely
        rts
gh_3    lda vely
        clc
        adc #4
        bmi gh_4
        cmp #71
        bcc gh_4
        lda #70
gh_4    sta vely
gh_2    lda vely
        ADDS ny
        dec cnt
        bne gh_1
        rts

gravmid lda tt                      ; as gravhigh, 3 instead of 4
        sta cnt
gm_1    jsr odd
        bcc gm_2
        lda vely
        bpl gm_3
        cmp #<[-3]
        bcc gm_3
        ADDS ny
        lda #0
        sta vely
        rts
gm_3    lda vely
        clc
        adc #3
        bmi gm_4
        cmp #71
        bcc gm_4
        lda #70
gm_4    sta vely
gm_2    lda vely
        ADDS ny
        dec cnt
        bne gm_1
        rts

damp    lda velx                    ; CK_PhysDampHorz
        beq dm_0
        bmi dm_n
        lda #$FF
        bne dm_0
dm_n    lda #1
dm_0    sta dm_a
        lda velx
        and #$80
        sta dm_s
        lda tt
        sta cnt
dm_1    jsr odd
        bcc dm_2
        lda velx
        clc
        adc dm_a
        sta velx
        and #$80
        cmp dm_s
        beq dm_2
        lda #0
        sta velx
dm_2    lda velx
        ADDS nx
        dec cnt
        bne dm_1
        rts
dm_a    dta 0
dm_s    dta 0

accel   ldx #24                     ; CK_PhysAccelHorz: A = acceleration, limit 24
accelx  stx ac_lim+1                ; ... limit X
        inx
        stx ac_7+1
        sta dm_a
        lda velx
        and #$80
        sta dm_s
        lda tt
        sta cnt
ac_1    jsr odd
        bcc ac_2
        lda velx
        clc
        adc dm_a
        sta velx
        and #$80
        cmp dm_s
        beq ac_3
        sta dm_s
        ldx #1
        cmp #0
        beq ac_4
        ldx #$FF
ac_4    stx dir
ac_3    lda velx
        bmi ac_5
ac_7    cmp #25
        bcc ac_2
ac_lim  lda #24
        bne ac_6
ac_5    clc
        adc ac_lim+1
        bcs ac_2
        lda #0
        sec
        sbc ac_lim+1
ac_6    sta velx
ac_2    lda velx
        ADDS nx
        dec cnt
        bne ac_1
        rts

; ===========================================================================
;  Keen on the ground
; ===========================================================================
t_stand lda xdir
        ora ydir
        ora jmpp
        ora pogp
        ora shtp
        beq ts_x
        lda #0
        sta user1
        sta user1+1
        sta user2
        lda #A_STAND
        sta act
        jmp ground
ts_x    lda topti                   ; nothing to do
        and #$F8
        cmp #$18
        jeq ti_1
        lda user1
        clc
        adc tt
        sta user1
        jcc ti_1
        inc user1+1
ti_1    ldx user2
        cpx #3
        bcs ti_x
        lda ti_lo,x
        cmp user1
        lda ti_hi,x
        sbc user1+1
        bcs ti_x
        lda ti_act,x
        cpx #1
        jne ti_2
        ldy moon
        cpy #1
        jne ti_2
        inc moon
        lda #A_MOON1
ti_2    sta act
        inc user2
        lda #0
        sta user1
        sta user1+1
ti_x    rts
ti_lo   dta <200,<300,<700
ti_hi   dta >200,>300,>700
ti_act  dta A_IDLE,A_BORED1,A_BOOK1

t_read  lda xdir
        ora jmpp
        ora pogp
        beq ti_x
        lda #A_STOW1
        sta act
        lda #0
        sta user1
        sta user1+1
        sta user2
        rts

t_looku lda ydir
        bpl lk_go
        lda xdir
        bne lk_go
        jsr newpress
        ora shtp
        beq ti_x
lk_go   lda #A_STAND
        sta act
        jmp ground

t_lookd lda jmpp                    ; jump down through a platform
        jeq ld_1
        lda jmpw
        jne ld_1
        lda topti
        and #7
        cmp #1
        bne ld_1
        lda #1
        sta jmpw
        ldx xm+1
        ldy y2+1
        jsr fgat
        jsr ld_wall
        bne ti_x
        ldx xm+1
        ldy y2+1
        iny
        jsr fgat
        jsr ld_wall
        bne ti_x
        lda tt                      ; max(tics, 4) * 16
        cmp #4
        bcs ld_2
        lda #4
ld_2    asl @
        asl @
        asl @
        asl @
        sta t1
        lda #0
        sta t1+1
        lda plat                    ; (on a platform that moves)
        beq ld_4
        tax
        clc
        lda t1
        adc o_dy,x
        sta t1
        lda t1+1
        adc o_dy+NUMOBJ,x
        sta t1+1
        lda #0
        sta plat
ld_4    adw y2 t1
        adw posy t1
        jsr nextzero
        sta velx
        sta vely
        lda #A_FALL1
        sta act
        SND FALL
        rts
ld_wall lda (pleft),y
        ora (pbot),y
        ora (pright),y
        rts
ld_1    lda ydir
        cmp #1
        bne ld_3
        lda xdir
        bne ld_3
        jsr newpress
        beq ld_x
ld_3    lda #A_LOOKD4
        sta act
ld_x    rts

newpress                            ; Z=0: jump or pogo pressed just now
        lda jmpw
        eor #1
        and jmpp
        sta t0
        lda pogw
        eor #1
        and pogp
        ora t0
        rts

; CK_HandleInputOnGround
ground  lda xdir
        beq gr_1
        lda #A_RUN1
        sta act
        jsr t_run
        ldx act                     ; nx = direction * speed * tics / 4
        lda a_velx,x
        lsr @
        lsr @
        ldy dir
        bpl gr_2
        eor #$FF
        clc
        adc #1
gr_2    ldx #0
        stx nx
        stx nx+1
        jmp addnx
gr_1    jsr shoot
        bcs gr_x
        lda #0
        sta t1
        jsr startjump
        bcs gr_x
        lda ydir
        beq gr_x
        jsr climb
        bcs gr_x
        lda ydir
        bpl gr_4
        lda slid
        bne gr_3
        jsr pressup
        bcs gr_x
        bcc gr_3
gr_4
        lda #A_LOOKD1
        sta act
        rts
gr_3    lda #A_LOOKU1
        sta act
gr_x    rts

; jump or pogo, if pressed just now, with x speed t1: C=1 started
startjump
        lda jmpp
        jeq sj_1
        lda jmpw
        jne sj_1
        lda #1
        sta jmpw
        lda t1
        sta velx
        lda #<[-40]
        sta vely
        lda #0
        sta ny
        sta ny+1
        lda #18
        sta jmpt
        lda #A_JUMP1
        sta act
        SND JUMP
        sec
        rts
sj_1    lda pogp
        beq sj_2
        lda pogw
        bne sj_2
        lda #1
        sta pogw
        lda t1
        sta velx
        bne sj_3
        sta ny                      ; (from standing only, like the original)
        sta ny+1
sj_3    lda #<[-48]
        sta vely
        lda #24
        sta jmpt
        lda #A_POGO1
        sta act
        SND JUMP
        sec
        rts
sj_2    clc
        rts

; CK_KeenRunningThink
t_run   lda xdir
        bne rn_1
        lda #A_STAND
        sta act
        jmp ground
rn_1    sta dir
        lda ydir
        beq rn_6
        jsr climb
        jcs gr_x
        lda ydir
        bpl rn_6
        lda slid
        jne gr_x
        jsr pressup
        jcs gr_x
rn_6    jsr shoot
        jcs gr_x
        lda dir
        ldx #16
        cmp #1
        beq rn_2
        ldx #<[-16]
rn_2    stx t1
        lda jmpp                    ; a jump (and pogo in the same update: both)
        beq rn_3
        lda jmpw
        bne rn_3
        jsr startjump
        jsr nextzero
rn_3    jsr sj_1
        bcc rn_4
        lda #0
        sta nx
        sta nx+1
        rts
rn_4    lda topti                   ; slopes: faster down, slower up
        and #7
        tax
        lda runvel,x
        beq rn_5
        jsr addnx
rn_5    lda act                     ; his steps: one in RUN1, one in RUN3
        sec
        sbc #A_RUN1
        cmp #4
        bcs rn_8
        lsr @
        bcs rn_7
        ldx walked
        bne rn_8
        inc walked
        jmp play                    ; (WALK0, WALK1)
rn_7    lda #0
        sta walked
rn_8    rts
walked  dta 0
runvel  dta 0,0,4,4,8,<[-4],<[-4],<[-8]

d_run   jsr d_ground
        lda rightti                 ; against a wall: stand still
        beq dr_1
        lda dir
        bmi dr_2
dr_1    lda leftti
        beq dr_x
        lda dir
        bmi dr_x
dr_2    lda #0
        sta atimer
        lda #A_STAND
        sta act
        jmp setchunk
dr_x    rts

d_ground
        lda topti
        bne dg_1
        SND FALL
        lda dir                     ; nothing below: fall
        asl @
        asl @
        asl @
        sta velx
        lda #0
        sta vely
        sta jmpt
        lda #A_FALL1
        jmp setact2
dg_1    and #$F8
        cmp #8
        bne dr_x
        jmp kill

; ===========================================================================
;  jumping
; ===========================================================================
t_jump  lda jmpt
        beq jp_g
        cmp tt
        beq jp_1
        bcs jp_2
jp_1    tay                         ; the last tics of the push
        lda tt
        pha
        sty tt
        lda vely
        jsr setny
        pla
        sta tt
        lda #0
        sta jmpt
        beq jp_3
jp_2    sbc tt
        sta jmpt
        lda vely
        jsr setny
        lda jmpp
        bne jp_3
        sta jmpt                    ; button up: no higher
jp_3    lda jmpt
        bne jp_h
        ldx act
        lda a_next,x
        sta act
        jmp jp_h
jp_g    jsr gravkeen
        lda vely
        beq jp_h
        bmi jp_h
        ldx act
        cpx #A_FALL1
        beq jp_h
        cpx #A_FALL2
        beq jp_h
        lda a_next,x
        sta act
jp_h    lda xdir
        beq jp_4
        sta dir
        asl @
        jsr accel
        jmp jp_5
jp_4    jsr damp
jp_5    jsr polestop
        jsr airshoot
        bcs jp_x
        lda pogp
        beq jp_6
        lda pogw
        bne jp_6
        lda #1
        sta pogw
        lda #A_POGO2
        sta act
        lda #0
        sta jmpt
jp_x    rts
jp_6    lda ydir
        bpl jp_x
        jmp climb
setny   ldx #0
        stx ny
        stx ny+1
        jmp addny
polestop
        lda botti                   ; the lower end of a pole
        cmp #17
        bne jp_x
        lda #0
        sta nx
        sta nx+1
        sta velx
        rts

d_jump  jsr d_bump
        lda topti
        beq dj_air
        ldx #0
        stx deltay
        stx deltay+1
        and #$F8
        cmp #8
        jeq kill
        lda topti
        cmp #$19
        bne dj_1
        lda jmpt
        bne dj_x
dj_1    SND LAND
        lda #0
        sta user1
        sta user1+1
        sta user2
        ldx act                     ; still shooting: on the ground now
        lda #A_SHOOT1
        cpx #A_JSHOOT1
        beq dj_2
        lda #A_SHOOTU1
        cpx #A_JSHOOTU1
        beq dj_2
        lda #A_STAND
        ldx xdir
        beq dj_2
        lda #A_RUN1
dj_2    jmp setact2
dj_x    rts

dj_air  lda deltay+1                ; falling past an edge to hold on to?
        bmi dj_x
        ora deltay
        beq dj_x
        sbw y1 deltay t1            ; t1 = where the head was
        sec                         ; t2 = ((y1 - 64) & $FF00) + 64
        lda y1
        sbc #64
        lda y1+1
        sbc #0
        sta t2+1
        lda #64
        sta t2
        lda t1                      ; t1 < t2 <= y1
        cmp t2
        lda t1+1
        sbc t2+1
        bcs dj_x
        lda y1
        cmp t2
        lda y1+1
        sbc t2+1
        bcc dj_x
        lda xdir
        beq dj_x
        bmi da_l
        lda leftti
        cmp #1
        lda x2+1
        adc #0
        jmp da_1
da_l    lda rightti
        cmp #1
        lda x1+1
        bcc da_1
        sbc #1
da_1    sta cx
        lda t2+1
        sta cy
        tax
        dex
        txa
        tay
        ldx cx
        jsr fgat                    ; free above
        lda (ptop),y
        ora (pright),y
        ora (pbot),y
        ora (pleft),y
        bne dj_x
        ldx cx
        ldy cy
        jsr fgat                    ; a corner below
        lda (ptop),y
        jeq dj_x
        lda xdir
        bmi da_2
        lda (pleft),y
        jmp da_3
da_2    lda (pright),y
da_3    beq da_x
        lda xdir
        sta dir
        bmi da_4
        inc posx+1
        lda #0
        beq da_5
da_4    lda #128
da_5    sta posx
        lda #0
        sta clipd
        sta posy
        sta vely
        sta deltay
        sta deltay+1
        lda cy
        sta posy+1
        lda #A_HANG1
        jmp setact2
da_x    rts

; walls and ceilings, for jumping and pogo
d_bump  lda rightti
        beq db_1
        lda dir
        bmi db_2
db_1    lda leftti
        beq db_3
        lda dir
        bmi db_3
db_2    lda #0
        sta velx
db_3    lda botti
        beq da_x
        cmp #17
        bne db_4
        sbw posy #32                ; a pole: to its middle
        sbw y1 #32
        lda #0
        sta velx
        lda #<[-32]
        sta posx
        ldx xm+1
        dex
        stx posx+1
        rts
db_4    cmp #2
        bcc db_5
        lda vely                    ; a slope above
        clc
        adc #16
        bpl db_6
db_5    lda #0
db_6    sta vely
        lda #0
        sta jmpt
        SND CEILING
        rts

; ===========================================================================
;  pogo
; ===========================================================================
t_bounce
        lda #<[-48]
        sta vely
        mwa #-288 ny
        SND POGO
        lda #24
        sta jmpt
        rts

t_pogo  lda jmpt
        bne pg_1
        jsr gravkeen
        jmp pg_4
pg_1    ldx jmpp                    ; held, or the last 9 tics: no gravity
        bne pg_2
        cmp #10
        bcc pg_2
        jsr gravhigh
        jmp pg_3
pg_2    lda vely
        jsr addny
pg_3    lda jmpt
        sec
        sbc tt
        bcs pg_5
        lda #0
pg_5    sta jmpt
        bne pg_4
        ldx act
        lda a_next,x
        cmp #$FF
        beq pg_4
        sta act
pg_4    lda xdir
        beq pg_6
        ldx velx
        bne pg_7
        sta dir
pg_7    jsr accel
        jmp pg_8
pg_6    lda velx
        beq pg_8
        ldx #1
        cmp #$80
        bcc pg_9
        ldx #$FF
pg_9    stx dir
        jsr addnx
pg_8    jsr polestop
        jsr airshoot
        bcs pg_x
        lda pogp
        beq pg_x
        lda pogw
        bne pg_x
        lda #1
        sta pogw
        lda #A_FALL1
        sta act
pg_x    rts

d_pogo  jsr d_bump
        lda topti
        beq pg_x
        ldx #0
        stx deltay
        stx deltay+1
        and #$F8
        cmp #8
        jeq kill
        lda topti
        cmp #$19
        bne dp_1
        lda jmpt
        bne pg_x
dp_1    SND POGO
        lda #<[-48]
        sta vely
        lda #24
        sta jmpt
        lda #A_POGO2
        jmp setact2

; ===========================================================================
;  holding on to an edge, climbing up
; ===========================================================================
t_hang  lda ydir
        bmi hg_up
        lda xdir
        beq hg_1
        cmp dir
        bne hg_dn
hg_up   lda #A_PULL1
        sta act
        ldx x2+1
        lda #0
        ldy dir
        bpl hg_2
        ldx x1+1
        lda #<[-128]
hg_2    sta ny
        lda #$FF
        sta ny+1
        ldy y1+1
        dey
        jsr fgat
        lda (pmisc),y
        bmi hg_x
        lda #3
        sta zlay
hg_x    rts
hg_1    lda ydir
        beq hg_x
hg_dn   lda #A_FALL1
        sta act
        lda #1
        sta clipd
        rts
t_pull1 lda dir
        bpl pl_r
t_pull3 mwa #-128 ny
        rts
pl_r    mwa #128 nx
        rts
t_pull2 jsr t_pull3
        lda dir
        bpl pl_r
        mwa #-128 nx
        rts
t_pull4 lda #1
        sta clipd
        sta zlay
        mwa #128 ny
        rts

; ===========================================================================
;  camera: CK_CentreCamera, CK_NormalCamera
; ===========================================================================
centre  lda #140
        sta scrypx
        sbw posx #[152*16] scrx
        bcs ce_1
        mwa #0 scrx
ce_1    lda HDR+26
        cmp #2
        bne ce_0
        sbw posy #[80*16] scry      ; the map
        jmp ce_y
ce_0    sbw y2 #[140*16] scry
ce_y    bcs ce_2
        mwa #0 scry
ce_2    lda scrx+1                  ; within the border
        cmp #2
        bcs ce_3
        mwa #$200 scrx
ce_3    lda scrx+1
        cmp maxx
        bcc ce_4
        lda maxx
        sta scrx+1
        lda #0
        sta scrx
ce_4    lda scry+1
        cmp #2
        bcs ce_5
        mwa #$200 scry
ce_5    lda scry+1
        cmp maxy
        bcc ce_6
        lda maxy
        sta scry+1
        lda #0
        sta scry
ce_6    ldx #0                      ; a scroll block in the picture: to its nearer side
ce_7    cpx HDR+12
        beq ce_9
        lda HDR+13,x
        sec
        sbc scrx+1
        bcc ce_8
        cmp #21
        bcs ce_8
        ldy #0
        sty scrx
        cmp #11
        lda HDR+13,x
        bcs ce_r
        adc #1
        bcc ce_s
ce_r    sbc #20
ce_s    sta scrx+1
        jmp ce_9
ce_8    inx
        bne ce_7
ce_9    ldx #0
ce_a    cpx HDR+19
        beq ce_x
        lda HDR+20,x
        sec
        sbc scry+1
        bcc ce_b
        cmp #14
        bcs ce_b
        ldy #0
        sty scry
        cmp #7
        lda HDR+20,x
        bcs ce_t
        adc #1
        bcc ce_u
ce_t    sbc #13
ce_u    sta scry+1
ce_x    rts
ce_b    inx
        bne ce_a

cdx     dta a(0)
cdy     dta a(0)
ct      dta a(0)
cu      dta a(0)
hneed   dta 0

camera  lda still
        bne ce_x
        lda HDR+26                  ; under water, on the map
        jne mapcam
        lda x1+1                    ; out at the side: the level is done
        cmp #2
        bcc cm_out
        lda maxx
        clc
        adc #20
        cmp x2+1
        bcc cm_out
        bne cm_0
        lda x2
        beq cm_0
cm_out  lda #1
        sta leave
        rts
cm_0    lda maxy
        clc
        adc #13
        cmp y2+1
        bcc cm_dead
        bne cm_1
        lda y2
        beq cm_1
cm_dead lda maxy                    ; out at the bottom
        clc
        adc #13
        sta ct+1
        lda #0
        sta ct
        sbw y2 ct ct
        sbw posy ct
        SND FALL
        jmp kill
cm_1    lda #0
        sta cdx
        sta cdx+1
        sta cdy
        sta cdy+1
        adw scrx #[144*16] ct
        cpw posx ct
        bcs cm_2
        sbw posx ct cdx
cm_2    adw scrx #[192*16] ct
        cpw ct posx
        bcs cm_3
        sbw posx ct cdx
cm_3    ldx act
        cpx #A_LOOKU2
        bne cm_4
        lda tt                      ; look up: 1 pixel a tic, to 167
        sta t0
        clc
        adc scrypx
        cmp #168
        bcc cm_5
        lda #167
        sbc scrypx
        sta t0
cm_5    lda scrypx
        clc
        adc t0
        sta scrypx
        jsr px16
        NEGW ct
        mwa ct cdy
        jmp cm_6
cm_4    cpx #A_LOOKD3
        bne cm_6
        lda tt                      ; down: to 33
        sta t0
        lda scrypx
        sec
        sbc t0
        cmp #33
        bcs cm_7
        lda scrypx
        sbc #32                     ; (C=0: - 33)
        sta t0
cm_7    lda scrypx
        sec
        sbc t0
        sta scrypx
        jsr px16
        mwa ct cdy
cm_6    lda topti
        bne cm_8
        lda clipd
        beq cm_8
        lda #140                    ; in the air
        sta scrypx
        jmp cm_lim
cm_8    lda act
        cmp #A_PULL1
        bcc cm_9
        cmp #A_PULL4+1
        jcc cm_lim
cm_9    adw cdy deltay
        lda scrypx
        sta t0
        jsr px16
        adw ct scry
        adw ct cdy                  ; ct = where the feet should be
        ldy #0                      ; cu = |ct - y2|, Y = 1: y2 is above
        cpw y2 ct
        bcs cm_a
        sbw ct y2 cu
        iny
        bne cm_b
cm_a    sbw y2 ct cu
        lda cu
        ora cu+1
        beq cm_lim
cm_b    sty hneed
        mwa cu ct                   ; / 8, 48 at most, times the tics
        ldx #3
cm_c    lsr ct+1
        ror ct
        dex
        bne cm_c
        lda ct+1
        bne cm_d
        lda ct
        cmp #48
        bcc cm_e
cm_d    lda #48
cm_e    sta t0
        lda #0
        ldx tt
        clc
cm_f    adc t0
        dex
        bne cm_f
        cmp #16
        bcs cm_g
        lda #16
        ldx cu+1
        bne cm_g
        cmp cu
        bcc cm_g
        lda cu
cm_g    sta ct
        lda #0
        sta ct+1
        lda hneed
        beq cm_h
        NEGW ct
cm_h    adw cdy ct
cm_lim  adw scry cdy ct             ; the feet stay between 32 and 168
        inc ct+1
        inc ct+1
        cpw y2 ct
        bcs cm_i
        sbw y2 ct cu
        adw cdy cu
cm_i    adw scry cdy ct
        adw ct #[168*16]
        cpw ct y2
        bcs cm_j
        sbw y2 ct cu
        adw cdy cu
cm_j    ldx #cdx-cdx                ; not more than 255 at a time
        jsr lim255
        ldx #cdy-cdx
        jsr lim255
        ; RFL_SmoothScrollLimit
        lda cdx
        ora cdx+1
        beq cm_y
        adw scrx cdx
        ldx #0
cm_k    cpx HDR+12
        beq cm_y
        lda HDR+13,x
        bit cdx+1
        bmi cm_l
        sec
        sbc #20
        cmp scrx+1
        bne cm_m
        beq cm_n
cm_l    cmp scrx+1
        bne cm_m
        clc
        adc #1
cm_n    sta scrx+1
        lda #0
        sta scrx
        beq cm_y
cm_m    inx
        bne cm_k
cm_y    lda cdy
        ora cdy+1
        beq cm_x
        adw scry cdy
        ldx #0
cm_o    cpx HDR+19
        beq cm_x
        lda HDR+20,x
        bit cdy+1
        bmi cm_p
        sec
        sbc #13
        cmp scry+1
        bne cm_q
        beq cm_r
cm_p    cmp scry+1
        bne cm_q
        clc
        adc #1
cm_r    sta scry+1
        lda #0
        sta scry
        rts
cm_q    inx
        bne cm_o
cm_x    rts

px16    lda t0                      ; ct = t0 * 16
        sta ct
        lda #0
        sta ct+1
        ldx #4
px_1    asl ct
        rol ct+1
        dex
        bne px_1
        rts
lim255  lda cdx+1,x
        bmi l2_n
        beq l2_x
        lda #255
        sta cdx,x
        lda #0
        sta cdx+1,x
        rts
l2_n    cmp #$FF
        bne l2_1
        lda cdx,x
        bne l2_x
l2_1    lda #1
        sta cdx,x
        lda #$FF
        sta cdx+1,x
l2_x    rts

slopes  :16 dta 0                   ; ck_physSlopeHeight (kind 0: $100, see slope)
        :16 dta 0
        :16 dta #*8
        :16 dta $80+#*8
        :16 dta #*16
        :16 dta $78-#*8
        :16 dta $F8-#*8
        :16 dta $F0-#*16
