; ===========================================================================
;  swim.inc - Keen in the wetsuit (Keen 4, Well of Wishes) and his bubbles:
;  ck4_misc.c CK4_KeenSwim, ck_phys.c CK_PhysFullClipToWalls,
;  ck_play.c CK_MapCamera (Omnispeak, GPL v2 or later)
; ===========================================================================
NUMBUB=8
bubt    dta 0                       ; tics since the last bubble
nbub    dta 0
rndix   dta 0
sw_l    dta 0
sw_u    dta 0
bx0     :NUMBUB dta 0               ; bubbles, the oldest first
bx1     :NUMBUB dta 0
by0     :NUMBUB dta 0
by1     :NUMBUB dta 0
bvx     :NUMBUB dta 0
bch     :NUMBUB dta 0

rnd     inc rndix                   ; US_RndT
        ldy rndix
        lda rnd_tab,y
        rts

t_swim  lda velx
        and #$80
        sta sw_l
        ldx #1
        lda vely
        bmi sm_1
        cmp #4
        bcc sm_1
        dex
sm_1    stx sw_u
        lda bubt
        clc
        adc tt
        sta bubt
        cmp #61
        bcc sm_2
        jsr newbub
        SND BUBBLE
sm_2    lda jmpp                    ; a stroke
        beq sm_5
        lda jmpw
        bne sm_5
        inc jmpw
        lda xdir
        beq sm_3
        jsr by18
        sta velx
sm_3    lda ydir
        beq sm_4
        jsr by18
        sta vely
sm_4    ldx act
        lda a_next,x
        sta act
sm_5    lda xdir
        beq sm_6
        sta dir
sm_6    lda tt
        sta cnt
sm_7    lda tlast                   ; the speed changes every 8th tic
        sec
        sbc cnt
        and #7
        bne sm_c
        lda velx
        ldy #1
        jsr drag
        ldx xdir
        jsr push
        clc
        adc velx
        sta velx
        lda xdir
        bne sm_8
        lda velx
        and #$80
        cmp sw_l
        beq sm_8
        lda #0
        sta velx
sm_8    lda vely
        ldy #5
        jsr drag
        ldx ydir
        jsr push
        clc
        adc vely
        sta vely
        ldx ydir
        bne sm_c
        ldx sw_u
        beq sm_c
        cmp #0
        bmi sm_c
        cmp #5
        bcc sm_c
        lda #0
        sta vely
sm_c    lda velx
        ADDS nx
        lda vely
        ADDS ny
        dec cnt
        jne sm_7
        rts

by18    asl @                       ; 1, -1 -> 18, -18
        lda #18
        bcc b18_1
        lda #<[-18]
b18_1   rts
; speed A -> drag: -3 above 12, -1 from Y up, 1 above -12, else 3
drag    sty t0
        cmp #0
        bmi dg_2
        cmp #13
        bcs dg_3
        cmp t0
        bcs dg_4
dg_5    lda #1
        rts
dg_3    lda #<[-3]
        rts
dg_4    lda #$FF
        rts
dg_2    cmp #<[-11]
        bcs dg_5
        lda #3
        rts
push    cpx #0                      ; A += 2 * X (-1, 0, 1)
        beq pu_x
        bmi pu_m
        clc
        adc #2
pu_x    rts
pu_m    sec
        sbc #2
        rts

d_swim  lda rightti
        ora leftti
        beq ds_1
        lda #0
        sta velx
ds_1    lda vely
        beq ds_x
        bmi ds_2
        lda topti
        jmp ds_3
ds_2    lda botti
ds_3    beq ds_x
        lda #0
        sta vely
ds_x    rts

; ---- CK_PhysFullClipToWalls ---------------------------------------------------
fullclip
        lda #<239
        jsr lim_nx
        bit ny+1
        bmi fc_1
        lda ny+1
        bne fc_2
        lda ny
        cmp #240
        bcc fc_3
