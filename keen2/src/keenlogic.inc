; ===========================================================================
;  keenlogic.inc - game logic, run from a 130XE bank at $4000 with the VBXE
;  window off (far_call). No variables here: they all live in main RAM.
; ===========================================================================
; hitbox for the current shape (spritetable, same for every shift)
hitbox  ldx shape                   ; (offsets are 16-bit, unsigned)
        lda kx
        clc
        adc hb_xl_lo,x
        sta kl
        lda kx+1
        adc hb_xl_hi,x
        sta kl+1
        lda kx+2
        adc #0
        sta kl+2
        lda kx
        clc
        adc hb_xh_lo,x
        sta kr
        lda kx+1
        adc hb_xh_hi,x
        sta kr+1
        lda kx+2
        adc #0
        sta kr+2
        lda ky
        clc
        adc hb_yl_lo,x
        sta kt
        lda ky+1
        adc hb_yl_hi,x
        sta kt+1
        lda ky+2
        adc #0
        sta kt+2
        lda ky
        clc
        adc hb_yh_lo,x
        sta kb
        lda ky+1
        adc hb_yh_hi,x
        sta kb+1
        lda ky+2
        adc #0
        sta kb+2
        rts

; ---- AccelerateX(A) ----------------------------------------------------------
accx    sta amt
        ldx #0
        ora #0
        jpl ax_0
        dex
ax_0    stx amt+1
        ldy #TICS
ax_l    lda xspd
        clc
        adc amt
        sta xspd
        lda xspd+1
        adc amt+1
        sta xspd+1
        jmi ax_n                    ; clamp to -120..120
        jne ax_max
        lda xspd
        cmp #121
        jcc ax_ok
ax_max  lda #120
        sta xspd
        lda #0
        sta xspd+1
        jmp ax_ok
ax_n    cmp #$FF
        jne ax_min
        lda xspd
        cmp #$88
        jcs ax_ok
ax_min  lda #$88
        sta xspd
        lda #$FF
        sta xspd+1
ax_ok   cpy #1                      ; every tic but the last adds to xmove
        jeq ax_nx
        lda xmv
        clc
        adc xspd
        sta xmv
        lda xmv+1
        adc xspd+1
        sta xmv+1
ax_nx   dey
        jne ax_l
        rts

; ---- DoGravity ---------------------------------------------------------------
gravity lda yspd+1                  ; fast cases (same result as the loop)
        bmi gv_neg
        bne gv_term                 ; >= 256: 200 from the first tic
        lda yspd
        cmp #183
        bcc gv_lin                  ; 0..182: never reaches the clamp
        cmp #197
        bcc gv_slow
gv_term lda #200                    ; 197 and up: 200 all the way
        sta yspd
        lda #0
        sta yspd+1
        lda ymv                     ; ymove += 5 * 200
        clc
        adc #<1000
        sta ymv
        lda ymv+1
        adc #>1000
        sta ymv+1
        rts
gv_neg  cmp #$FE                    ; >= -400 ($FE70): linear too
        bcc gv_slow
        bne gv_lin
        lda yspd
        cmp #$70
        bcc gv_slow
gv_lin  lda yspd                    ; ymove += 5 * yspeed + 45, yspeed += 18
        sta amt
        lda yspd+1
        sta amt+1
        asl amt
        rol amt+1
        asl amt
        rol amt+1
        lda amt
        clc
        adc yspd
        sta amt
        lda amt+1
        adc yspd+1
        sta amt+1
        lda amt
        clc
        adc #45
        sta amt
        bcc gv_l1
        inc amt+1
gv_l1   lda ymv
        clc
        adc amt
        sta ymv
        lda ymv+1
        adc amt+1
        sta ymv+1
        lda yspd
        clc
        adc #18
        sta yspd
        bcc gv_l2
        inc yspd+1
gv_l2   rts
gv_slow ldy #TICS
gr_l    lda yspd
        clc
        adc #3
        sta yspd
        lda yspd+1
        adc #0
        sta yspd+1
        jmi gr_n                    ; clamp to -400..200
        jne gr_max
        lda yspd
        cmp #201
        jcc gr_ok
