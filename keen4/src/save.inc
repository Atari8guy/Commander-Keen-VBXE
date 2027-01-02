; ===========================================================================
;  save.inc - a part of menu.inc: games saved on the disk in drive 1
;
;  A disk for them has 'K4SV' in its directory: page 0 (sector 4) of KEEN4-SAVE.ATR, or a page
;  behind the game on KEEN4.ATR, which its page 0 tells. Without these letters nothing is written.
;  Directory: +8 six entries of 40 bytes: +0 pages in use, 0: none; +1 level, +2 sum of its bytes,
;  +4 number of the program's build, +6 name. Then SLOTPG pages for each.
;
;  Saved: memory (sttab) and the three maps, 256 bytes at a time. 0-127: n + 1 bytes are 0, or in
;  a map like they were at the start of the level; 128-255: n - 127 bytes follow.
;  To load one, its level is loaded as usual, then restore puts this over it.
; ===========================================================================

; what has to be kept: address, bytes
sttab   dta a(posx),a($100-posx), a(tlast),a(1)
        dta a(mapx),a(dark+1-mapx), a(steps),a(shtw+1-steps)
        dta a(act),a(ttime+1-act), a(at_t),a(3), a(walked),a(1)
        dta a(spn),a(diffic+1-spn), a(gems),a(shots+1-gems), a(moon),a(1), a(bubt),a(rnd-bubt)
        dta a(tim_cur),a(192), a(INF),a(640), a(OBJ),a(42*NUMOBJ), a(OBJ2),a(11*NUMOBJ)
        dta a(0),a(0)

; the directory to sdir: Z=1 if it is one
diropen jsr bank0
        mwa #0 mpg
        jsr dirread
        bne do_x
        jsr dirsig
        beq do_c
        ldx #3                      ; or the game's own disk?
do_1    lda PAGEBUF,x
        cmp TOC,x
        bne do_x
        dex
        bpl do_1
        lda PAGEBUF+TOCSAVE+2
        sta mpg
        lda PAGEBUF+TOCSAVE+3
        sta mpg+1
        jsr dirread
        bne do_x
        jsr dirsig
        bne do_x
do_c    mwa mpg base
        ldx #0
do_2    lda PAGEBUF,x
        sta sdir,x
        inx
        bne do_2
do_x    rts
dirsig  ldx #3
ds_4    lda PAGEBUF,x
        cmp d_sig,x
        bne ds_5
        dex
        bpl ds_4
        lda #0
ds_5    rts
d_sig   dta c'K4SV'
dirread lda #$52
        bne dio
; write it again. Z=1: done
dirwrit ldx #0
dw_1    lda sdir,x
        sta PAGEBUF,x
        inx
        bne dw_1
        mwa base mpg
        lda #$57
; PAGEBUF and page mpg of the disk: read (A = $52), write ($57). Z=1: done
dio     sta dcmd
        lda #2
        sta dtry
di_a    jsr sndoff
        mwa #256 DSCTLN
        lda #$31
        sta DDEVIC
        lda #1
        sta DUNIT
        lda dcmd
        sta DCOMND
        mwa #PAGEBUF DBUFLO
        lda mpg
        clc
        adc #DISK_FIRST
        sta DAUX1
        lda mpg+1
        adc #0
        sta DAUX2
        jsr DSKINV
        bpl di_b
        dec dtry
        bne di_a
        lda #1
        rts
di_b    lda #0
        rts

; the first page of slot X: mpg
firstpg mwa base mpg
        inw mpg
sp_1    dex
        bmi sp_x
        adw mpg #SLOTPG
        jmp sp_1
sp_x    rts

; ---- save in slot item under the name mname: 0, 1 not the right disk, 2 can't be written ---------------
writeit jsr diropen                 ; (it may be another disk now)
        beq wi_1
        lda #1
        rts
wi_1    ldx item
        jsr entry
        sty ent
        lda #0                      ; until all is there, there is nothing
        sta sdir,y
        sta werr
        sta npg
        sta soff
        sta sum
        sta sum+1
        sta sti
        sta stn
        sta stn+1
        sta stend
        jsr dirwrit
        bne wi_e
        ldx item
        jsr firstpg
