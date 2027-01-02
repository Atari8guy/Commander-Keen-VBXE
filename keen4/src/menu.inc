; ===========================================================================
;  menu.inc - the title screen; the menu, the original's "computer wrist" (US_RunCards, ck_us_2.c,
;  id_us_2.c; Omnispeak, GPL v2 or later); saved games (CK_SaveGame, CK_LoadGame).
;
;  Only in memory while needed, at LVT: titles (keen.asm) loads it when there is no level,
;  bn (message.inc) in the middle of a game, and then it puts back what was there.
;
;  One screen shows the watch, and all that changes on it is copied from the sheet (mkimage.py):
;  letters in two colours, marks, headings. The sheet is in the other screen, or at $34000
;  without a game, when the title stays in the first one.
; ===========================================================================
        .local menu
        jmp mu_go
mdir    :9 dta 0                    ; title, watch, sheet: their places in the storage image (mkimage.py)

mu_go   tsx
        stx msp
        lda msg
        cmp #M_RESTORE
        jeq restore
        lda pbbank                  ; (the fourth bank: no map in it)
        sta rdbank
        mwa #320 bdy
        lda #0
        sta bmode
        sta bw+1
        sta sfx
        lda play                    ; (on and off are in the code)
        cmp #$08
        bne *+5
        inc sfx
        lda mu_on+1
        sta mus
        lda msg
        jne mu_g
; ---- the title --------------------------------------------------------------------------
mu_t    lda lives                   ; a game is over: the high scores, then the title
        bpl mu_s
        ldx #NSEQ
        stx dseq
        lda #5
        jne nx_2
mu_s    jsr newgame
        lda msgr
        bne mu_u
        lda dseq
        jne nextd
mu_u    lda #1
        ldx #0
        jsr mpic
        lda #0
        jsr tshow
        lda #2                      ; the menu, while he looks at the title
        ldx #1
        jsr mpic
        lda #3
        sta shhi
        ldx #2
        jsr mpic
        jsr release
        lda msgr                    ; back from the help: to the menu
        bne tti_4
tti_2   lda #0
        jsr tshow
        lda #2                      ; 420 tics, then the original plays by itself
        sta tts_n
tts_1   lda tcnt
        sta tts_t
tti_3   lda tcnt
        sec
        sbc tts_t
        cmp #210
        bcc tts_2
        dec tts_n
        bne tts_1
        beq nextd
tts_2   lda HELPFG
        jne thelp
        lda STRIG0                  ; any key
        beq tti_4
        ldx CH
        inx
        beq tti_3
tti_4   jsr release
        lda #0
        sta msgr
        sta item
        sta dseq
        lda #2
        sta mvis
        jsr gocard0
        lda #1
        jsr tshow
        jmp tm_loop
; the next recording; after the last one the title
nextd   ldx dseq
        inc dseq
        cpx #NSEQ
        bcc nx_1
        lda #0
        sta dseq
        jmp mu_u
nx_1    lda dm_seq,x
        cmp #6
        beq tstory
nx_2    sta demo
        tax
        lda dm_lev-1,x
        sta level
        lda #1
        sta diffic
        jmp mexit
tts_n   dta 0
tts_t   dta 0
dm_seq  dta 1,6,2,5,3,4
NSEQ=*-dm_seq
tstory  ldy #0                      ; the story (story.inc): then everything again
        tya
        sta (vbx),y
        sta soff
        lda #$FF                    ; (PAGEBUF may hold something else)
        sta spg
        sta spg+1
        lda TOC+TOCSTORY
        ldx TOC+TOCSTORY+1
        jsr seek
        lda pbmain
        sta rdbank
        lda #STORYPG
        ldx #>STORYAT
        jsr unlz
        jsr STORYAT
        sta msgr
        ldx msp
        txs
        jmp titles
        icl '../build/demolev.inc'
thelp   ldx msp                     ; (it needs both screens: then everything again)
        txs
        lda #M_HELP
        jsr message
        lda #0
        sta HELPFG
        inc msgr
        jmp titles

