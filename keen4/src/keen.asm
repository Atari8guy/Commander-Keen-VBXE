; ===========================================================================
;  keen.asm - Commander Keen 4 VBXE, main program: $0900, loaded by boot.asm
;  (A = 0) or cart.asm (A = 1). Needs VBXE (FX) and 128K.
;
;  Memory: $0600 page buffer, $0700 table of contents, $0900 program, from LVT to
;  $6FFF, at $8900-$8FFF, $0800, $A000 and $BF00 what each level brings: tables of the
;  sprites and actions, its creatures' code; $0340 sound; $7000-$7FFF objects; over $4000-$7FFF the
;  130XE banks (1 background map, 2 foreground map, 3 their bits 8): what reads
;  them has to be below $4000; $8000-$88FF animated tiles, $9000-$9FFF VBXE
;  window (4K), $A100 map places (the copy in use), $A500 as they were, $A900-$B5FF
;  level header, $B600 row tables, $BA00 one more table of the sprites, $BAE0 more of objects.
;
;  VRAM: $00000 XDL, $00100 and $00200 pages of save.inc, $00400 blitter list, $01000 the tiles as a ring of 21 x 14
;  (tile x,y at x mod 21, y mod 14), $14000 and $24000 the two screens (320 x
;  200), $34000 the level's tiles and sprites, then the level's map as it was and
;  up to $7FFFF the sprites of all levels.
;
;  Each picture: new tiles into the ring, the ring to the hidden screen, the
;  sprites, the foreground tiles that cover them; the VBI then shows it.
;
;  Game rules: Omnispeak (David Gow and others, GPL v2 or later), which follows
;  the original programs. Copyright (C) 2012 David Gow, (C) 2017-2021 Omnispeak authors;
;  rewritten for the 6502 in 2026-2027. No warranty; see ../COPYING. Positions are in 1/16 pixels: the high byte is the tile.
; ===========================================================================
SDMCTL=$022F
ATRACT=$4D
STICK0=$0278
STRIG0=$0284
CH=$02FC
HELPFG=$02DC                ; the HELP key has been pressed
SKSTAT=$D20F
KBCODE=$D209
PAL=$D014
PORTB=$D301
SETVBV=$E45C
SYSVBV=$E45F
XITVBV=$E462
TRIG3=$D013
GINTLK=$03FA
DSKINV=$E453
DSCTLN=$02D5
KEYDEF=$79                  ; (the OS: letters of the keys)
DDEVIC=$0300
DUNIT=$0301
DCOMND=$0302
DBUFLO=$0304
DBUFHI=$0305
DAUX1=$030A
DAUX2=$030B
DISK_FIRST=4                ; storage page 0 = sector 4
COLOR4=$02C8
COLOR2=$02C6

PAGEBUF=$0600
TOC=$0700
WIN=$9000
LOADER=$0400                ; (= CVMARK)
TILEBUF=$BB00               ; a tile, unpacked (while loading)
TILETAB=$7000               ; (while loading)
TAB8=$8900
HDR=$A900                   ; (so that P_TOP is at an even page)
P_TOP=HDR+$100              ; foreground properties, 512 bytes each
P_RIGHT=P_TOP+$200
P_BOT=P_TOP+$400
P_LEFT=P_TOP+$600
P_MISC=P_TOP+$800
P_OPQ=P_TOP+$A00
ROWLO=$B600
ROWHI=$B700
MOD21=$B800
MOD14=$B900
VLIST=$00400
LISTW=WIN+VLIST
LISTMAX=140
RING=$01000
SCR_A=$14000
SCR_B=$24000
TILEPG=$340                 ; VRAM page of the first tile
MAPPG=[VR_SPR>>8]-$C0       ; ... of the map as it was
RINGW=336

        org $80