gr_max  lda #200
        sta yspd
        lda #0
        sta yspd+1
        jmp gr_ok
gr_n    cmp #$FE                    ; -400 = $FE70
        jcc gr_min
        jne gr_ok
        lda yspd
        cmp #$70
        jcs gr_ok
gr_min  lda #$70
        sta yspd
        lda #$FE
        sta yspd+1
gr_ok   cpy #1
        jeq gr_nx
        lda ymv
        clc
        adc yspd
        sta ymv
        lda ymv+1
        adc yspd+1
        sta ymv+1
gr_nx   dey
        jne gr_l
        rts

; ---- MoveObon: move += speed * 6, then clip ---------------------------------
move_obon
        lda xspd                    ; xmv += xspd*6
        asl @
        sta m6
        lda xspd+1
        rol @
        sta m6+1                    ; *2
        lda m6
        asl @
        sta m6b
        lda m6+1
        rol @
        sta m6b+1                   ; *4
        lda m6
        clc
        adc m6b
        sta m6
        lda m6+1
        adc m6b+1
        sta m6+1                    ; *6
        lda xmv
        clc
        adc m6
        sta xmv
        lda xmv+1
        adc m6+1
        sta xmv+1
        lda yspd                    ; ymv += yspd*6
        asl @
        sta m6
        lda yspd+1
        rol @
        sta m6+1
        lda m6
        asl @
        sta m6b
        lda m6+1
        rol @
        sta m6b+1
        lda m6
        clc
        adc m6b
        sta m6
        lda m6+1
        adc m6b+1
        sta m6+1
        lda ymv
        clc
        adc m6
        sta ymv
        lda ymv+1
        adc m6+1
        sta ymv+1
        ; fall through

; ---- ClipMoveObon: returns BLOCK_* bits in A --------------------------------
clip    lda xmv                     ; limit moves to 15 pixels
        sta cv
        lda xmv+1
        sta cv+1
        jsr clamp15
        lda cv
        sta xmv
        lda cv+1
        sta xmv+1
        lda ymv
        sta cv
        lda ymv+1
        sta cv+1
        jsr clamp15
        lda cv
        sta ymv
        lda cv+1
        sta ymv+1
        lda #0
        sta result

        ; ---- vertical ----
        TILEOF kb
        sta tob
        TILEOF kt
        sta tot
        ADD24S kb, ymv
        ADD24S kt, ymv
        TILEOF kl
        sta ctl
        TILEOF kr
        sta ctr
        lda ymv+1
        jmi cl_up
        ora ymv
        jne cl_dn
        jmp cl_h
cl_dn   TILEOF kb                   ; moving down: crossed into a new row?
        cmp tob
        jne cl_d1
        jmp cl_h
cl_d1   sta cty
        lda ctl
        sta lx
cl_d2   ldx lx
        ldy cty
        jsr getflag
        and #FL_NORTH
        jne cl_d3
        lda lx
        cmp ctr
        jeq cl_h
        inc lx
        jmp cl_d2
cl_d3   lda #0                      ; landed: extra = (bottom+1) % TILEGLOBAL
        sta yspd
        sta yspd+1
        lda kb
        clc
        adc #1
        sta ext
        lda kb+1
        adc #0
        and #$0F
        sta ext+1
        lda ymv
        sec
        sbc ext
        sta ymv
        lda ymv+1
        sbc ext+1
        sta ymv+1
        SUB24U kt, ext
        SUB24U kb, ext
        lda #BLOCK_DOWN
        sta result
        jmp cl_h

cl_up   TILEOF kt                   ; moving up
        cmp tot
        jeq cl_h
        sta cty
        lda ctl
        sta lx
cl_u2   ldx lx
        ldy cty
        jsr getflag
        and #FL_SOUTH
        jne cl_u3
        lda lx
        cmp ctr
        jeq cl_h
        inc lx
        jmp cl_u2