; ---- in a game -----------------------------------------------------------------------------
mu_g    jsr muoff
        lda #4                      ; "return to game"
        sta item
        lda #1
        sta unsaved
        ldx #1
        jsr mpich
        lda back
        jsr tshow
        ldx back
        inx
        stx shhi
        ldx #2
        jsr mpich
        lda #0
        jsr gocard
        jsr release

; ---- the menu ---------------------------------------------------------------
tm_loop lda tcnt                    ; the mark blinks: 35 tics on, 35 off
        sec
        sbc tblink
        cmp #35
        bcc tm_1
        lda ton
        eor #1
        ldx item
        jsr mark
tm_1    lda msg
        bne tm_h
        lda HELPFG
        bne thelp
tm_h    jsr getkey
        bcs tm_5
        cmp #$0E
        jeq tm_up
        cmp #$0F
        jeq tm_down
        cmp #$0C
        beq tm_sel
        cmp #$21
        beq tm_sel
        cmp #$1C
        beq tm_esc
        ldx #tkeys_n-1              ; the letter of an item goes to it
tm_2    cmp tkeys,x
        bne tm_3
        ldy tkitem,x
        sty t0
        tya
        lsr @
        lsr @
        lsr @
        cmp card
        beq tm_4
        lda tkeys,x
tm_3    dex
        bpl tm_2
        bmi tm_loop
tm_4    lda t0
        and #7
        jmp tm_go
tm_5    lda STRIG0
        bne tm_6
        jsr release
tm_sel  ldx item
        jsr usable
        bcs tm_s
        SND NEEDCARD
        jmp tm_loop
tm_s    ldy card
        lda se_l,y
        sta tm_j+1
        lda se_h,y
        sta tm_j+2
tm_j    jsr $FFFF                   ; X = the item
        jmp tm_loop
tm_esc  ldy card
        lda cup,y
        bpl tm_b
        jsr doquit
        jmp tm_loop
tm_b    jsr gocard
        jmp tm_loop

tm_6    lda STICK0                  ; the stick: at once, then again and again
        and #3
        cmp tstick
        beq tm_7
        sta tstick
        ldx #25
        bne tm_8
tm_7    cmp #3
        beq tm_9
        lda tcnt
        sec
        sbc twhen
        cmp twait
        bcc tm_9
        ldx #10
tm_8    stx twait
        lda tcnt
        sta twhen
        lda tstick
        lsr @
        bcc tm_up
        lsr @
        bcc tm_down
tm_9    jmp tm_loop

tm_up   ldx item                    ; (no further at the ends)
        beq tm_9
        dex
        txa
        jmp tm_go
tm_down lda item
        clc
        adc #1
        ldx card
        cmp cn,x
        beq tm_9
tm_go   pha
        ldx item                    ; the old one, the new one
        lda #0
        jsr ditem
        pla
        tax
        stx item
        jsr dlit
        jmp tm_loop

se_l    dta <se_main,<se_new,<se_load,<se_save,<se_conf,<se_snd,<se_mus,<se_opt
se_h    dta >se_main,>se_new,>se_load,>se_save,>se_conf,>se_snd,>se_mus,>se_opt

; ---- what an item does -------------------------------------------------------------------
se_main cpx #4
        beq se_back
        cpx #5
        beq se_end
        cpx #6
        bne *+5
        jmp se_pad
        bcs doquit
        cpx #1
        beq se_dir
        cpx #2
        bne se_sub
se_dir  jsr diropen                 ; load, save: what is on the disk?
        bne nodisk
        ldx item
se_sub  inx                         ; new: card 1, load: 2, save: 3, configure: 4
        txa
        jmp gocard
nodisk  lda #D_NODISK
tellerr jsr confirm
        jmp dcard
se_back lda msg                     ; on with the demos, or (0) with the game
        jeq nextd
        lda #0
        beq mexit
se_end  lda #D_END
        bne dq_1
doquit  lda msg                     ; there is no DOS to go to: the title
        beq dq_t
        lda #D_QUIT
dq_1    jsr ask
        lda #$80                    ; $80: to the title
mexit   sta msgr
        ldx msp
        txs
        rts
dq_t    ldx msp
        txs
        jmp tti_2
se_new  stx mn_s
        lda #D_NEW
        jsr ask
        lda mn_s
        sta diffic
        lda #0
        sta level
        jsr newgame
        lda #1                      ; 1: load the level
        bne mexit
