; ===========================================================================
;  creatures.inc - what the creatures and platforms do: ck4_obj1.c, ck4_obj2.c,
;  ck_obj.c (Omnispeak, GPL v2 or later). Assembled once for each level, with
;  only what that level needs (HAS_..., see write_levels in mkimage.py); it
;  comes with the level. What they share is in objects.inc.
;
;  t_ (each update) and d_ (after a move) work on the variables, Keen is object 0;
;  c_ (touch): object slf touches oth (0: Keen, who is in the variables).
; ===========================================================================
; map number A at place spi: a creature starts there
spawnc  ldy #NSP
        beq sc_x
sc_1    cmp sp_num-1,y
        beq sc_2
        dey
        bne sc_1
sc_x    rts
sc_2    sta spn
        dey
        lda diffic
        cmp sp_dif,y
        bcc sc_x
        sty sc_row
        jsr newobj
        bcs sc_x
        ldy spi
        lda inf_x,y
        sta o_x0+NUMOBJ,x
        lda inf_y,y
        ldy sc_row
        clc
        adc sp_yh,y
        sta o_x0+3*NUMOBJ,x
        lda sp_yl,y
        sta o_x0+2*NUMOBJ,x
        lda sp_lay,y
        sta o_zlay,x
        lda sp_knd,y
        sta o_kind,x
        lda #1
        sta o_diry,x
        lda sp_rl,y
        sta sc_3+1
        lda sp_rh,y
        sta sc_3+2
sc_3    jsr $FFFF
        ldy sc_row
        lda sp_act,y
        jsr osetact
        .if HAS_dart
        lda o_act,x
        cmp #A_DARTGUN
        bne sc_4
        lda #NONE
        sta o_chunk,x
sc_4
        .endif
        lda o_on,x
        cmp #2
        beq sc_x
        lda #0
        sta o_on,x
        rts
sc_row  dta 0

; left or right, by chance
n_side  jsr rnd
        asl @
        lda #1
        bcc ns_1
        lda #$FF
ns_1    sta o_dir,x
        rts

        .if HAS_skypest || HAS_smirky || HAS_mimrock
by20    asl @                       ; 1, 255 -> 20, -20
        lda #20
        bcc by_x
        lda #<[-20]
by_x    rts
        .endif

; t1 = Keen's x - this one's; A = its way to him: 1 if Keen is further right, 255 if not
keendx  sec
        lda kx
        sbc posx
        sta t1
        lda kx+NUMOBJ
        sbc posx+1
        sta t1+1
        bmi kd_1
        ora t1
        beq kd_1
        lda #1
        rts
kd_1    lda #$FF
        rts
; C=1: |t2| > A * 256
farther sta t0
        lda t2+1
        bpl fa_1
        NEGW t2
fa_1    lda #0
        cmp t2
        lda t0
        sbc t2+1
        bcc fa_2
        clc
        rts
fa_2    sec
        rts
; t1 = how far Keen is in front of slf
front   ldx slf
        sec
        lda posx
        sbc o_x0,x
        sta t1
        lda posx+1
        sbc o_x0+NUMOBJ,x
        sta t1+1
        lda o_dir,x
        bpl fr_1
        NEGW t1
fr_1    rts

        .if HAS_slug
n_slug=n_side
t_slug  jsr rnd
        cmp #$10
        bcs sl_x
        jsr keendx
        sta dir
        lda #A_SLUGSQ
        sta act
        SND SLIME
sl_x    rts
t_slime jsr newobj
        bcs sl_x
        lda posx
        sta o_x0,x
        lda posx+1
        sta o_x0+NUMOBJ,x
        sec
        lda y2
        sbc #$80
        sta o_x0+2*NUMOBJ,x
        lda y2+1
        sbc #0
        sta o_x0+3*NUMOBJ,x
        lda #3
        sta o_on,x
        lda #A_SLIME0
        jmp osetact
c_slug  lda oth
        jeq kill
        jsr isshot
        bne sl_x
        jsr rnd
        asl @
        lda #A_SLUGST0
        adc #0
        ldy #W_SLUG
        jsr stun
        lda #<[-24]
        sta o_vely,x
        lda o_dir,x
        asl @
        asl @
        asl @
        sta o_velx,x
        rts
        .endif

        .if HAS_mushroom
n_mushroom
        lda #1
        sta o_dir,x
        rts
t_mush  jsr keendx
        sta dir
        jmp gravmid
d_mush  lda #0
        ldx botti
        beq mu_1
        sta vely
mu_1    ldx topti
        beq mu_x
        ldx #<[-40]
        ldy user1
        iny
        cpy #3
        bne mu_2
        tay
        ldx #<[-68]
mu_2    sty user1
        stx vely
        lda #SN_HOP
        cpy #0
        bne mu_3
        lda #SN_LEAP
mu_3    jmp play
mu_x    rts
        .endif

        .if HAS_skypest
n_skypest
        jsr n_side
        jsr rnd
        asl @
        bcc sk_x0
        lda #$FF
        sta o_diry,x
sk_x0   rts
t_sky   jsr rnd
        cmp tt
        bcs ky_1
        jsr turnd
ky_1    lda diry
        bpl ky_2
        jsr rnd
        cmp tt
        bcs ky_2
        lda #1
        sta diry
ky_2    lda diry
        bmi ky_3
        jsr rnd
        lsr @                       ; (below 2 * tt)
        cmp tt
        bcs ky_3
        lda #$FF
        sta diry
ky_3    lda dir
        ldx #20
        jsr accelx
        lda tt                      ; CK_PhysAccelVert1
        sta cnt
ky_4    jsr odd
        bcc ky_6
        lda vely
        clc
        adc diry
        cmp #21
        beq ky_6
        cmp #<[-21]
        beq ky_6
        sta vely
ky_6    lda vely
        ADDS ny
        dec cnt
        bne ky_4
        rts
t_skyoff
        lda #$FF
        sta diry
        lda #<[-16]
        sta vely
        mwa #-144 ny
        rts
d_sky   lda botti
        beq ky_7
        lda #8
        sta vely
        lda #1
        sta diry
ky_7    lda topti
        beq ky_8
        lda rightti
        ora leftti
        bne ky_8
        adw posy #$80
        lda #A_SKYP0
        jsr setact2