cl_u3   lda #0                      ; head bump: extra = TILEGLOBAL - top % TILEGLOBAL
        sta yspd
        sta yspd+1
        lda #0
        sec
        sbc kt
        sta ext
        lda kt+1
        and #$0F
        sta ext+1
        lda #$10
        sbc ext+1
        sta ext+1
        lda ymv
        clc
        adc ext
        sta ymv
        lda ymv+1
        adc ext+1
        sta ymv+1
        ADD24U kt, ext
        ADD24U kb, ext
        lda #BLOCK_UP
        sta result

        ; ---- horizontal ----
cl_h    TILEOF kl
        sta tol
        TILEOF kr
        sta tor
        ADD24S kl, xmv
        ADD24S kr, xmv
        TILEOF kt
        sta ctt
        TILEOF kb
        sta ctb
        lda xmv+1
        jmi cl_lf
        ora xmv
        jne cl_rt
        jmp cl_x
cl_rt   TILEOF kr                   ; moving right
        cmp tor
        jne cl_r1
        jmp cl_x
cl_r1   sta ctx
        lda ctt
        sta lx
cl_r2   ldx ctx
        ldy lx
        jsr getflag
        and #FL_WEST
        jne cl_r3
        lda lx
        cmp ctb
        jeq cl_x
        inc lx
        jmp cl_r2
cl_r3   lda #0                      ; extra = (right+1) % TILEGLOBAL
        sta xspd
        sta xspd+1
        lda kr
        clc
        adc #1
        sta ext
        lda kr+1
        adc #0
        and #$0F
        sta ext+1
        lda xmv
        sec
        sbc ext
        sta xmv
        lda xmv+1
        sbc ext+1
        sta xmv+1
        SUB24U kl, ext
        SUB24U kr, ext
        lda result
        ora #BLOCK_RIGHT
        sta result
        jmp cl_x

cl_lf   TILEOF kl                   ; moving left
        cmp tol
        jeq cl_x
        sta ctx
        lda ctt
        sta lx
cl_l2   ldx ctx
        ldy lx
        jsr getflag
        and #FL_EAST
        jne cl_l3
        lda lx
        cmp ctb
        jeq cl_x
        inc lx
        jmp cl_l2
cl_l3   lda #0                      ; extra = TILEGLOBAL - left % TILEGLOBAL
        sta xspd
        sta xspd+1
        lda #0
        sec
        sbc kl
        sta ext
        lda kl+1
        and #$0F
        sta ext+1
        lda #$10
        sbc ext+1
        sta ext+1
        lda xmv
        clc
        adc ext
        sta xmv
        lda xmv+1
        adc ext+1
        sta xmv+1
        ADD24U kl, ext
        ADD24U kr, ext
        lda result
        ora #BLOCK_LEFT
        sta result
cl_x    lda result
        rts

; clamp cv to -15..15 pixels (-$0F00..$0F00)
clamp15 lda cv+1
        jmi c15n
        cmp #$0F
        jcc c15x
        jne c15p
        lda cv
        jeq c15x
c15p    lda #0
        sta cv
        lda #$0F
        sta cv+1
        rts
c15n    cmp #$F1
        jcs c15x
        lda #0
        sta cv
        lda #$F1
        sta cv+1
c15x    rts

; wall flags of the tile at X (column), Y (row)
getflag cpx #$FF                    ; column -1 (x < 0): GETTILE wraps to
        bne gf_r                    ; the last tile of the row above
        dey
        ldx lvw
        dex
gf_r    lda rowlo,y
        sta gp
        lda rowhi,y
        sta gp+1
        txa
        tay
        lda (gp),y
        tax
        lda tflag,x
        rts

; ---- PlayerCheckMapBorders (uses x/y before the move is applied) ---------
borders lda kx                      ; x < originxmin + 8 px?
        cmp #<$2800
        lda kx+1
        sbc #>$2800
        lda kx+2
        sbc #0
        jcs bd_1
        lda #<$2800
        sta kx
        lda #>$2800
        sta kx+1
        lda #0
        sta kx+2
        jmp bd_xz