se_conf txa
        clc
        adc #5
        pha
        tax
        cpx #7
        beq sc_1
        lda sfx-5,x                 ; (what is chosen is marked, too)
        sta csel,x
sc_1    pla
        jmp gocard
se_snd  stx sfx                     ; off: play returns at once
        lda sn_op,x
        sta play
        bne se_drw
se_mus  stx mus
        stx mu_on+1                 ; (see mustart)
se_drw  jmp dcard
se_opt  lda scorebox
        eor #$78              ; CLC or RTS
        sta scorebox
        jmp dcard
sn_op   dta $60,$08                 ; RTS, PHP

; a question if something would be lost: back to the menu unless he wants it
ask     ldx unsaved
        beq as_x
        jsr confirm
        bcs as_x
        ldx msp
        txs
        jsr dcard
        jmp tm_loop
as_x    rts

; ---- a saved game: loaded after its level has been (restore) -------------------------------------
se_load jsr entry
        lda sdir+4,y
        cmp TOC+TOCSAVE
        bne sl_o
        lda sdir+5,y
        cmp TOC+TOCSAVE+1
        beq sl_y
sl_o    lda #D_OTHER
        jmp tellerr
sl_y    lda #D_LOAD
        jsr ask
        ldx item
        stx goto_lv                 ; (not in use until he enters a level)
        jsr entry
        lda sdir+1,y
        sta level
        jsr nameof
        lda #T_LOADING
        jsr tell
        lda #M_RESTORE
        sta lslot
        lda #1
        jmp mexit
; X = a slot: Y = its entry in the directory
entry   txa
        sta t0
        asl @
        asl @
        adc t0
        asl @
        asl @
        asl @
        adc #8
        tay
        rts
; the name of slot X to mname
nameof  jsr entry
        ldx #0
no_1    lda sdir+6,y
        sta mname,x
        beq no_x
        iny
        inx
        bne no_1
no_x    rts

; ---- save: first its name -----------------------------------------------------------------------
se_save inc typing
        jsr dcard                   ; (this writes over mname)
        ldx item
        jsr entry
        lda sdir,y
        bne sv_1
        sta mname
        beq sv_2
sv_1    jsr nameof
sv_2    jsr typein
        php
        dec typing
        plp
        jcs se_drw
        lda mname
        bne sv_3
        ldx #T_NONAME
        jsr string
        ldy #8
sv_4    lda (ptr),y
        sta mname,y
        dey
        bpl sv_4
sv_3    lda #T_SAVING
        jsr tell
        jsr writeit
        beq sv_5
        pha                         ; (1, 2)
        jsr diropen                 ; what is there now?
        jsr dcard
        pla
        cmp #1
        jeq nodisk
        lda #D_NOWRITE
        jne tellerr
sv_5    lda #0
        sta unsaved
        jmp dcard

; C=0: mname has been typed
typein  jsr release
ty_0    lda #0
        sta ton
ty_n    jsr field
ty_1    lda tcnt
        sec
        sbc tblink
        cmp #35
        bcc ty_2
        lda ton
        eor #1
        sta ton
        jsr field
ty_2    lda STRIG0
        beq ty_ok
        lda CH
        cmp #$FF
        beq ty_1
        ldx #$FF
        stx CH
        tax
        bmi ty_1                    ; (with CONTROL)
        and #$3F
        cmp #$0C
        beq ty_ok
        cmp #$1C
        sec
        beq ty_x
        ldy #$FF                    ; how long it is
ty_3    iny
        lda mname,y
        bne ty_3
        txa
        and #$3F
        cmp #$34
        beq ty_del
        sty t1
        cpy #32
        bcs ty_1
        jsr mwidth
        cmp #138
        bcs ty_1
        txa                         ; the OS knows its letter
        tay
        lda (KEYDEF),y
        cmp #32
        bcc ty_1
        cmp #$7B
        bcs ty_1
        ldy t1
        sta mname,y
        iny
ty_4    lda #0
        sta mname,y
        beq ty_0
ty_del  dey
        bmi ty_1
        bpl ty_4