ky_8    lda leftti
        beq ky_9
        lda #0
        sta velx
        lda #$FF
        sta dir
ky_9    lda rightti
        beq ky_x
        lda #0
        sta velx
        lda #1
        sta dir
ky_x    rts
c_sky   lda oth
        jeq kill
        jsr isshot
        bne ky_x
        ldx slf                     ; pushed, not hurt
        lda o_dir,y
        beq ky_a
        jsr by20
        sta o_velx,x
        jmp shothit
ky_a    lda o_diry,y
        jsr by20
        sta o_vely,x
        jmp shothit
c_skyrest
        lda oth                     ; the pogo stick squashes it while it rests
        bne ky_x
        lda act
        cmp #A_POGO1
        beq ky_b
        cmp #A_POGO2
        beq ky_b
        cmp #A_POGO3
        bne ky_x
ky_b    ldx slf
        lda #K_FRIEND
        sta o_kind,x
        SND SQUISH
        lda #A_SKYSQ
        jmp osetact2
        .endif

        .if HAS_worm
n_worm=n_side
t_wormright
        jsr keendx
        bmi wo_x
        bpl wo_1
t_wormleft
        jsr keendx
        bpl wo_x
        lda t1
        ora t1+1
        beq wo_x
        lda #$FF
wo_1    sta dir
        lda #A_WORM
        sta act
wo_x    rts
t_search
        jsr keendx
        sta dir
        rts
t_worm  jsr keendx
        mwa t1 t2
        lda #3
        jsr farther
        bcc wo_2
        jsr rnd
        cmp #6
        bcs wo_x
        lda #A_WORMP0               ; he is far: a look around
        sta act
        rts
wo_2    sec
        lda ky2
        sbc y2
        sta t2
        lda ky2+NUMOBJ
        sbc y2+1
        sta t2+1
        lda #1
        jsr farther
        bcs wo_x
        lda dir
        bmi wo_3
        SCMP t1,wo_80
        bmi wo_x
        lda t1
        cmp #$80
        bne wo_4
        lda t1+1
        beq wo_x
wo_4    SCMP t1,wo_180
        bpl wo_x
wo_b    lda #A_WORMB0
        sta act
        SND BITE
        rts
wo_3    SCMP t1,wo_m80
        jpl wo_x
        SCMP wo_m200,t1
        bmi wo_b
        rts
wo_80   dta a($80)
wo_180  dta a($180)
wo_m80  dta a(-$80)
wo_m200 dta a(-$200)
c_worm  lda oth
        bne c_shot
        jsr front
        bit t1+1
        jmi wo_x
        jmp kill
c_shot  jsr isshot
        jne wo_x
        lda #A_WORMST
        ldy #W_WORM
        jmp stun
        .endif

        .if HAS_bounder
n_bounder
        rts
c_bounder
        jsr isshot
        bne bo_x
        ldx slf
        lda o_vely,x
        pha
        lda #A_BOUNDST0
        ldy #W_BOUNDER
        jsr stun
        pla
        sec
        sbc #32
        sta o_vely,x
bo_x    rts
d_bounder
        lda botti
        beq bo_1
        lda #0
        sta vely
bo_1    lda topti
        jeq bo_w
        inc user2
        lda #<[-50]
        sta vely
        lda x2+1                    ; heard only if in the picture
        cmp scrx+1
        bcc bo_q
        lda y2+1
        cmp scry+1
        bcc bo_q
        lda scrx+1
        adc #19                     ; (C=1)
        cmp x1+1
        bcc bo_q
        lda scry+1
        adc #12
        cmp y1+1
        bcc bo_q
        SND LEAP
bo_q
        lda plat
        cmp cur
        bne bo_4
        lda #0                      ; Keen rides: the way he looks over the edge
        sta user2
        sec
        lda x1
        sbc #$40
        sta t1
        lda x1+1
        sbc #0
        sta t1+1
        lda kx1
        cmp t1
        lda kx1+NUMOBJ
        sbc t1+1
        bcs bo_2
        lda #$FF
        bcc bo_5
bo_2    clc
        lda x2
        adc #$40
        sta t1
        lda x2+1
        adc #0
        sta t1+1
        lda t1
        cmp kx2
        lda t1+1
        sbc kx2+NUMOBJ
        lda #0
        bcs bo_5
        lda #1
        bcc bo_5
bo_4    lda user2
        cmp #3
        bcc bo_6
        lda user1
        beq bo_6
        lda #0                      ; two on the spot, then anywhere
        sta user1
        jsr rnd
        tax
        lda #$FF
        cpx #100
        bcc bo_5
        lda #1
        cpx #200
        bcc bo_5
        lda #0
bo_5    sta dir
        ldx #0
        cmp #0
        beq bo_7
        ldx #24
        cmp #1
        beq bo_7
        ldx #<[-24]
bo_7    stx velx
        jmp bo_8
bo_6    lda #1
        sta user1
        lda #0
        sta velx
        sta dir
        lda #A_BOUND0
        jsr setact2
bo_8    lda #A_BOUND0
        ldx dir
        beq bo_9
        lda #A_BOUNDH0
bo_9    jsr setact2
bo_w    lda leftti
        ora rightti
        jeq bo_x
        jsr turnd
        lda #0
        sec
        sbc velx
        sta velx
        rts
        .endif

        .if HAS_lick
n_lick  jsr n_side
        jsr rnd
        asl @
        rol @
        rol @
        and #3
        sta o_wait,x
        rts
t_lick  jsr keendx
        lda #1
        ldx t1+1
        bpl li_1
        lda #$FF
li_1    sta dir
        sec
        lda ky
        sbc posy
        sta t2
        lda ky+NUMOBJ
        sbc posy+1
        sta t2+1
        lda #1
        jsr farther
        bcs li_3
        lda dir
        bmi li_2
        SCMP t1,li_180
        bpl li_3
li_f    SND LICK
        lda #A_LICKF0
        jmp setact2
li_2    SCMP li_m200,t1
        bmi li_f
li_3    mwa t1 t2                   ; a hop: a long one if he is far
        lda #3
        jsr farther
        lda #16
        bcc li_4
        asl @
li_4    tax
        eor #$FF
        clc
        adc #1
        sta vely
        ldy dir
        bmi li_5
        txa