bd_1    lda pxmax                   ; x > playerxmax?
        cmp kx
        lda pxmax+1
        sbc kx+1
        lda pxmax+2
        sbc kx+2
        jcs bd_y
        COPY24 kx, pxmax
bd_xz   lda #0
        sta xspd
        sta xspd+1
        sta xmv
        sta xmv+1
bd_y    lda ky                      ; y < originymin?
        cmp #<$2000
        lda ky+1
        sbc #>$2000
        lda ky+2
        sbc #0
        jcs bd_2
        lda #<$2000
        sta ky
        lda #>$2000
        sta ky+1
        lda #0
        sta ky+2
        sta yspd
        sta yspd+1
        sta ymv
        sta ymv+1
        rts
bd_2    lda pymax                   ; y > playerymax: fell out
        cmp ky
        lda pymax+1
        sbc ky+1
        lda pymax+2
        sbc ky+2
        jcs bd_x
        lda #S_PLUMMET
        jsr play_snd
        jmp kill                    ; fell out of the level
bd_x    rts

; KEENBLOKSND when walking into a wall (every other 16 ticks)
blok_snd
        lda block
        and #BLOCK_LEFT|BLOCK_RIGHT
        beq bs_x
        lda inttime
        and #$10
        beq bs_x
        lda #S_KEENBLOK
        jmp play_snd
bs_x    rts

; ---- shared: start a jump from the ground ---------------------------------
jump_setup
        lda xspd
        sta temp3
        lda xspd+1
        sta temp3+1
        lda #0
        sta xspd
        sta xspd+1
        sta temp2
        sta temp2+1
        sta temp1
        lda #SH_JUMPR1
        ldx ldir
        jpl js_1
        lda #SH_JUMPL1
js_1    sta bshape
        lda #T_START
        sta think
        rts

; xspd sign: N=1 negative, Z=1 zero (for A after the call: 0, 1 or $FF)
xsign   lda xspd+1
        jmi xs_n
        ora xspd
        jeq xs_z
        lda #1
        rts
xs_n    lda #$FF
        rts
xs_z    lda #0
        rts

; left/right input with reversal check (shared by walk and jump)
steer   lda #2
steer_a sta samt                    ; A = acceleration per tic
        lda cdir
        and #DIR_RIGHT
        jeq sr_l
        lda samt
        jsr accx
        jsr xsign
        jpl sr_x
        lda #0
        sta cdir
        rts
sr_l    lda cdir
        and #DIR_LEFT
        jeq sr_x
        lda #0
        sec
        sbc samt
        jsr accx
        jsr xsign
        jmi sr_x
        jeq sr_x
        lda #0
        sta cdir
sr_x    rts

; slow down toward 0 by A per tic (A = 3 on ground, 1 in the air)
friction
        sta fr
        jsr xsign
        jeq fr_x
        jmi fr_n
        lda #0                      ; moving right: accelerate by -fr
        sec
        sbc fr
        jsr accx
        jsr xsign
        jpl fr_x
        lda #0
        sta xspd
        sta xspd+1
        rts
fr_n    lda fr
        jsr accx
        jsr xsign
        jmi fr_x
        lda #0
        sta xspd
        sta xspd+1
fr_x    rts

; ---- KeenWalk (v1.31) ---------------------------------------------------------
th_walk TILEOF kl                   ; floor type under Keen
        sta ctl
        TILEOF kr
        sta ctr
        TILEOF kb
        clc
        adc #1
        sta cty
        lda #1
        sta floor
        lda ctl
        sta lx
tw_f    ldx lx
        ldy cty
        jsr getflag
        and #FL_NORTH
        cmp #2
        jcc tw_f1
        sta floor
tw_f1   lda lx
        cmp ctr
        jeq tw_f2
        inc lx
        jmp tw_f
tw_f2   lda temp4                   ; riding: a plain floor
        beq tw_f3
        lda #1
        sta floor
tw_f3   lda btn1
        jeq tw_1
        jsr jump_setup
tw_1    lda floor
        cmp #3
        jcs tw_2
        jsr steer