ty_ok   jsr release
        clc
ty_x    rts

; ---- draw ----------------------------------------------------------------------------------------
; to card A
gocard0 lda #0
gocard  ldx card                    ; (it remembers what was selected)
        ldy item
        sta card
        pha
        tya
        sta csel,x
        pla
        tax
        lda csel,x
        sta item
; all of the card
dcard   jsr mopen
        ldx #0                      ; the frame, nothing in it, two lines
        lda #rects_n
        jsr drects
        jmp dc_3
; the rectangles from X to A
drects  sta dr_e+1
dc_1    txa
        pha
        ldy rects+4,x
        lda rects,x
        sta qx
        lda rects+1,x
        sta qy
        lda rects+2,x
        sta bw
        lda rects+3,x
        sta bh
        tya
        tax
        jsr bar
        pla
        clc
        adc #5
        tax
dr_e    cpx #0
        bne dc_1
        rts
; heading X at qx
dhead         lda hd_w,x
        sta bw
        lda #15
        sta bh
        lda #48
        sta qy
        lda hd_l,x
        ldy hd_h,x
        jmp copy
dc_3    lda #80
        sta qx
        ldx card
        jsr dhead
        lda #0
        sta gcol
        ldx #T_FOOT1                ; below
        ldy typing
        beq *+4
        ldx #T_FOOT5
        stx di
        jsr string
        lda #78
        sta qx
        lda #135
        sta qy
        jsr text
        ldx di
        inx
        jsr string
        jsr mwidth
        sta t0
        lda #230
        sec
        sbc t0
        sta qx
        jsr text
        ldx #T_FOOT4
        ldy card
        bne *+4
        ldx #T_FOOT3
        jsr string
        lda #143
        sta qy
        lda #74
        ldx #160
        jsr centre_
        jsr text
        jsr mclose
        ldx #0                      ; the items
dc_2    lda #0
        cpx item
        bne *+4
        lda #1
        stx dc_i
        jsr ditem
        ldx dc_i
        inx
        ldy card
        txa
        cmp cn,y
        bne dc_2
        rts
;            x, y, width - 1, lines - 1, colour: 0 behind everything, 1, 2, 3 white
rects   dta 74,48,160,102,3, 75,49,158,100,0, 77,55,154,0,1, 77,133,154,0,1
rects_n=*-rects
        dta 74,48,160,102,3, 75,49,158,100,0, 77,60,154,0,1, 77,143,154,0,1       ; (Paddle War)
rects_m=*-rects

; item X, selected (A = 1)
dlit    lda #1
ditem   jsr row
        bcs ds_0
        lda #75
        sta qx
        lda #158
        sta bw
        lda #7
        sta bh
        ldx #0
        jsr bar
        jsr icon
        ldx di
        jsr usable
        lda #0
        bcc *+5
        lda ton
        sta gcol
        ldx card
        lda cx,x
        clc
        adc #8
        sta qx
        inc qy
        lda cfirst,x
        clc
        adc di
        tax
        cpx #4                      ; "return to game"
        bne di_3
        lda msg
        beq di_4
        ldx #T_GAME
di_3    cpx #18
        bne di_4
        lda scorebox
        cmp #$60
        bne di_4
        ldx #T_BOXOFF
di_4    jsr string
        jsr text
        jmp mclose
ds_0    jsr border                  ; a saved game
        ldx di
        jsr entry
        lda sdir,y
        beq ds_1
        ldx di
        jsr nameof
        jsr nameptr
        lda #2
        bne ds_2
ds_1    ldx #T_EMPTY
        jsr string
        lda #60
ds_2    pha
        jsr inside
        ldx card
        pla
        clc
        adc cx,x
        sta qx
        lda ton
        sta gcol
        jsr text
        jmp mclose
; the name being typed
field        ldx item
        lda ton
        jsr row
        jsr inside
        ldx card
        lda cx,x
        clc
        adc #2
        sta qx
        lda #1
        sta gcol
        jsr nameptr
        jsr text
        lda ton
        beq fi_1
        dec qx
        ldx #95
        jsr glyph
fi_1    jmp mclose
nameptr mwa #mname ptr
        rts