fc_2    mwa #239 ny
        jmp fc_3
fc_1    lda ny
        cmp #<[-239]
        lda ny+1
        sbc #>[-239]
        bcs fc_3
        mwa #-239 ny
fc_3    mwa posx oldx
        mwa posy oldy
        adw posx nx
        adw posy ny
        lda #0
        sta topti
        sta botti
        sta leftti
        sta rightti
        lda #1
        sta vis
        ldx cur                     ; o_free = frees: there was nothing solid in its box
        lda box
        beq fc_a
        lda o_free,x
        cmp frees
        bne fc_a
        jsr boxsize                 ; and are its tiles the same as before?
        lda posx+1
        cmp oldx+1
        bne fc_b
        lda posy+1
        cmp oldy+1
        bne fc_b
        clc
        lda oldx
        adc bx_wl,y
        lda oldx+1
        adc bx_wh,y
        sta t0
        clc
        lda posx
        adc bx_wl,y
        lda posx+1
        adc bx_wh,y
        cmp t0
        bne fc_b
        clc
        lda oldy
        adc bx_hl,y
        lda oldy+1
        adc bx_hh,y
        sta t0
        clc
        lda posy
        adc bx_hl,y
        lda posy+1
        adc bx_hh,y
        cmp t0
        bne fc_b
        jmp fc_x
fc_a    lda #0
        sta o_free,x
fc_b    jsr stuck
        beq fc_f
        mwa oldx posx               ; without the x part?
        jsr stuck
        bne fc_4
        jsr fc_side
        jmp fc_f
fc_4    ldx #0                      ; without the y part?
        lda ny+1
        bmi fc_5
        ora ny
        beq fc_5
        inc topti
        bne fc_6
fc_5    inc botti
fc_6    adw posx nx
        mwa oldy posy
        jsr stuck
        beq fc_f
        mwa oldx posx
        jsr fc_side
        jmp fc_x
fc_f    ldx cur
        lda frees
        sta o_free,x
fc_x    jsr resetclip
        lda #1                      ; (its tiles are still those of the box)
        sta box
        jmp ph_9
fc_side lda nx+1
        bmi fc_7
        ora nx
        beq fc_7
        inc leftti
        rts
fc_7    inc rightti
        rts

; Z=0: something solid in the box at posx, posy
stuck   jsr boxsize
        clc
        lda posx
        adc bx_wl,y
        lda posx+1
        sta stx0
        adc bx_wh,y
        sta t1+1
        clc
        lda posy
        adc bx_hl,y
        lda posy+1
        sta cy
        adc bx_hh,y
        sta t2+1
        jmp st_1
; the same for its hitbox
stuckr  lda x1+1
        sta stx0
        lda x2+1
        sta t1+1
        lda y1+1
        sta cy
        lda y2+1
        sta t2+1
st_1    lda stx0
        sta cx
st_2    ldx cx
        ldy cy
        jsr fgat
        lda (ptop),y
        ora (pright),y
        ora (pbot),y
        ora (pleft),y
        bne st_x
        inc cx
        lda t1+1
        cmp cx
        bcs st_2
        inc cy
        lda t2+1
        cmp cy
        bcs st_1
        lda #0
st_x    rts
stx0    dta 0
; Y = the box of the one in the variables: 0 Keen, 1 a bird, 2 a small fish, 3 the dopefish
boxsize ldy #0
        ldx cur
        beq st_x
boxof   lda o_kind,x                ; ... of object X
        sec
        sbc #K_BIRD-1
        tay
        rts
bx_wl   dta <$280,<$400,<$100,<$580
bx_wh   dta >$280,>$400,>$100,>$580
bx_hl   dta <$180,<$200,<$80,<$400
bx_hh   dta >$180,>$200,>$80,>$400