li_5    sta velx
li_x    rts
li_180  dta a($180)
li_m200 dta a(-$200)
c_lick  lda oth
        bne c_lickshot
        jsr front
        lda t1+1
        bmi li_x
        ora t1
        beq li_x
        jmp kill
c_lickshot
        jsr isshot
        bne li_x
        lda #A_LICKST0
        ldy #W_LICK
        jsr stun
        lda o_vely,x
        clc
        adc #16
        sta o_vely,x
        rts
d_lick  lda topti
        beq li_x
        lda #A_LICK3
        jmp setact2
        .endif


; ===========================================================================
;  helpers of the ones below
; ===========================================================================
HAS_new = HAS_egg || HAS_cloud || HAS_berkeloid || HAS_inchworm || HAS_dopefish || HAS_sprite || HAS_dart
        .if HAS_new
; X = a new object where the one in the variables is (C=1: no room)
newcur  jsr newobj
        bcs nw_x
        lda posx
        sta o_x0,x
        lda posx+1
        sta o_x0+NUMOBJ,x
        lda posy
        sta o_x0+2*NUMOBJ,x
        lda posy+1
        sta o_x0+3*NUMOBJ,x
        lda #0
        sta o_diry,x
nw_x    rts
; new object X: of no kind, gone when far away, walls are nothing to it
loose   lda #0
        sta o_clip,x
seen    lda #3
        sta o_on,x
        lda #K_OTHER
        sta o_kind,x
        rts
        .endif

        .if HAS_egg || HAS_inchworm
; X = a new object where slf is
newat   jsr newobj
        bcs nw_x
        ldy slf
        lda o_x0,y
        sta o_x0,x
        lda o_x0+NUMOBJ,y
        sta o_x0+NUMOBJ,x
        lda o_x0+2*NUMOBJ,y
        sta o_x0+2*NUMOBJ,x
        lda o_x0+3*NUMOBJ,y
        sta o_x0+3*NUMOBJ,x
        lda #0
        sta o_diry,x
        rts
        .endif

; its way to Keen, as keendx, but right if they are at the same place
kside   jsr keendx
        lda t1+1
        asl @
        lda #$FF
        bcs ks_x9
        lda #1
ks_x9   rts

        .if HAS_bird || HAS_dopefish || HAS_schoolfish
; to Keen, not faster than A
swimto  sta lm_p
        eor #$FF
        clc
        adc #1
        sta lm_n
        lda user1
        bne sx_1
        jsr keendx
        sta dir
sx_1    lda posy
        cmp ky
        lda posy+1
        sbc ky+NUMOBJ
        lda #1
        bcc sx_2
        lda #$FF
sx_2    sta sx_v
        lda tt
        sta cnt
sx_3    jsr odd
        bcc sx_4
        lda velx
        adc dir                     ; (C=1)
        sec
        sbc #1
        jsr limit
        sta velx
        lda vely
        clc
        adc sx_v
        jsr limit
        sta vely
sx_4    lda velx
        ADDS nx
        lda vely
        ADDS ny
        dec cnt
        bne sx_3
        rts
sx_v    dta 0
        .endif

        .if HAS_bird || HAS_dopefish || HAS_schoolfish || HAS_sprite || HAS_lindsey
; speed A, lm_p at most
limit   cmp #0
        bmi lm_1
        cmp lm_p
        bcc lm_x
        lda lm_p
        rts
lm_1    cmp lm_n
        bcs lm_x
        lda lm_n
lm_x    rts
lm_p    dta 0
lm_n    dta 0
        .endif

        .if HAS_sprite || HAS_lindsey
n_sprite
        lda #0
        sta o_clip,x
        lda #1
        sta o_dir,x
n_lindsey
        lda o_x0+2*NUMOBJ,x         ; it floats here
        sta o_user1,x
        lda o_x0+3*NUMOBJ,x
        sta o_user1+NUMOBJ,x
        rts
t_float lda #8
        sta lm_p
        lda #<[-8]
        sta lm_n
        lda tt
        sta cnt
fl_1    jsr odd
        bcc fl_2
        lda vely
        clc
        adc diry
        jsr limit
        sta vely
fl_2    lda vely
        ADDS ny
        dec cnt
        bne fl_1
        sbw user1 posy t2
        lda t2+1
        sta t1
        lda #0                      ; (above 32, either way)
        jsr farther
        lda t2+1
        bne fl_3
        lda t2
        cmp #33
        bcc fl_x
fl_3    lda t1
        asl @
        lda #1
        bcc fl_4
        lda #$FF
fl_4    sta diry
fl_x    rts
        .endif

        .if HAS_cloud || HAS_dopefish
t_glide jsr nextzero
        lda velx
        jsr addnx
        lda vely
        jmp addny
        .endif

        .if HAS_berkeloid || HAS_smirky || HAS_mimrock
t_fall2 jsr gravmid
        lda #0
        sta nx
        sta nx+1
        lda velx
        jmp addnx
        .endif

        .if HAS_smirky || HAS_mimrock
; the shot that touches slf stuns it: action A, stars Y; its speed up + 16
stopit  ldx slf
        pha
        lda o_vely,x
        sta stv
        pla
        jsr stun
        lda stv
        sec
        sbc #16
        sta o_vely,x
        rts
stv     dta 0
sidestop
        lda leftti
        ora rightti
        beq ss_x
        lda #0
        sta velx
ss_x    rts
        .endif

        .if HAS_council
n_council=n_side
t_council
        lda tt
        asl @
        asl @
        asl @
        sta t0
        jsr rnd
        cmp t0
        bcs co_x
        lda #A_COUNCP
        sta act
co_x    rts
        .endif

; ===========================================================================
;  birds and their eggs
; ===========================================================================
        .if HAS_egg
n_egg   lda #1
        sta o_dir,x
eg_x    rts
c_egg   lda oth
        beq eg_1
        jsr isshot
        bne eg_x
        jsr shothit
eg_1    ldx slf
        lda #K_FRIEND
        sta o_kind,x
        lda #3
        sta o_on,x
        lda #A_SHELL
        jsr osetact
        jsr newat
        bcs eg_x
        lda o_x0+2*NUMOBJ,x
        sec
        sbc #$80
        sta o_x0+2*NUMOBJ,x
        bcs eg_2
        dec o_x0+3*NUMOBJ,x