tw_2    lda floor                   ; friction on normal ground, no input
        cmp #1
        jne tw_3
        lda cdir
        jne tw_3
        lda #3
        jsr friction
tw_3    lda floor                   ; floor 3: keep sliding
        cmp #3
        jne tw_4
        lda ldir
        jeq tw_4
        jmi tw_3n
        lda #180
        sta xspd
        lda #0
        sta xspd+1
        jmp tw_4
tw_3n   lda #<-180
        sta xspd
        lda #>-180
        sta xspd+1
tw_4    lda #0                      ; walk animation frame
        ldx floor
        cpx #3
        jcs tw_5
        lda inttime
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
tw_5    sta anim
        jsr xsign
        jne tw_6
        lda #SH_WALKR1              ; standing
        ldx ldir
        jpl tw_5a
        lda #SH_WALKL1
tw_5a   sta shape
        jmp tw_7
tw_6    jmi tw_6l
        lda #1
        sta ldir
        lda #SH_WALKR1
        clc
        adc anim
        sta shape
        jmp tw_7
tw_6l   lda #$FF
        sta ldir
        lda #SH_WALKL1
        clc
        adc anim
        sta shape
tw_7    jsr xsign                   ; walking sounds, every other 16 ticks
        jeq tw_7s
        lda floor
        cmp #3
        jcs tw_7s
        lda inttime
        and #$10
        jeq tw_7s
        lda inttime
        and #$20
        beq tw_7w
        lda #S_KEENWLK2
        bne tw_7p
tw_7w   lda #S_KEENWALK
tw_7p   jsr play_snd
tw_7s   jsr gravity
        jsr move_obon
        sta block
        jsr borders
        jsr blok_snd
        lda block
        and #BLOCK_DOWN
        jne tw_8
        lda temp4                   ; (not when he rides)
        bne tw_8
        lda #T_JUMP                ; walked off a ledge
        sta think
        lda #S_PLUMMET
        jmp play_snd
tw_8    lda btn1
        jeq tw_8b
        jsr jump_setup
tw_8b   jsr b2_edge                 ; button 2: the pogo stick
        jeq tw_9
        lda touched                 ; at a switch: flip it instead
        beq tw_8c
        jsr toggle_switch
        jmp tw_9
tw_8c   lda #0
        sta temp1
        sta temp1+1
        lda xspd
        sta temp2
        lda xspd+1
        sta temp2+1
        lda #0
        sta xspd
        sta xspd+1
        lda pogo
        jeq tw_9
        lda #T_POGOG                ; (baseshape not set: original bug)
        sta think
tw_9    jsr both_edge               ; both buttons: shoot
        jeq tw_x
        jsr shoot_setup
tw_x    lda temp4
        beq tw_xx
        dec temp4
tw_xx   rts

; ---- KeenStartJump --------------------------------------------------------------
th_start
        lda temp1                   ; shape = base + temp1 / 6
        ldx #0
ts_d    cmp #6
        jcc ts_d1
        sbc #6
        inx
        jmp ts_d
ts_d1   txa
        clc
        adc bshape
        sta shape
        lda btn1
        jeq ts_1
        lda temp2                   ; button held: build up jump speed
        clc
        adc #TICS*6
        sta temp2
        jcc ts_2
        inc temp2+1
        jmp ts_2
ts_1    lda temp1                   ; released early: shorter crouch
        cmp #12
        jcs ts_2
        lda #24
        sec
        sbc temp1
        sta temp1
ts_2    lda cdir                    ; build up the jump's x speed
        and #DIR_RIGHT
        jeq ts_3
        lda temp3
        clc
        adc #TICS*2
        sta temp3
        lda temp3+1
        adc #0
        sta temp3+1
        jmi ts_4
        jne ts_2m
        lda temp3
        cmp #121
        jcc ts_4
ts_2m   lda #120
        sta temp3
        lda #0
        sta temp3+1
        jmp ts_4