; ---- CK_MapCamera -----------------------------------------------------------------
mapcam  lda #0
        sta cdx
        sta cdx+1
        sta cdy
        sta cdy+1
        adw scrx #[144*16] ct
        cpw x1 ct
        bcs mc_1
        sbw x1 ct cdx
        jmp mc_2
mc_1    adw scrx #[192*16] ct
        cpw ct x2
        bcs mc_2
        sbw x2 ct cdx
        adw cdx #16
mc_2    adw scry #[80*16] ct
        cpw y1 ct
        bcs mc_3
        sbw y1 ct cdy
        jmp cm_j
mc_3    adw scry #[112*16] ct
        cpw ct y2
        bcs mc_4
        sbw y2 ct cdy
mc_4    jmp cm_j

; ---- bubbles -------------------------------------------------------------------------
newbub  jsr nextzero                ; (as CK_SetAction does for the bubble)
        sta bubt
        jsr rnd
        rol @
        rol @
        rol @
        and #3
        clc
        adc #A_BUB0
        tay
        ldx nbub
        cpx #NUMBUB
        bcs nb_x
        lda a_left,y
        sta bch,x
        lda posy
        sta by0,x
        lda posy+1
        sta by1,x
        lda #4
        sta bvx,x
        ldy dir
        bmi nb_1
        lda posx
        clc
        adc #$80
        sta bx0,x
        lda posx+1
        adc #1
        bne nb_2
nb_1    lda posx
        sta bx0,x
        lda posx+1
nb_2    sta bx1,x
        inc nbub
nb_x    rts

bubbles ldx #0
bb_1    cpx nbub
        jcs nb_x
        clc
        lda bx0,x                   ; (they are 112 wide and high)
        adc #112
        lda bx1,x
        adc #4
        cmp scrx+1
        bcc bb_del
        lda by0,x
        clc
        adc #112
        lda by1,x
        adc #4
        cmp scry+1
        bcc bb_del
        lda scrx+1
        adc #23                     ; (C=1)
        cmp bx1,x
        bcc bb_del
        lda scry+1
        clc
        adc #17
        cmp by1,x
        bcc bb_del
        lda by1,x
        sta bubold
        lda tt                      ; up 24 a tic, 4 to one side
        sta cnt
bb_2    lda by0,x
        sec
        sbc #24
        sta by0,x
        bcs bb_3
        dec by1,x
bb_3    ldy #0
        lda bvx,x
        bpl bb_4
        dey
bb_4    clc
        adc bx0,x
        sta bx0,x
        tya
        adc bx1,x
        sta bx1,x
        dec cnt
        bne bb_2
        lda tt
        asl @
        asl @
        asl @
        asl @
        sta t0
        jsr rnd
        cmp t0
        bcs bb_5
        lda bvx,x
        eor #$FF
        adc #1                      ; (C=0)
        sta bvx,x
bb_5    lda bubold                  ; near the top: gone
        cmp #3
        bcc bb_del
        inx
        jmp bb_1
bb_del  txa                         ; the later ones move down
        pha
bb_6    cpx #NUMBUB-1
        bcs bb_7
        lda bx0+1,x
        sta bx0,x
        lda bx1+1,x
        sta bx1,x
        lda by0+1,x
        sta by0,x
        lda by1+1,x
        sta by1,x
        lda bvx+1,x
        sta bvx,x
        lda bch+1,x
        sta bch,x
        inx
        bne bb_6
bb_7    pla
        tax
        dec nbub
        jmp bb_1

bubdraw lda #0
        sta bubi
bd_1    ldx bubi
        cpx nbub
        bcs bd_x
        lda bx0,x
        sta spx
        lda bx1,x
        sta spx+1
        lda by0,x
        sta spy
        lda by1,x
        sta spy+1
        lda bch,x
        tax
        jsr sprset
        jsr topix
        jsr blit
        inc bubi
        bne bd_1
bd_x    rts
bubi    dta 0
bubold  dta 0