eg_2    lda #K_BIRD
        sta o_kind,x
        lda #1
        sta o_diry,x
        ldy cur                     ; Keen is in the variables, or a shot is
        bne eg_3
        lda o_x0,x
        cmp posx
        lda o_x0+NUMOBJ,x
        sbc posx+1
        jmp eg_4
eg_3    lda o_x0,x
        cmp kx
        lda o_x0+NUMOBJ,x
        sbc kx+NUMOBJ
eg_4    lda #1
        bcc eg_5
        lda #$FF
eg_5    sta o_dir,x
        lda #A_BIRD
        jsr osetact
        lda #0
        sta eg_n
eg_6    jsr newat
        bcs eg_x
        lda #3
        sta o_on,x
        ldy eg_n
        lda eg_vx,y
        sta o_velx,x
        lda eg_vy,y
        sta o_vely,x
        tya
        clc
        adc #A_CHIP0
        jsr osetact
        inc eg_n
        lda eg_n
        cmp #3
        bne eg_6
        rts
eg_n    dta 0
eg_vx   dta <[-28],28,0
eg_vy   dta <[-40],<[-40],<[-56]
d_chip  lda topti
        beq eg_y
        lda #0
        sta velx
        sta vely
eg_y    rts
        .endif

        .if HAS_bird
n_bird  ldy spi
        lda inf_y,y                 ; before Keen in the map: he is at 0 yet
        cmp #KS_Y
        bne bi_1
        lda inf_x,y
        cmp #KS_X
bi_1    lda #$FF
        bcc bi_2
        lda #0
        cmp posx
        lda inf_x,y
        sbc posx+1
        lda #$FF
        bcs bi_2
        lda #1
bi_2    sta o_dir,x
bi_x    rts
t_birdup
        ldx cur
        lda #K_BIRD
        sta o_kind,x
        rts
t_birdwalk
        jsr keendx
        sta dir
        lda ky2+NUMOBJ              ; he stands higher up: fly
        clc
        adc #3
        sta t0
        lda y2
        cmp ky2
        lda y2+1
        sbc t0
        bcc bi_x
        lda o_topti
        beq bi_x
        lda a_left+A_BIRDF0
        sta chunk
        jsr resetclip
        jsr stuckr
        bne bi_x
        lda #A_BIRDF0
        sta act
        lda #2
        sta clipd
        lda #<[-8]
        sta vely
        lda #0
        sta user1
        rts
t_birdfly
        lda #16
        jmp swimto
c_bird  lda oth
        jeq kill
        jsr isshot
        bne bi_x
        ldx slf
        lda #1
        sta o_clip,x
c_birdrest
        jsr isshot
        bne bi_x
        ldx slf
        lda #0
        sta o_velx,x
        tay
        lda #A_BIRDST
        jmp stun
d_bird  lda leftti
        ldx dir
        bpl bi_3
        lda rightti
bi_3    tax
        beq bi_4
        jsr d_walk2
bi_4    lda topti
        jne bi_x
        lda #<[-16]
        sta vely
        lda #2
        sta clipd
        lda #A_BIRDF0
        jmp setact2
d_birdfly
        lda botti
        ora topti
        beq bi_5
        lda user1
        bne bi_5
        inc user1
bi_5    lda velx
        beq bi_7
        bmi bi_6
        lda leftti
        jmp bi_6a
bi_6    lda rightti
bi_6a   beq bi_7
        lda #0
        sta velx
        jsr turnd
bi_7    lda topti                   ; on level ground, with Keen: it tries to land
        cmp #1
        bne bi_8
        sec
        lda ky2
        sbc y2
        tax
        lda ky2+NUMOBJ
        sbc y2+1
        bne bi_8
        txa
        bmi bi_8
        lda act
        pha
        lda #1
        sta clipd
        lda #A_BIRDW0
        jsr setact2
        jsr nextzero
        lda #$80
        sta ny
        jsr simple
        pla
        ldx topti
        bne bi_y
        ldx #2
        stx clipd
        jmp setact2
bi_8    lda botti
        ora topti
        bne bi_y
        sta user1
bi_y    rts
        .endif

        .if HAS_arachnut
n_arachnut=n_side
c_arach lda oth
        jeq kill
c_arachst
        jsr isshot
        bne ar_x
        lda #A_ARAST0
        ldy #0
        jmp stun
ar_x    rts
        .endif
        .if HAS_arachnut || HAS_inchworm
t_arach jsr kside
        sta dir
        rts
        .endif

; ===========================================================================
;  clouds
; ===========================================================================
        .if HAS_cloud
n_cloud lda #1
        sta o_dir,x
cu_x    rts
c_cloud lda oth
        bne cu_x
        ldx slf
        lda #A_CLOUDUP
        jmp osetact2
t_cloud jsr rnd
        cmp tt
        bcs cu_1
        jsr kside
        sta dir
cu_1    lda dir
        ldx #10
        jsr accelx
        lda ky2                     ; over him?
        cmp y2
        lda ky2+NUMOBJ
        sbc y2+1
        bcc cu_x
        sec
        lda OBJ+10*NUMOBJ
        sbc y2
        tax
        lda OBJ+11*NUMOBJ
        sbc y2+1
        bmi cu_2
        cmp #4
        bcc cu_2
        bne cu_x
        txa
        bne cu_x
cu_2    lda x1
        cmp kx2
        lda x1+1
        sbc kx2+NUMOBJ
        bcs cu_x
        lda kx1
        cmp x2
        lda kx1+NUMOBJ
        sbc x2+1
        bcs cu_x
        lda #A_CLOUDC
        sta act
        rts
t_cloudaim
        lda dir
        ldx #10
        jsr accelx
        lda posx                    ; on to a multiple of $80
        and #$7F
        sta t0
        clc
        adc nx
        tax
        lda nx+1
        bmi cu_3
        ora nx
        beq cu_x
        txa
        jpl cu_x
        lda #$80
        ldy #0
        beq cu_4
cu_3    txa
        beq cu_5
        jpl cu_x
cu_5    lda #0
        ldy #$FF
cu_4    sec
        sbc t0
        sta nx
        bne cu_6
        ldy #0
cu_6    sty nx+1
        lda #A_CLOUDS0
        sta act
        rts