vbx     .ds 2
curbank .ds 1
csrc    .ds 2               ; cartridge page
soff    .ds 1               ; next byte of PAGEBUF
vp      .ds 2               ; VRAM page for vwin
dst     .ds 2
ptr     .ds 2
lp      .ds 2               ; next entry of the blitter list
nlist   .ds 1
spg     .ds 2
cnt     .ds 2
t0      .ds 2
t1      .ds 2
t2      .ds 2
pend    .ds 1
tcnt    .ds 1               ; 70 Hz clock: whole tics, 1/256
tfrac   .ds 1
tlast   .ds 1               ; ... at the last update (its bit 0 matters)
tt      .ds 1               ; tics of this update
fgbase  .ds 2
; blitter entry being made
bsrc    .ds 3
bsy     .ds 2
bsx     .ds 1
bdst    .ds 3
bdy     .ds 2
bw      .ds 2
bh      .ds 1
bmode   .ds 1
; foreground tile last looked up: properties at (ptop),y ...
ptop    .ds 2
pright  .ds 2
pbot    .ds 2
pleft   .ds 2
pmisc   .ds 2
popq    .ds 2
; Keen
posx    .ds 2
posy    .ds 2
x1      .ds 2
x2      .ds 2
xm      .ds 2
y1      .ds 2
y2      .ds 2
ox1     .ds 2
ox2     .ds 2
oxm     .ds 2
oy1     .ds 2
oy2     .ds 2
dxm     .ds 2
dy1     .ds 2
dy2     .ds 2
nx      .ds 2               ; ck_nextX, ck_nextY
ny      .ds 2
        .if * > $100
        .error 'zero page full'
        .endif

; ---- signed compare: N=1 if :1 < :2 (words) ------------------------------
.macro SCMP
        lda :1
        cmp :2
        lda :1+1
        sbc :2+1
        bvc *+4
        eor #$80
.endm
; ---- :1 (word) += the signed byte in A -----------------------------------
.macro ADDS
        ldx #0
        cmp #$80
        bcc *+3
        dex
        clc
        adc :1
        sta :1
        txa
        adc :1+1
        sta :1+1
.endm
.macro NEGW
        sec
        lda #0
        sbc :1
        sta :1
        lda #0
        sbc :1+1
        sta :1+1
.endm

        org $0900
        jmp init
start   jsr titles
        jsr load_level

; ===========================================================================
main    lda fixt                    ; (tests: a fixed number of tics)
        bne mn_1
mn_w    lda tcnt                    ; at least 2 tics, 5 at most, like the original
        sec
        sbc tlast
        cmp #2
        bcc mn_w
        cmp #6
        bcc mn_1
        lda tcnt
        sec
        sbc #5
        sta tlast
        lda #5
mn_1    sta tt
        clc
        adc tlast
        sta tlast
step    jsr input
        lda safe
        sec
        sbc tt
        bcs mn_5
        lda #0
mn_5    sta safe
        lda polew
        clc
        adc tt
        bcc mn_6
        lda #$FF
mn_6    sta polew
        jsr run_action
        jsr objects
        jsr bubbles
        ldx plat
        beq *+5
        jsr ride
        jsr collide
        jsr special
        ldx HDR+1                   ; at the bottom of the map
        dex
        dex
        cpx y2+1
        bcs mn_7
        inc dead
        bne mn_2
mn_7    lda vis
        beq mn_2
        lda #0
        sta vis
        ldx act
        ldy a_draw,x
        lda JT_DRAW,y
        sta jd+1
        lda JT_DRAW+1,y
        sta jd+2
jd      jsr $FFFF
mn_2    jsr objdraw
        jsr camera
stepend inc steps
        lda dark
        beq *+5
        dec dark
        lda msgq
        beq *+5
        jsr message
        lda leave
        beq mn_3
        jsr next_level
        jmp main
mn_3    lda dead
        beq mn_4
        dec lives
        bpl mn_8
        lda #M_OVER                 ; the last one: a new game
        jsr message
mn_t    jsr titles
        jsr load_level
        jmp main
mn_8    lda level
        beq mn_9                    ; (not on the map)
        lda #M_AGAIN
        jsr message
        beq mn_9
        lda #0                      ; he would rather go to the map
        sta level
mn_l    jsr load_level
        jmp main
mn_9    jsr start_level
mn_4    lda HELPFG
        beq mn_k
        lda #0
        sta HELPFG
        lda #M_HELP
        bne mn_m
mn_k    lda dark                    ; (no picture yet)
        bne mn_r
        lda CH                      ; Return: the status window; P: pause; Esc: the menu
        ldx #M_STATUS
        cmp #$0C
        beq mn_s
        inx
        cmp #$0A
        beq mn_s
        cmp #$1C
        bne mn_h
        lda #M_MENU
mn_m    jsr message
        bmi mn_t                    ; (the title; another level)
        bne mn_l
        jsr mulevel
        jmp mn_h
mn_s    txa
        jsr message
mn_h
        .ifdef TESTKEYS
        jsr keys
        .endif
mn_r    jsr render
        jmp main