wi_2    jsr stpage
        jsr zeros
        jsr pack
        lda stend
        beq wi_2
        jsr mapsin
wi_3    jsr bn.mapget
        jsr mapref
        jsr pack
        jsr mapnext
        bcc wi_3
        jsr wrsec                   ; the last one
        jsr bank0                   ; (for sdir)
        lda werr
        bne wi_e
        ldy ent
        lda level
        sta sdir+1,y
        lda sum
        sta sdir+2,y
        lda sum+1
        sta sdir+3,y
        lda TOC+TOCSAVE
        sta sdir+4,y
        lda TOC+TOCSAVE+1
        sta sdir+5,y
        ldx #0
wi_4    lda mname,x
        sta sdir+6,y
        beq wi_5
        iny
        inx
        bne wi_4
wi_5    ldy ent
        lda npg
        sta sdir,y
        jsr dirwrit
        beq wi_x
wi_e    lda #2
wi_x    ldx #$FF                    ; (PAGEBUF: not from the storage image)
        stx spg
        stx spg+1
        cmp #0
        rts

; ---- the level has been loaded: everything as it was --------------------------------------------------------
restore lda #0
        sta lslot
        sta soff
        sta sum
        sta sum+1
        sta sti
        sta stn
        sta stn+1
        sta stend
        lda goto_lv
        sta item
rs_1    jsr diropen                 ; (without the disk there is no way on: until it reads)
        bne rs_1
        ldx item
        jsr entry
        sty ent
        ldx item
        jsr firstpg
        lda sdev
        sta osdev
        lda #0
        sta sdev
        mwa mpg spg
        jsr rdpage
rs_2    jsr zeros
        jsr unpack
        jsr stback
        lda stend
        beq rs_2
        jsr mapsin
rs_3    jsr mapref
        jsr unpack
        jsr bn.mapput
        jsr mapnext
        bcc rs_3
        lda osdev
        sta sdev
        lda tlast                   ; the clock goes on from there
        sta tcnt
        lda #$FF                    ; draw everything
        sta orgx
        sta orgy
        lda #0
        sta nch
        sta msgr
        jsr bank0
        ldy ent                     ; damaged? then that was the last life
        lda sum
        cmp sdir+2,y
        bne rs_e
        lda sum+1
        cmp sdir+3,y
        beq rs_x
rs_e    lda #0                      ; (and no high score)
        sta score
        sta score+1
        sta score+2
        sta lives
        lda #1
        sta dead
rs_x    rts

; ---- the next 256 bytes of sttab's memory to mbuf, and back; stend = 1: that were the last ones
stpage  ldy #0
sg_1    sty sty_
        jsr stnext
        ldy #0
        tya
        bcs sg_2
        lda (ptr),y
sg_2    ldy sty_
        sta mbuf,y
        iny
        bne sg_1
        rts
stback  ldy #0
sg_3    sty sty_
        jsr stnext
        bcs sg_x
        ldy sty_
        lda mbuf,y
        ldy #0
        sta (ptr),y
        ldy sty_
        iny
        bne sg_3
sg_x    rts
; ptr = the next byte; C=1: there is none
stnext  lda stn
        ora stn+1
        bne sn_a
        ldx sti
        lda sttab+2,x
        sta stn
        ora sttab+3,x
        beq sn_e
        lda sttab+3,x
        sta stn+1
        lda sttab,x
        sta ptr
        lda sttab+1,x
        sta ptr+1
        txa
        clc
        adc #4
        sta sti
        bne sn_b
sn_a    inw ptr
sn_b    dew stn
        clc
        rts
sn_e    lda #1
        sta stend
        sec
        rts

; the maps, page by page: bn.mpq = bank, page; vp = the page as it was
mapsin  lda #4
        sta bn.mpq
        mwa #MAPPG mvp