ts_3    lda cdir
        and #DIR_LEFT
        jeq ts_4
        lda temp3
        sec
        sbc #TICS*2
        sta temp3
        lda temp3+1
        sbc #0
        sta temp3+1
        jpl ts_4
        cmp #$FF
        jne ts_3m
        lda temp3
        cmp #$88
        jcs ts_4
ts_3m   lda #$88
        sta temp3
        lda #$FF
        sta temp3+1
ts_4    lda #0
        sta xspd
        sta xspd+1
        lda temp1
        clc
        adc #TICS
        sta temp1
        cmp #36
        jcc ts_5
        lda #T_JUMP                 ; take off
        sta think
        lda yspd
        sec
        sbc temp2
        sta yspd
        lda yspd+1
        sbc temp2+1
        sta yspd+1
        lda temp3
        sta xspd
        lda temp3+1
        sta xspd+1
        lda #S_KEENJUMP
        jsr play_snd
ts_5    jsr gravity
        jsr move_obon
        jsr borders
        lda btn1
        and btn2
        jeq ts_x
        jmp shoot_setup
ts_x    rts

; ---- KeenJump -------------------------------------------------------------------
th_jump jsr steer
        lda cdir
        jne tj_1
        lda #1
        jsr friction
tj_1    lda #SH_JUMPL6
        ldx ldir
        cpx #1
        jne tj_2
        lda #SH_JUMPR6
tj_2    sta shape
        jsr xsign
        jeq tj_3
        sta ldir
tj_3    jsr gravity
        jsr move_obon
        sta block
        jsr blok_snd
        lda block
        and #BLOCK_DOWN
        jeq tj_4
        lda #T_WALK                ; landed
        sta think
        lda #S_KEENLAND
        jmp play_snd
tj_4    lda block
        and #BLOCK_UP
        beq tj_4b
        lda #S_BUMPHEAD
        jsr play_snd
tj_4b   jsr borders
        jsr b2_edge
        jeq tj_5
        lda touched
        beq tj_4c
        jsr toggle_switch
        jmp tj_5
tj_4c   lda pogo
        jeq tj_5
        lda #T_POGOA
        sta think
tj_5    jsr both_edge
        jeq tj_x
        jmp shoot_setup
tj_x    rts

; ---- ScrollScreen ----------------------------------------------------------------
scroll  lda kx                      ; d = x - originx
        sec
        sbc ox3
        sta dd
        lda kx+1
        sbc ox3+1
        sta dd+1
        lda kx+2
        sbc ox3+2
        sta dd+2
        lda xmv+1
        jmi sc_xl
        ora xmv
        jeq sc_y
        lda dd+2                    ; moving right: d > 11 tiles?
        jmi sc_y
        jne sc_xr
        lda dd+1
        cmp #$B0
        jcc sc_y
        jne sc_xr
        lda dd
        jeq sc_y
sc_xr   ADD24S ox3, xmv
        lda oxmax                   ; clamp to originxmax
        cmp ox3
        lda oxmax+1
        sbc ox3+1
        lda oxmax+2
        sbc ox3+2
        jcs sc_y
        COPY24 ox3, oxmax
        jmp sc_y
sc_xl   lda dd+2                    ; moving left: d < 9 tiles?
        jmi sc_xl2
        jne sc_y
        lda dd+1
        cmp #$90
        jcs sc_y
sc_xl2  ADD24S ox3, xmv
        lda ox3+2                   ; clamp to originxmin (2 tiles)
        jmi sc_xl3
        jne sc_y
        lda ox3+1
        cmp #$20
        jcs sc_y
sc_xl3  lda #0
        sta ox3
        sta ox3+2
        lda #$20
        sta ox3+1

sc_y    lda ky                      ; d = y - originy
        sec
        sbc oy3
        sta dd
        lda ky+1
        sbc oy3+1
        sta dd+1
        lda ky+2
        sbc oy3+2
        sta dd+2
        lda ymv+1
        jmi sc_yu
        ora ymv
        jeq sc_x
        lda dd+2                    ; moving down: d > 7 tiles?
        jmi sc_x
        jne sc_yd
        lda dd+1
        cmp #$70
        jcc sc_x
        jne sc_yd
        lda dd
        jeq sc_x