; leave = 1: a level is done, or one is entered from the map (goto_lv); 2: done, and the foot waits
next_level
        ldx #0
        stx leave
        ldy level
        beq nl_2
        cpy #18                     ; (the last one never gets a flag)
        bcs nl_3
        sty last
        lsr @
        bcs nl_4
        inc foot
nl_4    lda #1
        sta done,y
nl_3    stx level                   ; to the map
        SND LVLDONE
        jmp load_level
nl_2    stx last
        lda goto_lv
        sta level
        jmp load_level
mapx    dta a(0)                    ; where Keen is on the map (0: not been there), or went into a level
mapy    dta a(0)
last    dta 0                       ; the level he comes from, if it is done
foot    dta 0                       ; 1: and the foot takes him over the map
goto_lv dta 0
done    :19 dta 0                   ; levels with a flag
lslot   dta 0
mir     dta 0                       ; map.inc: column of the picture that is there now
mix     dta 0
miy     dta 0
dark    dta 0                       ; updates until the picture is there

        .ifdef TESTKEYS             ; developer keys
keys    lda CH
        cmp #$FF
        beq ky_x
        ldx #$FF
        stx CH
        cmp #$23                    ; N, B: next level, one back (0 is the map)
        beq nl_0
        cmp #$15
        bne ky_1
        dec level
        bpl nl_1
        ldx TOC+7
        dex
        stx level
        jmp load_level
ky_1    cmp #$28                    ; R: again
        bne ky_x
        jmp start_level
ky_x    rts
nl_0    inc level
        lda level
        cmp TOC+7
        bcc nl_1
        lda #0
        sta level
nl_1    jmp load_level
        .endif

input   lda #0
        sta xdir
        sta ydir
        lda STICK0
        lsr @
        bcs in_1
        dec ydir
in_1    lsr @
        bcs in_2
        ldx #1
        stx ydir
in_2    ldy ydir
        bmi in_8
        ldy #0
        sty slid
in_8    lsr @
        bcs in_3
        dec xdir
in_3    lsr @
        bcs in_4
        ldx #1
        stx xdir
in_4    lda STRIG0
        eor #1
        sta jmpp
        ldx #0                      ; the space bar held: pogo
        lda SKSTAT
        and #4
        bne in_6
        lda KBCODE
        and #$3F
        cmp #$21
        bne in_6
        inx
in_6    lda #0                      ; CK_HandleInput, "two-button firing"
        cpx #0
        beq in_5
        ldy jmpp                    ; both: shoot
        beq in_5
        sta jmpp
        sta jmpw
        sta pogp
        sta pogw
        sty shtp
        rts
in_5    sta shtp
        sta shtw
        ldy jmpp
        bne in_7
        sta jmpw
in_7    cpx #0
        beq in_9
        lda pogt                    ; pogo waits a little: fire may follow
        cmp #9
        bcs in_10
        adc tt
        sta pogt
        rts
in_9    ldy pogt
        sta pogt
        bne in_10                   ; let go at once: pogo now
        sta pogp
        sta pogw
        rts
in_10   lda #1
        sta pogp
        rts

; ===========================================================================
;  immediate VBI: the 70 Hz clock; shows the new picture once it is drawn
; ===========================================================================
vbi     cld                         ; (points are counted in decimal)
        lda #0
        sta ATRACT
        clc
        lda tfrac
        adc ticadd
        sta tfrac
        lda tcnt
        adc ticadd+1
        tax
        sec
        sbc tcnt                    ; (tics since the last one: for the music)
        sta vt
        stx tcnt
        lda pend
        beq vb_x
        ldy #$13
        lda (vbx),y
        bne vb_x
        ldy #$1F
        lda #$80
        sta (vbx),y
        ldx back
        lda scr_mid,x
        sta WIN+xdl_ov+1
        lda scr_hi,x
        sta WIN+xdl_ov+2
        lda curbank
        sta (vbx),y
        txa
        eor #1
        sta back
        lda #0
        sta pend
vb_x    jsr sndvbi
        lda bypass                  ; not through the OS while the cartridge is on
        bne vb_c
        jmp SYSVBV
vb_c    jmp XITVBV

; ---- VRAM page vp in the window: dst ----------------------------------------
vwin    lda vp+1
        sta t0
        lda vp
        lsr t0
        ror @
        lsr t0
        ror @
        lsr t0
        ror @
        lsr t0
        ror @
        ora #$80
        sta curbank
        ldy #$1F
        sta (vbx),y
        lda vp
        and #15
        ora #>WIN
        sta dst+1
        lda #0
        sta dst
        rts