; clear the inside of the border, ptr stays; the place of words
inside  ldx card
        lda cx,x
        clc
        adc #1
        sta qx
        inc qy
        inc qy
        lda #145
        sta bw
        lda #6
        sta bh
        ldx #0
        jmp bar
; the border of a saved game at qy, ton: bright. qy stays
border  ldx card
        lda cx,x
        sta qx
        lda #148
        sta bw
        lda #0
        sta bh
        jsr bo_c
        lda qy
        pha
        clc
        adc #9
        sta qy
        jsr bo_c
        pla
        sta qy
        lda #0
        sta bw
        lda #9
        sta bh
        jsr bo_c
        lda qx
        clc
        adc #148
        sta qx
bo_c    lda ton
        eor #1
        tax
        inx
        jmp bar
; the mark of item X alone: A = 1 bright
mark    jsr row
        bcs mk_1
        jsr icon
        jmp mclose
mk_1    jsr border
        jmp mclose
; item X, selected or not (A): qy = its line; C=1: a saved game
row     sta ton
        stx di
        lda tcnt
        sta tblink
        jsr mopen
        lda #8
        ldx card
        cpx #2
        beq ro_1
        cpx #3
        bne ro_2
ro_1    lda #11
ro_2    sta ro_n+1
        lda cy,x
        ldy di
ro_3    clc
        dey
        bmi ro_4
ro_n    adc #0
        bcc ro_3
ro_4    sta qy
        lda ro_n+1
        cmp #11                     ; (C=1: 11)
        rts
icon    ldx di
        jsr usable
        lda #4
        bcc ic_1
        lda card                    ; one of several: chosen?
        cmp #5
        beq ic_2
        cmp #6
        bne ic_0
ic_2    tax
        lda sfx-5,x
        cmp di
        beq ic_0
        lda #2
        bne ic_1
ic_0    lda #0
ic_1    ora ton
        asl @
        asl @
        asl @
        adc #<MARKAT
        pha
        ldx card
        lda cx,x
        sta qx
        lda #7
        sta bw
        sta bh
        pla
        ldy #>MARKAT
        bcc copy
        iny
        bcs copy
; C=1: item X can be chosen
usable  lda card
        cmp #2
        beq us_l
        cmp #1
        bcs us_x                    ; (C=1)
        lda us_g,x
        beq us_y
        lda msg
        cmp #1
us_x    rts
us_y    sec
        rts
us_l    jsr entry
        lda sdir,y
        cmp #1
        rts
us_g    dta 0,0,1,0,0,1,0,0         ; 1: only in a game

; bw + 1 x bh + 1 dots from Y:A of the sheet to qx, qy
copy    ldx #0
copy_   stx bmode
        sta bsrc
        tya
        clc
        adc #$40
        sta bsrc+1
        mwa #320 bsy
        lda #1
        sta bsx
        bne ba_1
; ... filled with colour X
bar     clc
        txa
        adc #<SOLID
        sta bsrc
        lda #[>SOLID]+$40
        adc #0
        sta bsrc+1
        lda #0
        sta bmode
        sta bsx
        sta bsy
        sta bsy+1
ba_1    lda shhi
        sta bsrc+2
        lda #0                      ; the place: y * 320 + x
        sta bdst
        lda qy
        lsr @
        ror bdst
        lsr @
        ror bdst
        clc
        adc qy
        sta bdst+1
        lda bdst
        clc
        adc qx
        sta bdst
        lda bdst+1
        adc #$40
        sta bdst+1
        lda mvis
        adc #0
        sta bdst+2
        jmp put
mopen   jsr bank0
        jmp newlist
mclose  jsr endlist
        jmp golist

; the words at ptr at qx, qy; gcol = 1: bright
text    ldy #0
tx_1    lda (ptr),y
        beq tx_x
        sty tx_y
        sec
        sbc #32
        tax
        jsr glyph
        ldy tx_y
        iny
        bne tx_1
tx_x    rts
; letter X + 32. See-through: what it has no dots on stays
glyph   lda gl_w,x
        pha
        sta bw
        dec bw
        lda #6
        sta bh
        lda gl_h,x
        tay
        lda gcol
        beq gl_1
        tya
        clc
        adc #>GL_SEL
        tay
        lda #<GL_SEL
