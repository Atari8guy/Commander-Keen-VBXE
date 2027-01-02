; ===========================================================================
;  message.inc - windows over the picture: what people say, the level he enters,
;  "Try Again", "Game Over" (ck4_misc.c, ck_game.c; Omnispeak, GPL v2 or later).
;
;  Kept in VRAM; message (keen.asm) puts it at LVT for a while. mkimage.py draws the
;  windows, here they are only unpacked into the hidden screen and copied from there.
;
;  The hidden screen meanwhile: +$0000 a window, +$5000 the numbers of the countdown,
;  +$6000 three rows of one colour, +$6300 the lists that show the numbers
; ===========================================================================
        jmp ms_go
wdir    :3*64 dta 0                 ; where the windows are in the storage image (mkimage.py)

ms_go   lda msg                     ; first the sound there is ends; but while a level loads
        cmp #M_ENTER                ; from the cartridge it goes on, and so it does for the
        beq mz_0                    ; status window and the pause
        cmp #M_STATUS
        bcc mz_1
        cmp #M_MENU
        bcs mz_1
mz_0    lda sdev
        bne mz_2
mz_1    jsr sndwait
mz_2    lda msg
        cmp #M_MENU
        bcs mz_8
        jsr mz_go
        lda msg
        cmp #M_LINDSEY
        beq mz_3
        cmp #M_JANITOR
        bne mz_4
mz_3    jsr mulevel                 ; the level's music again, from its start
mz_4    lda msgr
        rts
mz_8    ldx #0                      ; the menu and saved games: another program
mz_9    lda blow,x
        sta LOADER,x
        inx
        cpx #blow_n
        bne mz_9
        jmp LOADER
; menu.inc here instead of this, which is read again after it. MENUPG - MSGPG more pages of the
; level's code go into VRAM meanwhile, behind the ring
blow
        .local bn,LOADER
        jsr more
        lda TOC+12
        ldx TOC+13
        jsr at_
        lda TOC+14
        ldx #>LVT
        jsr unlz
        jsr LVT
        lda TOC+TOCMSG
        ldx TOC+TOCMSG+1
        jsr at_
        lda #MSGPG
        ldx #>LVT
        jsr unlz
        lda #$FF                    ; (CVMARK isn't clean)
        sta cvno
more    mwa #[RING+14*$1500]/256 vp
        lda #>[LVT+MSGPG*256]
        sta ex_a+2
        sta ex_b+2
        ldx #MENUPG-MSGPG
        .if MENUPG > MSGPG+10
        .error 'menu.inc needs more pages than there are behind the ring'
        .endif
        jmp ex_0
at_     ldy #0
        sty soff
        dey
        sty spg
        sty spg+1
        jsr seek
        lda pbmain
        sta rdbank
        rts
; a page of a map (mpq: bank, page) to mbuf, and back
mapget  lda mpq+1
        sta mg_1+2
        jsr mbk
mg_1    lda $4000,y
        sta mbuf,y
        iny
        bne mg_1
        beq mg_3
mapput  lda mpq+1
        sta mg_2+2
        jsr mbk
mg_4    lda mbuf,y
mg_2    sta $4000,y
        iny
        bne mg_4
mg_3    lda pbmain
        sta PORTB
        rts
mbk     lda mpq
        ora pbbank
        sta PORTB
        ldy #0
        rts
mpq     dta 0,0
        .endl
blow_n=*-blow
mbuf=LOADER+$100
mz_go   lda msg                     ; some have their own music or sound
        cmp #M_LINDSEY
        bne mz_5
        jsr muoff
        SND FOOT
        lda msg
mz_5    cmp #M_JANITOR
        beq mz_6
        cmp #M_COUNCIL
        bne mz_7
mz_6    lda #WONDLO
        ldx #WONDHI
        ldy #WONDBK
        jsr mustart
mz_7    ldx back
        inx
        stx ms_hid                  ; the screens: $14000, $24000
        txa
        eor #3
        sta ms_vis
        lda #0
        sta msgr
        ldx msg
        lda ms_lo-1,x
        sta ms_j+1
        lda ms_hi-1,x
        sta ms_j+2
ms_j    jmp $FFFF
M_ENTER=1
M_AGAIN=2
M_OVER=3
M_LINDSEY=4
M_JANITOR=5
M_SWIM=6
M_SUIT=7
M_COUNCIL=8
M_HELP=9
M_STATUS=10
M_PAUSE=11
M_MENU=12                           ; ... (see mz_8)
M_RESTORE=13
ms_lo   dta <m_enter_,<m_again_,<m_over_,<m_lind,<m_jan,<m_swim_,<m_suit_,<m_coun,<m_help_,<m_stat_,<m_paus_
ms_hi   dta >m_enter_,>m_again_,>m_over_,>m_lind,>m_jan,>m_swim_,>m_suit_,>m_coun,>m_help_,>m_stat_,>m_paus_