bank0   lda #$80
        sta curbank
        ldy #$1F
        sta (vbx),y
        rts

; cnt pages from storage page spg to VRAM page vp
tovram  jsr rdpage
        jsr pgout
        inw spg
        dew cnt
        lda cnt
        ora cnt+1
        bne tovram
        rts
pgout   jsr vwin                    ; PAGEBUF -> VRAM page vp, vp + 1
        ldy #0
po_1    lda PAGEBUF,y
        sta (dst),y
        iny
        bne po_1
        inw vp
        rts

; ===========================================================================
;  level: header, maps, tiles; then Keen at his start
; ===========================================================================
load_level
        lda pend                    ; its code (loader.inc) is kept in VRAM, and runs at CVMARK
        bne load_level
        mwa #MSGVP+MSGPG-2 vp
        jsr vwin
        ldy #0
lo_1    lda (dst),y
        sta LOADER,y
        iny
        bne lo_1
        inc dst+1
lo_2    lda (dst),y
        sta LOADER+$100,y
        iny
        bne lo_2
        jsr bank0
        jmp LOADER

; ---- message A (M_..., message.inc) in a window over the picture; the answer: A, msgr ------------
message sta msg
ms_w    lda pend
        bne ms_w
        jsr swap
        jsr LVT
        jsr swap
        lda #0
        sta msgq
        lda msgr
        rts
msg     dta 0
msgq    dta 0                       ; a message for the end of this update
msgr    dta 0
demo    dta 0                       ; 1-: a recording is played (demo.inc)
dseq    dta 0                       ; how far the title's round is
; the message code <-> what is at LVT
swap    mwa #MSGVP vp
        lda #>LVT
        sta ex_a+2
        sta ex_b+2
        ldx #MSGPG
ex_0    txa
        pha
        jsr vwin
        ldy #0
ex_l    lda (dst),y
        tax
ex_a    lda LVT,y
        sta (dst),y
        txa
ex_b    sta LVT,y
        iny
        bne ex_l
        inc ex_a+2
        inc ex_b+2
        inw vp
        pla
        tax
        dex
        bne ex_0
        jmp bank0
; while a level is loaded: the next number in the window
cdown   lda cdn
        beq ct_x
        dec cdn
        ldy #$10
        ldx #0
ct_1    lda cda,x
        sta (vbx),y
        iny
        inx
        cpx #3
        bne ct_1
        lda #1
        sta (vbx),y
        lda cda
        clc
        adc #21
        sta cda
ct_x    rts
cdn     dta 0                       ; how many are left
cda     dta 0,0,0                   ; the blitter list that shows it

; ---- the title screen and the menu, until a game starts (menu.inc, at LVT) ------
titles  lda pend
        bne titles
        sta msg
        jsr muoff
        jsr sndwait
        ldy #0                      ; the picture off while loading
        tya
        sta (vbx),y
        lda #$FF                    ; (PAGEBUF holds something else)
        sta spg
        sta spg+1
        lda #0
        sta soff
        lda TOC+12
        ldx TOC+13
        jsr seek
        lda pbmain
        sta rdbank
        lda TOC+14
        ldx #>LVT
        jsr unlz
        jmp LVT

; A pages to VRAM page vp through bank rdbank, packed in parts of 64
bkpages beq bp_x
        pha
        cmp #64
        bcc bp_1
        lda #64
bp_1    sta rdb
        jsr bkload
        pla
        sec
        sbc rdb
        jmp bkpages
bp_x    rts

; A pages to $4000 in bank rdbank, and from there to VRAM page vp
bkload  pha
        ldx #$40
        jsr unlz
        lda #$40
        sta bk_2+2
        pla
        sta cnt
bk_1    jsr vwin
        lda rdbank
        sta PORTB
        ldy #0
bk_2    lda $4000,y
        sta (dst),y
        iny
        bne bk_2
        lda pbmain
        sta PORTB
        inc bk_2+2
        inw vp
        dec cnt
        bne bk_1
        rts

start_level
        jsr mapback
sl_0    jsr aninit
        lda #0
        sta tt
        sta dead
        sta leave
        sta jmpt
        sta user1
        sta user1+1
        sta user2
        sta still
        sta o_free
        sta eaten
        sta box
        ldx #2
        stx dark
        sta safe
        sta slid
        sta polew
        sta nch
        sta cur
        ldx #3