gl_1    clc
        adc gl_l,x
        bcc *+3
        iny
        ldx #1
        jsr copy_
        pla
        clc
        adc qx
        sta qx
        rts
; A = how wide the words at ptr are
mwidth  ldy #0
        sty t0
mw_1    lda (ptr),y
        beq mw_x
        stx t0+1
        tax
        lda gl_w-32,x
        ldx t0+1
        clc
        adc t0
        sta t0
        iny
        bne mw_1
mw_x    lda t0
        rts
; qx for them in the middle of X dots from A
centre_ sta qx
        stx ce_w
        jsr mwidth
        sta t0
        lda ce_w
        sec
        sbc t0
        lsr @
        clc
        adc qx
        sta qx
        rts
ce_w    dta 0
string  lda st_l,x
        sta ptr
        lda st_h,x
        sta ptr+1
        rts

; ---- boxes: dbw x dbh -------------------------------------------------------------------------------
dbox    jsr mopen
        mwa #640 bdy                ; every other dot of what is there goes
        lda #75
        sta qx
        lda #49
        sta qy
        lda #50
        jsr db_h
        inc qx
        inc qy
        lda #49
        jsr db_h
        mwa #320 bdy
        lda #160                    ; qx = its place
        sec
        sbc dbw
        lsr @
        clc
        adc #74
        sta dbx
        lda #102
        sec
        sbc dbh
        lsr @
        clc
        adc #48
        sta dby
        ldx #1                      ; the frame, and nothing in it
        ldy #1
        jsr db_f
        ldx #0
        ldy #0
db_f    sty t0
        lda dbx
        sec
        sbc t0
        sta qx
        lda dby
        sec
        sbc t0
        sta qy
        tya
        asl @
        sta t0
        adc dbw
        sta bw
        lda dbh
        adc t0
        sta bh
        jmp bar
db_h    sta bh
        lda #78
        sta bw
        ldx #0
        jsr bar
        sbw lp #10                  ; (the step to the next dot)
        ldy #0
        lda #2
        sta (lp),y
        adw lp #10
        rts

; "Loading", "Saving" (A) and mname
tell    pha
        lda #$27                    ; (in quotes)
        sta qname
        ldx #$FF
tl_r    inx
        lda mname,x
        bne tl_r
        stx tl_n
        sta mname+1,x
        lda #$27
        sta mname,x
        jsr quoted
        jsr mwidth
        sta dbw
        pla
        tax
        pha
        jsr string
        jsr mwidth
        cmp dbw
        bcc *+5
        sta dbw
        lda #6
        clc
        adc dbw
        sta dbw
        lda #16
        sta dbh
        jsr dbox
        pla
        tax
        jsr string
        lda #0
        ldx #2
        jsr dtext
        jsr quoted
        lda #0
        ldx #9
        jsr dtext
        ldx tl_n
        lda #0
        sta mname,x
        jmp mclose
tl_n    dta 0
quoted  mwa #qname ptr
        rts
; the words at ptr in the box, X lines below its top, in colour A
dtext   sta gcol
        txa
        clc
        adc dby
        sta qy
        lda dbx
        ldx dbw
        jsr centre_
        jmp text

; question A (D_...): C=1 if he says yes
confirm sta dno
        tax
        lda #0
        sta dbw
        lda #28                     ; 7 * 4 lines
        sta dbh
        lda d_2,x
        sta dstr+1
        lda d_3,x
        sta dstr+2
        beq co_0
        lda #35
        sta dbh
co_0    lda d_1,x
        sta dstr
        ldy #2
co_1    sty tx_y
        ldx dstr,y
        beq co_2
        jsr string
        jsr mwidth
        cmp dbw
        bcc co_2
        sta dbw
co_2    ldy tx_y
        dey
        bpl co_1
        lda dbw
        clc
        adc #7
        sta dbw
        jsr dbox
        ldx dstr
        jsr string
        lda #1
        ldx #8
        jsr dtext
        lda dbx
        clc
        adc #3
        sta qx
        lda dby
        adc #21
        sta qy
        lda dbw
        sec
        sbc #6
        sta bw
        lda #0
        sta bh
        ldx #1
        jsr bar
        ldx dstr+1
        jsr string
        lda #0
        ldx #23
        jsr dtext
        ldx dstr+2
        beq co_3
        jsr string
        lda #0
        ldx #30
        jsr dtext