t_bolt  jsr newcur
        bcs cu_y
        inc o_x0+NUMOBJ,x
        inc o_x0+3*NUMOBJ,x
        jsr loose
        SND BOLT
        lda #A_BOLT0
        jmp osetact
d_cloud lda leftti
        beq cu_7
        lda #$FF
        bne cu_8
cu_7    lda rightti
        beq cu_y
        lda #1
cu_8    sta dir
        lda #0
        sta velx
cu_y    rts
        .endif

; ===========================================================================
;  berkeloids: they go up and down (user1) over where they are
; ===========================================================================
        .if HAS_berkeloid
n_berkeloid
        lda #8
        sta o_user2,x
        jmp n_side
t_berk  jsr rnd
        cmp #$20
        bcs be_1
        jsr kside
        sta dir
be_1    jsr rnd
        cmp #8
        bcc be_2
        jsr rnd
        cmp #$41
        bcs be_x
        sec
        lda ky
        sbc posy
        sta t2
        lda ky+NUMOBJ
        sbc posy+1
        sta t2+1
        lda #1
        jsr farther
        bcs be_x
        jsr keendx                  ; 1 or 255; 0: he is right here
        cmp dir
        bne be_x
        lda t1
        ora t1+1
        beq be_x
        SND THROW
be_2    lda #A_BERKT0
        sta act
be_x    rts
t_show  lda #1
        sta vis
        rts
t_throw jsr newcur
        bcs t_show
        jsr seen
        lda #K_BERKELOID
        sta o_kind,x
        lda o_x0+2*NUMOBJ,x
        adc #$80                    ; (C=0)
        sta o_x0+2*NUMOBJ,x
        bcc be_3
        inc o_x0+3*NUMOBJ,x
be_3    lda #<[-8]
        sta o_vely,x
        lda dir
        sta o_dir,x
        bmi be_4
        inc o_x0+NUMOBJ,x
        inc o_x0+NUMOBJ,x
        lda #48
        bne be_5
be_4    dec o_x0+NUMOBJ,x
        lda #<[-48]
be_5    sta o_velx,x
        lda #A_FIRE0
        jsr osetact
        jmp t_show
t_thrown
        lda #4
        sta wait
        bne t_show
d_berk  jsr d_walkb
d_hover lda tt
        sta cnt
be_6    lda user2
        ADDS user1
        dec cnt
        bne be_6
        lda user1+1
        bmi be_7
        ora user1
        beq be_y
        lda #0
        sta user1
        sta user1+1
        lda #<[-8]
        bne be_8
be_7    cmp #$FF
        beq be_y
        lda #0
        sta user1
        lda #$FF
        sta user1+1
        lda #8
be_8    sta user2
be_y    rts
d_fire  lda leftti
        ora rightti
        beq be_9
        lda #0
        sta velx
be_9    lda topti
        beq be_y
        SND FIREBALL
        lda #A_FIREG0
        jmp setact2
        .endif

; ===========================================================================
;  inchworms: twelve in one place are a foot
; ===========================================================================
        .if HAS_foot
n_foot  rts
        .endif
        .if HAS_inchworm
n_inchworm
        jsr n_side
        jsr rnd
        lsr @
        lsr @
        lsr @
        lsr @
        lsr @
        sta o_tim,x
in_x9   rts
c_inch  ldy oth                     ; (Keen: K_FRIEND)
        lda o_kind,y
        cmp #K_INCHWORM
        bne in_x9
        ldx slf
        lda o_user1,x
        cmp tlast
        beq iw_1
        lda tlast
        sta o_user1,x
        lda #0
        sta o_user2,x
iw_1    inc o_user2,x
        lda o_user2,x
        cmp #11
        bne in_x9
        SND FOOT
        lda o_x0+3*NUMOBJ,x
        sec
        sbc #5
        sta o_x0+3*NUMOBJ,x
        lda #K_FOOT
        sta o_kind,x
        lda #A_FOOT
        jsr osetact2
        lda #3
        sta iw_n
iw_2    jsr newat
        bcs iw_3
        ldy iw_n
        lda o_x0,x
        adc iw_xl,y
        sta o_x0,x
        lda o_x0+NUMOBJ,x
        adc iw_xh,y
        sta o_x0+NUMOBJ,x
        clc
        lda o_x0+2*NUMOBJ,x
        adc iw_yl,y
        sta o_x0+2*NUMOBJ,x
        lda o_x0+3*NUMOBJ,x
        adc iw_yh,y
        sta o_x0+3*NUMOBJ,x
        lda #3
        sta o_zlay,x
        lda #A_POOF0
        jsr osetact
        dec iw_n
        bpl iw_2
iw_3    ldy nobs                    ; no other worm is left
iw_4    dey
        bmi iw_5
        sty iw_n
        ldx olist,y
        lda o_kind,x
        cmp #K_INCHWORM
        bne iw_6
        jsr objdrop
iw_6    ldy iw_n
        jmp iw_4
iw_5    lda #$FE                    ; (no more pairs in this update: see collide)
        sta cpi
        sta cpj
        rts
iw_n    dta 0
iw_xl   dta <0,<$280,<$100,<[-$80]
iw_xh   dta >0,>$280,>$100,>[-$80]
iw_yl   dta <[-$80],<$100,<$180,<$100
iw_yh   dta >[-$80],>$100,>$180,>$100
        .endif

; ===========================================================================
;  treasure eaters
; ===========================================================================
        .if HAS_smirky
n_smirky=n_side
; C=1: a thing to eat in column gx, row gy
goodie  ldx gx
        ldy gy
        jsr fgat
        lda (pmisc),y
        and #$7F
        cmp #4
        beq go_x
        sec
        sbc #21
        cmp #8
        bcc go_y
        clc
go_x    rts
go_y    sec
        rts
gx      dta 0
gy      dta 0
gn      dta 0
t_smirk lda #A_SMJUMP0
        sta act
        ldy nobs                    ; a thing over it