sl_4    sta gems,x
        dex
        bpl sl_4
        sta walked
        sta atimer
        sta velx
        sta vely
        sta bubt
        sta nbub
        sta posx
        sta topti
        sta botti
        sta deltay
        sta deltay+1
        sta wait
        sta plat
        lda HDR+6
        sta posx+1
        lda HDR+8
        sta dir
        sec                         ; y * 256 - 241
        lda #0
        sbc #241
        sta posy
        lda HDR+7
        sbc #0
        sta posy+1
        lda #0
        sta jmpw
        sta pogw
        sta pogp
        sta pogt
        sta shtp
        sta shtw
        lda #1
        sta diry
        sta zlay
        sta clipd
        lda HDR+26                  ; in the water: no feet, another start
        beq sl_2
        cmp #2
        bne sl_5
        jsr LVCODE+8                ; the map
        jmp sl_3
sl_5    lda #0
        sta posy
        lda HDR+7
        sta posy+1
        inc clipd                   ; (2)
        lda #A_SWIM0
        sta act
        jsr setchunk
        jsr nextzero
        jsr phys
        jmp sl_3
sl_2    lda #A_STAND                ; CK_SetAction: once without, once with walls
        sta act
        jsr setchunk
        jsr nextzero
        dec clipd
        jsr phys
        inc clipd
        jsr phys
sl_3    ; scroll limits: the border is two tiles wide
        lda HDR
        sec
        sbc #22
        sta maxx
        lda HDR+1
        sec
        sbc #15
        sta maxy
        jsr centre
        jsr spawn
        lda #$FF                    ; draw everything
        sta orgx
        sta orgy
        lda tcnt
        sta tlast
        lda fixt                    ; (tests: the original's clock starts at 3)
        beq sl_1
        lda #3
        sta tlast
sl_1    lda lslot                   ; a saved game: at the end of the first update, and nothing until then
        sta msgq
        bne *+5
        jsr render
        jsr sndwait
        jsr mulevel
        lda #0
        sta steps
        rts

; ===========================================================================
;  foreground tile at column X, row Y: its number's low byte in Y, the
;  property pointers set. A and X change.
; ===========================================================================
fgat    lda ROWLO,y
        sta ptr
        lda ROWHI,y
        sta ptr+1
        stx t0
        ldy t0
        lda pbbank
        ora #12
        sta PORTB
        lda (ptr),y
        and #2
        lsr @
        tax
        lda pbbank
        ora #8
        sta PORTB
        lda (ptr),y
        tay
        lda pbmain
        sta PORTB
        txa
        ora #>P_TOP
        sta ptop+1
        clc
        adc #2
        sta pright+1
        adc #2
        sta pbot+1
        adc #2
        sta pleft+1
        adc #2
        sta pmisc+1
        adc #2
        sta popq+1
        rts

; after it: A = the timer of the animated tile there, or 0
fgtim   ldy t0
        lda pbbank
        ora #12
        sta PORTB
        lda (ptr),y
        tax
        lda pbmain
        sta PORTB
        txa
        lsr @
        lsr @
        rts

        icl 'storage.inc'
        icl 'unlz.inc'
        icl 'draw.inc'
        icl 'anim.inc'

scr_mid dta >SCR_A,>SCR_B
scr_hi  dta ^SCR_A,^SCR_B
ticadd  dta a(0)
pbmain  dta 0
pbbank  dta 0
rdbank  dta 0
rdb     dta 0
back    dta 1
fixt    dta 0
steps   dta 0
level   dta 0
leave   dta 0
dead    dta 0
xdir    dta 0
ydir    dta 0
jmpp    dta 0
jmpw    dta 0
pogp    dta 0
pogw    dta 0
pogt    dta 0                       ; tics the pogo button has been held
shtp    dta 0                       ; shoot: pressed, still pressed
shtw    dta 0
        icl 'sound.inc'
        .if * > $4000
        .error 'code for the banks runs into them'
        .endif
        icl 'keenlogic.inc'
        icl 'objects.inc'
        icl 'scorebox.inc'
        icl 'swim.inc'
        icl '../build/sprites.inc'
        icl '../build/tables.inc'
prog_end
LVT=[prog_end+256]&$FF00            ; (always a gap: menu.inc is a part of its own)
        org LVT+MSGPG*256           ; only at the start; the levels' code comes here
        icl 'init.inc'
        icl 'story.inc'
        org LVT
        icl 'menu.inc'
        org LVT
        icl 'message.inc'
        org LOADER
        icl 'loader.inc'
        icl 'demo.inc'
        icl '../build/levels.inc'