sc_yd   ADD24S oy3, ymv
        lda oymax
        cmp oy3
        lda oymax+1
        sbc oy3+1
        lda oymax+2
        sbc oy3+2
        jcs sc_x
        COPY24 oy3, oymax
        rts
sc_yu   lda dd+2                    ; moving up: d < 3 tiles?
        jmi sc_yu2
        jne sc_x
        lda dd+1
        cmp #$30
        jcs sc_x
sc_yu2  ADD24S oy3, ymv
        lda oy3+2
        jmi sc_yu3
        jne sc_x
        lda oy3+1
        cmp #$20
        jcs sc_x
sc_yu3  lda #0
        sta oy3
        sta oy3+2
        lda #$20
        sta oy3+1
sc_x    rts

; ===========================================================================
;  level start (KEEN2ACT.C LoadLevel / KEENACTS.C PlayLevel)
; ===========================================================================
; bounds from the level size (call after lvw/lvh are set)
set_bounds
        lda lvw                     ; originxmax = (W - 22) tiles
        sec
        sbc #22
        jsr tile24
        COPY24 oxmax, t24
        lda lvh                     ; originymax = (H - 15) tiles + 8 px
        sec
        sbc #15
        jsr tile24
        lda t24+1
        ora #$08
        sta t24+1
        COPY24 oymax, t24
        lda lvw                     ; playerxmax = (W - 3) tiles
        sec
        sbc #3
        jsr tile24
        COPY24 pxmax, t24
        lda lvh                     ; playerymax = H tiles
        jsr tile24
        COPY24 pymax, t24
        rts

; t24 = A tiles in global units
tile24  pha
        asl @
        asl @
        asl @
        asl @
        sta t24+1
        pla
        lsr @
        lsr @
        lsr @
        lsr @
        sta t24+2
        lda #0
        sta t24
        rts

reset_keen
        lda lvtab+3                 ; start tile from the level (info 255)
        jsr tile24
        COPY24 kx, t24
        lda lvtab+4
        jsr tile24
        lda t24+1
        ora #$08                    ; + 8 pixels
        sta t24+1
        COPY24 ky, t24
        lda #0
        sta xspd
        sta xspd+1
        sta yspd
        sta yspd+1
        sta xmv
        sta xmv+1
        sta ymv
        sta ymv+1
        sta think
        sta temp1
        sta temp2
        sta temp2+1
        sta temp3
        sta temp3+1
        sta bshape
        sta inttime
        sta inttime+1
        sta kdead
        lda #SH_WALKL1
        sta shape
        lda #1
        sta ldir
        lda kx                      ; originx = x - 10 tiles, clamped
        sec
        sbc #0
        sta ox3
        lda kx+1
        sbc #$A0
        sta ox3+1
        lda kx+2
        sbc #0
        sta ox3+2
        jmi rk_1
        jne rk_2
        lda ox3+1
        cmp #$20
        jcs rk_2
rk_1    lda #0
        sta ox3
        sta ox3+2
        lda #$20
        sta ox3+1
rk_2    lda oxmax
        cmp ox3
        lda oxmax+1
        sbc ox3+1
        lda oxmax+2
        sbc ox3+2
        jcs rk_3
        COPY24 ox3, oxmax
rk_3    lda ky                      ; originy = y - 5 tiles, clamped
        sec
        sbc #0
        sta oy3
        lda ky+1
        sbc #$50
        sta oy3+1
        lda ky+2
        sbc #0
        sta oy3+2
        jmi rk_4
        jne rk_5
        lda oy3+1
        cmp #$20
        jcs rk_5
rk_4    lda #0
        sta oy3
        sta oy3+2
        lda #$20
        sta oy3+1
rk_5    lda oymax
        cmp oy3
        lda oymax+1
        sbc oy3+1
        lda oymax+2
        sbc oy3+2
        jcs rk_6
        COPY24 oy3, oymax
rk_6    jmp hitbox