si_1a   dey
        bmi si_3
        ldx olist,y
        lda o_kind,x
        cmp #K_ITEM
        bne si_1a
        lda o_on,x
        cmp #1
        bne si_1a
        lda x1
        cmp OBJ+6*NUMOBJ,x
        lda x1+1
        sbc OBJ+7*NUMOBJ,x
        bcs si_1a
        lda OBJ+4*NUMOBJ,x
        cmp x2
        lda OBJ+5*NUMOBJ,x
        sbc x2+1
        bcs si_1a
        lda OBJ+12*NUMOBJ,x         ; its y2 < y1 < its y2 + $300
        cmp y1
        lda OBJ+13*NUMOBJ,x
        sbc y1+1
        bcs si_1a
        lda OBJ+13*NUMOBJ,x
        adc #3
        sta t0
        lda y1
        cmp OBJ+12*NUMOBJ,x
        lda y1+1
        sbc t0
        bcs si_1a
si_up   lda #0
        sta velx
        lda #<[-48]
        sta vely
        rts
si_3    lda y1+1                    ; or a tile, in the three rows over it
        sec
        sbc #3
        sta gy
si_4    lda x1+1
        sta gx
si_5    jsr goodie
        bcs si_up
        inc gx
        lda x2+1
        cmp gx
        bcs si_5
        inc gy
        lda gy
        cmp y1+1
        bne si_4
        lda user1
        cmp #2
        bcs si_t
        lda dir                     ; ground in front?
        asl @
        asl @
        clc
        adc xm+1
        sta gx
        lda y2+1
        sec
        sbc #2
        sta gy
        lda #4
        sta gn
si_6    ldx gx
        ldy gy
        jsr fgat
        lda (ptop),y
        bne si_7
        inc gy
        dec gn
        bne si_6
        inc user1
        lda user1
        cmp #2
        bne si_8b
        SND TELE
        jmp si_t
si_8b   jsr turnd
si_7    lda dir
        jsr by20
        sta velx
        lda #<[-24]
        sta vely
        rts
si_t    lda #A_SMTELE0
        sta act
        rts
t_teleport
        lda #0
        sta user1
        sta user1+1
        tay
si_8    cpy nobs
        bcs si_9
        ldx olist,y
        iny
        lda o_kind,x
        cmp #K_ITEM
        bne si_8
        sec
        lda o_x0,x
        sbc #$80
        sta posx
        lda o_x0+NUMOBJ,x
        sbc #0
        sta posx+1
        lda o_x0+2*NUMOBJ,x
        sta posy
        lda o_x0+3*NUMOBJ,x
        sta posy+1
        ldx cur
        lda #A_SMHERE0
        jmp osetact
si_9    lda #NONE
        sta act
si_x9   rts
c_smirk ldy oth
        beq si_x9
        lda o_kind,y
        cmp #K_ITEM
        bne si_a
        tya
        tax
        lda #K_FRIEND
        sta o_kind,x
        lda #3
        sta o_zlay,x
        SND STEAL
        lda #A_STOLEN0
        jmp osetact2
si_a    cmp #K_SHOT
        bne si_x9
        lda #A_SMIST0
        ldy #W_SMIRKY
        jmp stopit
d_smirk mva y1+1 gy
si_b    mva x1+1 gx
si_c    jsr goodie
        bcc si_d
        ldx gx
        ldy gy
        lda #0
        sta chl
        sta chh
        jsr change
        jsr newobj
        bcs si_d
        lda gx
        sta o_x0+NUMOBJ,x
        lda gy
        sta o_x0+3*NUMOBJ,x
        jsr loose
        lda #K_FRIEND
        sta o_kind,x
        sta o_diry,x
        lda #3
        sta o_zlay,x
        lda #A_STOLEN0
        jsr osetact2
si_d    inc gx
        lda x2+1
        cmp gx
        bcs si_c
        inc gy
        lda y2+1
        cmp gy
        bcs si_b
        lda topti
        beq si_e
        lda #A_SMIRK0
        jsr setact2
si_e    lda leftti
        ora rightti
        beq si_f
        inc user1
        jsr turnd
        lda #0
        sta velx
si_f    lda topti
        beq si_g
        lda #0
        sta vely
si_g    rts
        .endif

; ===========================================================================
;  mimrocks
; ===========================================================================
        .if HAS_mimrock
n_mimrock
        lda #1
        sta o_dir,x
        rts
; C=1: Keen's feet are more than five tiles higher or lower
mi_dy   sec
        lda ky2
        sbc y2
        sta t2
        lda ky2+NUMOBJ
        sbc y2+1
        sta t2+1
        lda #5
        jmp farther
t_mimwait
        jsr mi_dy
        bcs mi_x
        jsr kside
        pha
        mwa t1 t2
        lda #3
        jsr farther
        pla
        bcc mi_x
        cmp o_dir                   ; he looks away
        bne mi_x
        sta dir
        lda #A_MIMW0
        sta act
mi_x    rts
t_mimwalk
        jsr mi_dy
        bcs mi_1
        lda dir
        cmp o_dir
        beq mi_2
mi_1    lda #A_MIMR
        sta act
        rts
mi_2    jsr keendx
        mwa t1 t2
        lda #0
        jsr farther                 ; (t2 = |t2|)
        lda t2+1
        cmp #4
        bcs mi_x
        lda dir
        jsr by20
        sta velx
        lda #0
        sta ny
        sta ny+1
        lda #<[-40]
        sta vely
        jsr addny
        lda #A_MIMJ0
        sta act
        rts
c_mimjump
        lda oth
        jeq kill
c_mim   jsr isshot
        bne mi_x
        lda #A_MIMST0
        ldy #W_MIMROCK
        jmp stopit
d_mimjump
        lda topti
        beq mi_3
        lda #<[-20]
        sta vely
        SND CEILING
        lda #A_MIMB
        jsr setact2
mi_3    jsr sidestop
        lda topti
        ora botti
        jmp mi_5
d_mimland
        lda topti
        beq mi_4
        SND CEILING
        lda #A_MIMR
        jsr setact2
mi_4    jsr sidestop
        lda topti
mi_5    beq mi_y
        lda #0
        sta vely
mi_y    rts
        .endif

; ===========================================================================
;  the dopefish and what it eats
; ===========================================================================
        .if HAS_dopefish
n_dopefish
        jsr n_side
n_schoolfish
        lda #2
        sta o_clip,x
        lda o_dir,x
        bne do_x
        lda #1
        sta o_dir,x
do_x    rts
t_fish  lda #10
        jmp swimto
d_fish  lda botti
        ora topti
        beq do_1
        lda user1
        bne do_1
        inc user1