co_3    jsr mclose
        jsr release
co_4    jsr getkey
        bcc co_5
        lda STRIG0                  ; fire: yes
        bne co_4
        jsr release
        sec
        rts
co_5    cmp #$2B                    ; Y
        sec
        beq co_6
        clc
co_6    rts
d_1     dta T_NODISK,T_NOWRITE,T_OTHER,T_END,T_QUIT,T_INGAME,T_INGAME,T_LOST,T_WON
d_2     dta T_ANYKEY,T_ANYKEY,T_ANYKEY,T_ENDY,T_QUITY,T_LOADY,T_NEWY,T_PRESS,T_PRESS
d_3     dta 0,0,0,T_BACKOUT,T_BACKOUT,T_BACKOUT,T_BACKOUT,0,0
D_LOST=7
D_WON=8
D_NODISK=0
D_NOWRITE=1
D_OTHER=2
D_END=3
D_QUIT=4
D_LOAD=5
D_NEW=6

; ---- keys, screens ----------------------------------------------------------------------------------
; C=0: a key, A
getkey  lda CH
        cmp #$FF
        beq gk_x
        ldx #$FF
        stx CH
        and #$3F
        clc
gk_x    rts
; fire let go, and no key
release lda STRIG0
        beq release
        lda tcnt                    ; (and a little longer: switches bounce)
        sta twhen
re_1    lda STRIG0
        beq release
        lda tcnt
        sec
        sbc twhen
        cmp #3
        bcc re_1
        lda #$FF
        sta CH
        rts
; the screen A (0, 1) in the next picture
tshow   sta back
        tax
        inx
        stx mvis
        lda #1
        sta pend
        ldy #0
        lda #5
        sta (vbx),y
tsh_1   lda pend
        bne tsh_1
        rts
; picture X of mdir to the hidden screen, or to VRAM A * $10000 + $4000
mpich   lda back
        clc
        adc #1
mpic    pha
        lda #$FF                    ; (PAGEBUF may hold something else)
        sta spg
        sta spg+1
        lda mdir+6,x
        sta soff
        lda mp_n,x
        pha
        lda mdir,x
        ldy mdir+3,x
        sty t0
        ldx t0
        jsr seek
        pla
        tax
        pla
        sta vp+1
        lda #$40
        sta vp
        txa
        jmp bkpages
mp_n    dta 250,250,SHEETPG

msp     dta 0
card    dta 0
item    dta 0
ton     dta 0
tblink  dta 0
tstick  dta 3
twhen   dta 0
twait   dta 0
shhi    dta 0
mvis    dta 0
unsaved dta 0
typing  dta 0
sfx     dta 0                       ; 1: on (mus has to follow)
mus     dta 0
qx      dta 0
qy      dta 0
gcol    dta 0
di      dta 0
dc_i    dta 0
tx_y    dta 0
mn_s    dta 0
dno     dta 0
dstr    dta 0,0,0
dbw     dta 0
dbh     dta 0
dbx     dta 0
dby     dta 0
csel    dta 0,1,0,0,0,0,0,0         ; what is selected on each card
cup     dta $FF,0,0,0,0,4,4,4       ; the card it came from
; N L S C R E P Q; E N H; 1-6, 1-6; S M O; N P; N P; S
tkeys   dta $23,$00,$3E,$12,$28,$2A,$0A,$2F, $2A,$23,$39
        dta $1F,$1E,$1A,$18,$1D,$1B, $1F,$1E,$1A,$18,$1D,$1B, $3E,$25,$08, $23,$0A, $23,$0A, $3E
tkeys_n=*-tkeys
tkitem  dta 0,1,2,3,4,5,6,7, 8,9,10, 16,17,18,19,20,21, 24,25,26,27,28,29, 32,33,34, 40,41, 48,49, 56      ; card * 8 + item
        icl '../build/menutab.inc'
        icl 'paddle.inc'
        icl 'save.inc'
        .endl