; ---- who says what: windows one after the other --------------------------------------
m_lind  ldx #0                      ; Princess Lindsey, in two levels
        lda level
        cmp #7
        beq ml_1
        ldx #2
ml_1    txa
        pha
        clc
        adc #W_LINDSEY
        jsr say
        pla
        clc
        adc #W_THANKS
sayt    jsr say
        lda #W_TALK2                ; (and he looks up)
say     jsr window
        jmp button
m_jan   lda #0
mj_1    pha
        clc
        adc #W_JANITOR
        jsr say
        pla
        clc
        adc #1
        cmp #5
        bne mj_1
        rts
m_swim_ lda #W_SWIM
        bne say
m_suit_ lda #W_SUIT
        bne sayt
m_coun  lda #W_COUNCIL
        ldx level
        cpx #17                     ; (under water)
        bne mu_1
        lda #W_COUNCIL+1
mu_1    jsr say
        lda council
        clc
        adc #W_KEEN-1
        jsr sayt
        lda council
        cmp #8
        jeq ending
        rts

; ---- "Game Over!": four seconds, or a button ---------------------------------------------
m_over_ lda council                 ; (not after the ending)
        cmp #8
        beq mo_r
        lda #W_OVER
        jsr window
        jsr msrel
        lda #18                     ; (18 * 16 tics)
        sta ms_n
mo_1    jsr blink
        bcc mo_2
        dec ms_n
        beq mo_x
mo_2    jsr pressed
        bcs mo_1
mo_x    jmp msrel
mo_r    rts

; C=1: another 16 tics have gone
blink   lda tcnt
        and #16
        cmp ms_b
        clc
        beq bn_x
        sta ms_b
        sec
bn_x    rts

; ---- the level he enters; cdown (keen.asm) then counts while it is loaded ------------------
m_enter_
        lda level
        clc
        adc #W_ENTER
        jsr window
        lda #W_COUNT                ; the numbers: 24 x 24 each
        ldx #$50
        jsr wload
        lda #0
        sta bsrc
        lda #$90
        sta bsrc+1
        ldx #0
me_1    txa
        pha
        lda #0
        sta bmode
        lda #<[104*320+80]
        ldx #>[104*320+80]
        jsr todst
        mwa #24 bsy
        lda #1
        sta bsx
        lda #23
        ldx #23
        jsr list                    ; (only the list)
        pla
        tax
        ldy #0
me_2    lda LISTW,y                 ; (each a list of its own)
        sta ms_l,x
        inx
        iny
        cpy #21
        bne me_2
        clc
        lda bsrc
        adc #<576
        sta bsrc
        lda bsrc+1
        adc #>576
        sta bsrc+1
        cpx #5*21
        bne me_1
        lda #$A3
        jsr page
me_3    lda ms_l,y
        sta (dst),y
        iny
        cpy #5*21
        bne me_3
        lda #0                      ; the first list
        sta cda
        lda #$A3
        sta cda+1
        lda ms_hid
        sta cda+2
        lda #5
        sta cdn
        jmp bank0

; ---- "Try Again": msgr = 1 if he would rather go to the map --------------------------------
m_again_
        lda level
        clc
        adc #W_AGAIN-1
        jsr window
        ldx #2                      ; rows of one colour: two for the frame, and the window's
ma_c    txa
        pha
        clc
        adc #$A0
        jsr page
        pla
        tax
        lda ms_col,x
mc_c    sta (dst),y
        iny
        bne mc_c
        dex
        bpl ma_c
        jsr bank0
        jsr msrel
        lda #$FF
        sta ms_b
        sta ms_s
ag_1    lda STICK0
        lsr @
        bcc ag_u
        lsr @
        bcc ag_d
        ldx CH
        inx
        beq ag_2
        dex
        txa
        and #$3F
        ldx #$FF
        stx CH
        cmp #$0E                    ; up, down, Esc
        beq ag_u
        cmp #$0F
        beq ag_d
        cmp #$1C
        bne ag_6
        ldx #1
        stx msgr
        bne ag_e
ag_6    cmp #$0C                    ; Return, space
        beq ag_e
        cmp #$21
        beq ag_e
        bne ag_2
ag_u    ldx #0
        beq ag_n
ag_d    ldx #1
ag_n    stx msgr
ag_2    jsr blink
        bcs ag_3
        lda msgr
        cmp ms_s
        beq ag_4
ag_3    ldx ms_s                    ; the frame where it was: away, if it moves
        bmi ag_5
        cpx msgr
        beq ag_5
        lda #$A2
        jsr frame