do_1    lda rightti
        ora leftti
        beq do_2
        lda #0
        sta velx
        jsr turnd
        lda #1
        sta user1
do_2    lda botti
        ora topti
        bne do_x
        sta user1
        rts
; user3: home y, user2 and o_was: home x, user1+1: what it eats
c_dope  ldx oth
        bne do_3
        inc eaten
        stx clipd
        SND DIE
        lda #A_EATEN
        jsr setact2
        ldx #0
        jsr objsave
        jmp do_4
do_3    lda o_kind,x
        cmp #K_SCHOOLFISH
        bne do_x
        lda #A_FISHEAT
        jsr osetact2
do_4    ldy oth
        ldx slf
        tya
        sta o_user1+NUMOBJ,x
        lda o_x0,x
        sta o_user2,x
        lda o_x0+NUMOBJ,x
        sta o_was,x
        lda o_x0+2*NUMOBJ,x
        sta OBJ2+3*NUMOBJ,x
        lda o_x0+3*NUMOBJ,x
        sta OBJ2+4*NUMOBJ,x
        lda OBJ+8*NUMOBJ,y
        cmp OBJ+8*NUMOBJ,x
        lda OBJ+9*NUMOBJ,y
        sbc OBJ+9*NUMOBJ,x
        lda #$FF
        bcc do_5
        lda #1
do_5    sta o_dir,x
        lda #A_DOPEEAT
        jsr osetact2
        lda #0
        sta o_clip,x
        rts
; nx, ny = t1, t2, but 32 a tic at most. Z=1: all of it
goto    lda tt
        asl @
        asl @
        asl @
        asl @
        asl @
        sta t0
        lda #0
        sta gt_c
        mwa t1 nx
        mwa t2 ny
        ldx #0
        jsr gt_1
        ldx #ny-nx
        jsr gt_1
        lda gt_c
        rts
gt_1    lda nx+1,x
        bmi gt_2
        bne gt_3
        lda t0
        cmp nx,x
        jcs do_x
gt_3    lda t0
        ldy #0
        beq gt_4
gt_2    lda #0
        sec
        sbc t0                      ; (never 0)
        ldy nx+1,x
        iny
        bne gt_5
        cmp nx,x
        bcc gt_x
        beq gt_x
gt_5    ldy #$FF
gt_4    sta nx,x
        tya
        sta nx+1,x
        inc gt_c
gt_x    rts
gt_c    dta 0
t_eat   ldx user1+1
        lda dir
        bmi do_6
        clc
        lda OBJ+6*NUMOBJ,x
        adc #$20
        sta t1
        lda OBJ+7*NUMOBJ,x
        adc #0
        sta t1+1
        sbw t1 x2
        jmp do_7
do_6    sec
        lda OBJ+4*NUMOBJ,x
        sbc #$20
        sta t1
        lda OBJ+5*NUMOBJ,x
        sbc #0
        sta t1+1
        sbw t1 x1
do_7    sec
        lda o_x0+2*NUMOBJ,x
        sbc posy
        sta t2
        lda o_x0+3*NUMOBJ,x
        sbc posy+1
        sta t2+1
        dec t2+1
        jsr goto
        bne do_y
        ldx user1+1
        bne do_8
        lda #A_EATEN1               ; Keen is gone
        sta o_act
        stx o_tim
        lda #NONE
        sta o_chunk
        lda #1
        sta o_vis
        jsr nextzero
        jmp do_9
do_8    jsr objdrop
do_9    lda #A_BURP0
        sta act
do_y    rts
t_back  ldx cur
        sec
        lda user2
        sbc posx
        sta t1
        lda o_was,x
        sbc posx+1
        sta t1+1
        sbw user3 posy t2
        jsr goto
        bne do_y
        lda #A_DOPE0
        sta act
        lda #2
        sta clipd
        rts
t_burp  jsr newcur
        bcs do_y
        lda o_x0,x
        adc #$80
        sta o_x0,x
        lda o_x0+NUMOBJ,x
        adc #3
        sta o_x0+NUMOBJ,x
        inc o_x0+3*NUMOBJ,x
        inc o_x0+3*NUMOBJ,x
        jsr loose
        lda #K_FRIEND
        sta o_kind,x
        lda #3
        sta o_zlay,x
        lda #4
        sta o_velx,x
        lda #<[-20]
        sta o_vely,x
        SND BURP
        lda #A_DBUB0
        jmp osetact
t_dbub  jsr t_glide
        lda tt
        asl @
        asl @
        asl @
        asl @
        sta t0
        jsr rnd
        cmp t0
        bcs do_z
        lda #0
        sbc velx                    ; (C=0)
        sta velx
        inc velx
do_z    lda posy+1
        cmp #3
        bcs do_w
        lda #NONE
        sta act
do_w    rts
t_eaten inc dead
        rts
        .endif

; ===========================================================================
;  sprites, mines, dart guns, the wetsuit
; ===========================================================================
        .if HAS_sprite
; C=0: Keen is as high up as it is
levelw  lda OBJ+10*NUMOBJ
        cmp y2
        lda OBJ+11*NUMOBJ
        sbc y2+1
        bcs lw_x
        lda y1
        cmp ky2
        lda y1+1
        sbc ky2+NUMOBJ
lw_x    rts
t_sprite
        jsr t_float
        jsr levelw
        bcs lw_x
        jsr kside
        sta dir
        lda #A_SPRITEA
        sta act
        rts
t_aim   jsr levelw
        bcs lw_x
        lda #A_SPRITES
        sta act
        rts
t_spit  jsr newcur
        bcs lw_x
        jsr seen
        lda o_x0+2*NUMOBJ,x
        adc #$80                    ; (C=0)
        sta o_x0+2*NUMOBJ,x
        bcc sp_1
        inc o_x0+3*NUMOBJ,x
sp_1    lda dir
        sta o_dir,x
        SND SHOOT
        SND SPRITESHOT
        lda #A_SPIT0
        jmp osetact
        .endif

        .if HAS_sprite || HAS_dart
d_missile
        lda topti
        ora botti
        ora leftti
        ora rightti
        beq dm_x9
        lda #NONE
        sta act
dm_x9   rts
        .endif

        .if HAS_mine