mi_0    lda #$40
        sta bn.mpq+1
        lda HDR+9
        sta mcnt
        rts
mapnext inw mvp
        inc bn.mpq+1
        dec mcnt
        bne mx_c
        lda bn.mpq
        clc
        adc #4
        sta bn.mpq
        cmp #16
        bcs mx_x
        jsr mi_0
mx_c    clc
mx_x    rts
mapref  mwa mvp vp                  ; (in the window where it is)
        jsr vwin
        lda dst+1
        bne setref
zeros   jsr bank0
        ldy #0
        tya
ze_1    sta ZPAGE,y
        iny
        bne ze_1
        lda #>ZPAGE
setref  sta mref1+2
        sta mref2+2
        sta mref3+2
        sta mref4+2
        rts

; ---- mbuf, compared with mref, to the disk -------------------------------------------------------------
pack    ldx #0
pa_1    ldy #$FF                    ; alike: Y + 1
pa_2    lda mbuf,x
mref1   cmp ZPAGE,x
        bne pa_3
        iny
        inx
        beq pa_e
        cpy #127
        bne pa_2
pa_e    tya
        jsr putb
        cpx #0
        bne pa_1
        rts
pa_3    tya
        bmi pa_4
        jsr putb
pa_4    stx pa_s                    ; different, or one alike between two that are not
pa_5    inx
        beq pa_7
        txa
        sec
        sbc pa_s
        cmp #127
        bcs pa_7
        lda mbuf,x
mref2   cmp ZPAGE,x
        bne pa_5
        inx
        beq pa_6
        lda mbuf,x
mref3   cmp ZPAGE,x
        bne pa_5
pa_6    dex
pa_7    stx pa_x
        txa
        sec
        sbc pa_s
        clc
        adc #127
        jsr putb
        ldy pa_s
pa_8    lda mbuf,y
        jsr putb
        iny
        cpy pa_x
        bne pa_8
        ldx pa_x
        bne pa_1
        rts
; one byte. X, Y stay
putb    stx pb_x
        ldx soff
        sta PAGEBUF,x
        jsr addsum
        inc soff
        bne pb_1
        sty pb_y
        jsr wrsec
        ldy pb_y
pb_1    ldx pb_x
        rts
addsum  clc
        adc sum
        sta sum
        bcc *+5
        inc sum+1
        rts
wrsec   lda werr
        bne ws_x
        inc npg
        lda npg
        cmp #SLOTPG+1
        bcs ws_e
        lda #$57
        jsr dio
        bne ws_e
        inw mpg
        rts
ws_e    inc werr
ws_x    rts

; ---- mbuf from the disk and mref -------------------------------------------------------------------------
unpack  ldx #0
        stx pa_x
un_1
mref4   lda ZPAGE,x
        sta mbuf,x
        inx
        bne un_1
un_2    jsr getc
        bmi un_3
        sec
        adc pa_x
        sta pa_x
        bne un_2
        rts
un_3    sec
        sbc #127
        sta pa_s
un_4    jsr getc
        ldx pa_x
        sta mbuf,x
        inc pa_x
        dec pa_s
        bne un_4
        lda pa_x
        bne un_2
        rts
getc    jsr getb
        pha
        jsr addsum
        pla
        rts

mpg     dta a(0)
base    dta a(0)
dcmd    dta 0
dtry    dta 0
ent     dta 0
werr    dta 0
npg     dta 0
sum     dta a(0)
sti     dta 0
stn     dta a(0)
stend   dta 0
sty_    dta 0
mvp     dta a(0)
mcnt    dta 0
osdev   dta 0
pa_s    dta 0
pa_x    dta 0
pb_x    dta 0
pb_y    dta 0
lbl_end                             ; what follows is not in the storage image
qname   .ds 1
mname=qname+1
sdir=WIN+$100                       ; (VRAM, before the blitter list; bank 0 is in the window)
ZPAGE=WIN+$200                      ; (256 zeros)
        .if qname+36 > LVT+MENUPG*256
        .error 'menu.inc is too long'
        .endif