ag_5    ldx msgr
        stx ms_s
        ldy #$A0
        lda ms_b
        bne *+4
        ldy #$A1
        tya
        jsr frame
ag_4    lda STRIG0
        bne ag_1
ag_e    jmp msrel
ms_col  dta 12,1,15

; the frame round choice X, from page A of the hidden screen
frame   sta bsrc+1
        lda #0
        sta bsrc
        sta bmode
        sta bsx
        sta bsy
        sta bsy+1
        stx fr_x
        ldx #0
fr_1    stx fr_i                    ; (the second choice: some lines down)
        ldy fr_i
        lda fr_l,y
        ldx fr_h,y
        ldy fr_x
        beq fr_2
        clc
        adc #<[AGAIN2*320]
        pha
        txa
        adc #>[AGAIN2*320]
        tax
        pla
fr_2    jsr todst
        ldy fr_i
        lda fr_bw,y
        ldx fr_bh,y
        jsr one
        ldx fr_i
        inx
        cpx #4
        bne fr_1
        rts
FRAT=[56+AGAIN1]*320+72+12
fr_l    dta <FRAT,<[FRAT+12*320],<[FRAT+320],<[FRAT+320+AGAINW-2]
fr_h    dta >FRAT,>[FRAT+12*320],>[FRAT+320],>[FRAT+320+AGAINW-2]
fr_bw   dta AGAINW-1,AGAINW-1,1,1
fr_bh   dta 1,1,10,10
fr_i    dta 0
fr_x    dta 0

; ---- window A on the screen ------------------------------------------------------------------
window  pha
        ldx #$00
        jsr wload
        pla
        tax
        lda w_kind,x
        tay
        lda #0
        sta bsrc
        sta bsy+1
        lda #$40
        sta bsrc+1
        lda #1
        sta bsx
        sta bmode
        lda wk_w,y
        sta bsy
        tya
        pha
        ldx wk_ah,y
        lda wk_al,y
        jsr todst
        pla
        tay
        ldx wk_h,y
        dex
        lda wk_w,y
        sec
        sbc #1
; a copy of its own: A + 1 wide, X + 1 lines, from the hidden screen, and wait
one     ldy #0
one_    jsr list_
        jsr golist
bwait   ldy #$13
on_1    lda (vbx),y
        bne on_1
        rts
list    ldy #0
list_   sta bw
        sty bw+1
        stx bh
        lda ms_hid
        sta bsrc+2
        mwa #320 bdy
        jsr bank0
        jsr newlist
        jsr put
        jmp endlist
; bdst = place X:A in the picture he sees
todst   sta bdst
        txa
        clc
        adc #$40
        sta bdst+1
        lda ms_vis
        adc #0
        sta bdst+2
        rts
; VRAM page A of the hidden screen ($40-...) in the window: dst. Y = 0
page    sta vp
        lda ms_hid
        sta vp+1
        jsr vwin
        ldy #0
        rts
; unpack window A to page X of the hidden screen
wload   pha
        txa
        clc
        adc #$40
        sta vp
        lda ms_hid
        sta vp+1
        pla
        tax
        lda #$FF                    ; (PAGEBUF may hold something else)
        sta spg
        sta spg+1
        lda wdir+128,x
        sta soff
        lda w_kind,x
        pha
        ldy wdir+64,x
        lda wdir,x
        pha
        tya
        tax
        pla
        jsr seek
        lda pbbank                  ; (the fourth bank: no map in it)
        sta rdbank
        pla
        tay
        lda wk_pg,y
        jsr bkpages
        lda pbmain
        sta rdbank
        rts

; ---- buttons -----------------------------------------------------------------------------------
button  jsr msrel
bu_1    jsr pressed
        bcs bu_1
msrel   lda STRIG0                  ; none pressed, for a little while: switches bounce
        beq msrel
        lda SKSTAT
        and #4
        beq msrel
        lda tcnt
        sta ms_t
ms_1    lda STRIG0
        beq msrel
        lda tcnt
        sec
        sbc ms_t
        cmp #3
        bcc ms_1
        lda #$FF
        sta CH
        rts
; C=0: fire or a key
pressed lda STRIG0
        cmp #1
        bcc pr_x
        lda CH
        cmp #$FF
pr_x    rts

ms_hid  dta 0
ms_vis  dta 0
ms_n    dta 0
ms_b    dta 0
ms_s    dta 0
ms_t    dta 0
ms_l=PAGEBUF                        ; (the loader reads on with a new page)
        icl 'help.inc'
        icl 'status.inc'
        icl '../build/windows.inc'
        .if * > LVT+MSGPG*256-512
        .error 'message.inc is too long'
        .endif