n_mine  lda #2
        sta o_on,x
        lda spn
        sec
        sbc #69
        tay
        jmp ways
c_mine  lda oth
        bne mn_x9
        ldx slf
        SND EXPLODE
        lda #A_MINEX0
        jsr osetact2
        jmp kill
mn_x9   rts
        .endif

        .if HAS_dart
n_dart  lda spn
        sec
        sbc #53
        cmp #4
        bcc da_1
        sbc #26
        and #3
da_1    sta o_user1,x
        tay
        clc
        lda o_x0,x
        adc da_xl,y
        sta o_x0,x
        lda o_x0+NUMOBJ,x
        adc da_xh,y
        sta o_x0+NUMOBJ,x
        clc
        lda o_x0+2*NUMOBJ,x
        adc da_yl,y
        sta o_x0+2*NUMOBJ,x
        lda o_x0+3*NUMOBJ,x
        adc da_yh,y
        sta o_x0+3*NUMOBJ,x
        lda da_u2,y
        sta o_user2,x
        lda da_ch,y                 ; its hitbox; then nothing is seen of it
        sta o_chunk,x
        lda #0
        sta o_clip,x
        sta o_diry,x
        rts
t_dart  jsr newcur
        bcs da_x
        jsr seen
        ldy user1
        jsr ways
        SND DART
        lda da_act,y
        jmp osetact
da_x    rts
da_act  dta A_DARTU0,A_DARTH0,A_DARTD0,A_DARTH0
        .endif

        .if HAS_mapkeen
        icl 'map.inc'
        .endif

        .if HAS_wetsuit
n_wetsuit
        rts
c_wetsuit
        lda oth
        bne we_x
        lda topti
        beq we_x
        lda #1
        sta leave
        sta wetsuit
        SND FOOT
        lda #M_SUIT
        sta msgq
we_x    rts
        .endif

        .if HAS_plat || HAS_mine || HAS_dart
; the ways of things that go up, right, down, left: number Y, for object X
ways    lda pl_dx,y
        sta o_dir,x
        lda pl_dy,y
        sta o_diry,x
        rts
pl_dx   dta 0,1,0,255
pl_dy   dta 255,0,1,0
        .endif

        .if HAS_plat || HAS_mine || HAS_fallplat
; C=1: a place that stops platforms at tile X, Y
block   jsr infoat
        bne bl_n
        lda inf_lo,x
        cmp #$1F
        bne bl_n
        lda inf_hi,x
        bne bl_n
        rts
bl_n    clc
        rts
        .endif

        .if HAS_plat
n_plat  lda #2
        sta o_on,x
        lda spn
        sec
        sbc #27
        tay
        jmp ways
        .endif
        .if HAS_plat || HAS_mine
t_axis  lda nx
        ora nx+1
        ora ny
        ora ny+1
        jne ax_x
        ldx tt                      ; 12 a tic
        txa
        asl @
        adc tt
        asl @
        asl @
        sta ax_d
        lda dir
        beq ax_v
        bmi ax_l
        lda ax_d
        sta nx
        adw x2 nx t2
        lda x2+1
        jmp ax_1
ax_l    sec
        lda #0
        sbc ax_d
        sta nx
        lda #$FF
        sta nx+1
        adw x1 nx t2
        lda x1+1
ax_1    ldx t2+1
        cmp t2+1
        jeq ax_x
        ldy y1+1
        jsr block
        jcc ax_x
        lda dir
        bmi ax_2
        sec                         ; back to the edge
        lda nx
        sbc t2
        sta nx
        bcs ax_3
        dec nx+1
ax_3    jmp turnd
ax_2    sec
        lda #0
        sbc t2
        ADDS nx
        jmp turnd
ax_v    lda diry
        bmi ax_u
        lda ax_d
        sta ny
        adw y2 ny t2
        lda y2+1
        jmp ax_4
ax_u    sec
        lda #0
        sbc ax_d
        sta ny
        lda #$FF
        sta ny+1
        adw y1 ny t2
        lda y1+1
ax_4    cmp t2+1
        beq ax_x
        ldx x1+1
        ldy t2+1
        jsr block
        bcc ax_x
        lda diry                    ; another one two rows on: it stays between
        asl @
        sta t0
        sec
        lda t2+1
        sbc t0
        tay
        ldx x1+1
        jsr block
        bcc ax_5
        lda #1
        sta vis
        lda #0
        sta ny
        sta ny+1
ax_x    rts
ax_5    lda diry
        bmi ax_6
        sec
        lda ny
        sbc t2
        sta ny
        bcs ax_7
        dec ny+1
ax_7    jmp ax_8
ax_6    sec                         ; + 256 - low byte
        lda ny
        sbc t2
        sta ny
        bcs ax_9
        dec ny+1
ax_9    inc ny+1
ax_8    lda #0
        sec
        sbc diry
        sta diry
        rts
ax_d    dta 0
        .endif

        .if HAS_fallplat
n_fallplat
        lda #2
        sta o_on,x
        lda #0
        sta o_clip,x
        lda o_x0+3*NUMOBJ,x
        sta o_user1+NUMOBJ,x
        rts
t_fpsit lda plat
        cmp cur
        bne fp_x
        lda tt
        asl @
        asl @
        asl @
        asl @
        sta ny
        lda #0
        sta vely
        jsr fp_dy
        cmp #$80
        bcc fp_x
fp_2    lda #A_FPLAT1
fp_a    sta act
fp_x    rts
; posy + ny - user1: 0 to 255 in A
fp_dy   clc
        lda posy
        adc ny
        sec
        sbc user1
        rts
t_fpfall
        jsr gravhigh
        clc
        lda y2
        adc ny
        lda y2+1
        adc ny+1
        cmp y2+1
        beq fp_x
        tay
        ldx x1+1
        jsr block
        bcc fp_x
        lda y2
        eor #$FF
        sta ny
        lda #0
        sta ny+1
        lda plat
        cmp cur
        beq fp_x
        lda #A_FPLAT2
        bne fp_a
t_fprise
        lda plat
        cmp cur
        bne fp_3
        lda #0
        sta vely
        beq fp_2
fp_3    lda user1                   ; up again
        cmp posy
        lda user1+1
        sbc posy+1
        bcc fp_x
        sbw user1 posy ny
        lda #A_FPLAT0
        bne fp_a
        .endif
