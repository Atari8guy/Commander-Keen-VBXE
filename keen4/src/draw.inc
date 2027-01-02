; ===========================================================================
;  draw.inc - one picture
; ===========================================================================
orgx    dta 0                       ; tile at the ring's view (255: nothing yet)
orgy    dta 0
dcx     dta 0
dcy     dta 0
dn      dta 0
drow    dta 0
spx     dta a(0)                    ; clipped blit: place, size, source
spy     dta a(0)
spw     dta 0
sph     dta 0
spst    dta 0
spfl    dta 0
spa     dta 0,0,0
rx      dta a(0)
ry      dta 0
wa      dta a(0)
ha      dta 0
bb      dta 0,0,0,0                 ; cells under the sprite

render  lda pend                    ; the last picture isn't shown yet
        bne render
        jsr digits
        jsr bank0
        jsr newlist
        ; ---- new tiles in the ring
        lda scrx+1
        sec
        sbc orgx
        tax
        inx
        cpx #3
        bcs rd_all
        lda scry+1
        sec
        sbc orgy
        tay
        iny
        cpy #3
        bcs rd_all
        txa
        pha
        jsr anleave
        pla
        tax
        cpx #1
        beq rd_1
        lda scrx+1                  ; a column
        cpx #2
        bne rd_2
        adc #19                     ; (C=1: + 20)
rd_2    sta dcx
        lda scry+1
        sta dcy
        lda #14
        sta dn
rd_3    jsr cell
        inc dcy
        dec dn
        bne rd_3
        lda dcx
        sta colx
rd_1    lda scry+1
        sec
        sbc orgy
        beq rd_done
        bmi rd_4
        lda scry+1                  ; a row
        clc
        adc #13
        bne rd_5
rd_4    lda scry+1
rd_5    sta dcy
        jsr cellrow
        jmp rd_done
rd_all  lda #0
        sta noa
        lda scry+1
        sta dcy
        lda #14
        sta drow
rd_6    jsr cellrow
        inc dcy
        dec drow
        bne rd_6
rd_done lda scrx+1
        sta orgx
        lda scry+1
        sta orgy
        lda #$FF
        sta colx
        jsr changed
        jsr animate
        jsr flush                   ; (the copy below reads the ring: list order does it)
        jsr copyring
        jsr sprites
        jsr bubdraw
sbx     jsr scorebox
        ; ---- show it
        jsr endlist
        jsr golist
        lda #1
        sta pend
        ldy #0                      ; (after loading the display is off)
        lda #5
        sta (vbx),y
        rts

cellrow lda scrx+1
        sta dcx
        lda #21
        sta dn
cr_1    jsr cell
        inc dcx
        dec dn
        bne cr_1
        rts

; tile dcx, dcy of both planes into the ring
cell    ldx dcy
        lda ROWLO,x
        sta ptr
        lda ROWHI,x
        sta ptr+1
        ldy dcx
        lda pbbank
        ora #12
        sta PORTB
        lda (ptr),y
        sta t1
        lda pbbank
        ora #4
        sta PORTB
        lda (ptr),y
        sta t2
        lda pbbank
        ora #8
        sta PORTB
        lda (ptr),y
        sta t2+1
        lda pbmain
        sta PORTB
        ldx MOD21,y                 ; $1000 + row * $1500 + column * 16
        ldy dcy
        lda MOD14,y
        tay
        lda col16l,x
        sta bdst
        lda ringm,y
        clc
        adc col16h,x
        sta bdst+1
        lda ringh,y
        adc #0
        sta bdst+2
        lda t1                      ; foreground that hides everything?
        and #2
        lsr @
        ora #>P_OPQ
        sta popq+1
        lda t1
        cmp #4
        bcc cl_1
        jsr anenter
cl_1    ldy t2+1
        lda (popq),y
        lsr @
        bcs cl_f
        lda t2
        clc
        adc #<TILEPG
        sta bsrc+1
        lda t1
        and #1
        adc #>TILEPG
        sta bsrc+2
        lda #0
        jsr puttile
        lda t2+1
        bne cl_f
        lda t1
        and #2
        beq cl_x
cl_f    lda t1
        and #2
        lsr @
        sta bsrc+2
        lda t2+1
        clc
        adc fgbase
        sta bsrc+1
        lda bsrc+2
        adc fgbase+1
        sta bsrc+2
        lda #1
puttile sta bmode
        mwa #16 bsy
        mwa #15 bw
        lda #15
        sta bh
        mwa #RINGW bdy
        lda #0
        sta bsrc
        lda #1
        sta bsx
        jmp put
cl_x    rts

; ---- the ring to the hidden screen: up to four parts --------------------------
copyring
        lda scrx                    ; rx = (tile mod 21) * 16 + pixels
        lsr @
        lsr @
        lsr @
        lsr @
        ldx scrx+1
        ldy MOD21,x
        ora col16l,y
        sta rx
        lda col16h,y
        sta rx+1
        ldx scry+1
        lda MOD14,x
        asl @
        asl @
        asl @
        asl @
        sta ry
        lda scry
        lsr @
        lsr @
        lsr @
        lsr @
        ora ry
        sta ry
        lda #0
        sta bmode
        sta bdst
        lda #1
        sta bsx
        mwa #RINGW bsy
        mwa #320 bdy
        ldx back
        lda scr_mid,x
        sta bdst+1
        lda scr_hi,x
        sta bdst+2
        lda #224                    ; upper part: 224 - ry lines, 200 at most
        sec
        sbc ry
        cmp #200
        bcc cy_1
        lda #200
cy_1    sta ha
        jsr cy_part
        lda #200
        sec
        sbc ha
        beq cl_x
        pha
        lda ha                      ; screen + ha * 320
        jsr scrline
        pla
        sta ha
        lda #0
        sta ry
cy_part lda ha
        sec
        sbc #1
        sta bh
        ldx ry                      ; source: ring + ry * 336 + rx
        jsr ringline
        clc
        adc rx
        sta bsrc
        lda bsrc+1
        adc rx+1
        sta bsrc+1
        jcc cy_2
        inc bsrc+2
cy_2    sec                         ; 336 - rx columns, 320 at most
        lda #<336
        sbc rx
        sta wa
        lda #>336
        sbc rx+1
        sta wa+1
        cpw wa #320
        bcc cy_3
        mwa #320 wa
cy_3    sbw wa #1 bw
        jsr put
        sec
        lda #<320
        sbc wa
        sta bw
        lda #>320
        sbc wa+1
        sta bw+1
        lda bw
        ora bw+1
        jeq cl_x
        dew bw
        ldx ry
        jsr ringline
        sta bsrc
        clc
        lda bdst
        pha
        adc wa
        sta bdst
        lda bdst+1
        pha
        adc wa+1
        sta bdst+1
        lda bdst+2
        pha
        adc #0
        sta bdst+2
        jsr put
        pla
        sta bdst+2
        pla
        sta bdst+1
        pla
        sta bdst
        rts

; bsrc+1, +2 and A = ring line X
ringline
        txa
        pha
        lsr @
        lsr @
        lsr @
        lsr @
        tay
        pla
        and #15
        tax
        lda ringm,y
        clc
        adc r336h,x
        sta bsrc+1
        lda ringh,y
        adc #0
        sta bsrc+2
        lda r336l,x
        rts

; bdst = hidden screen + A * 320
scrline sta t0+1                    ; * 256
        lsr @
        sta t1
        lda #0
        ror @
        lsr t1
        ror @
        sta bdst                    ; * 64
        ldx back
        lda t1
        clc
        adc t0+1
        tay
        lda #0
        adc scr_hi,x
        sta bdst+2
        tya
        clc
        adc scr_mid,x
        sta bdst+1
        bcc sn_1
        inc bdst+2
sn_1    rts

; ---- picture X at map place spx, spy; layers 0-2: and the cells it touches are noted -----
sprite  jsr sprset
        lda slay
        cmp #3
        bcs ks_4
        lda ncv
        cmp #CVMAX
        bcs ks_4
        inc ncv
        asl @
        asl @
        tay
        lda spx+1
        sta cv,y
        lda spy+1
        sta cv+1,y
        lda spw
        jsr x16
        adc spx
        lda t1+1
        adc spx+1
        sta cv+2,y
        lda sph
        jsr x16
        adc spy
        lda t1+1
        adc spy+1
        sta cv+3,y
ks_4    jsr topix
        jmp blit

; the foreground tiles in front of them, each one once: CVMARK has the picture's
; number (cvno) at those done, 32 bytes a row
CVMARK=$0400
cvno    dta $FF
covers0 inc cvno
        bne covers
        ldx #0
        txa
kz_1    sta CVMARK,x
        sta CVMARK+$100,x
        inx
        bne kz_1
        inc cvno
covers  lda ncv
        jeq ks_x
        dec ncv
        lda ncv
        asl @
        asl @
        tay
        ldx #0
ks_5    lda cv,y
        sta bb,x
        iny
        inx
        cpx #4
        bne ks_5
        lda bb+1
        sta dcy
ks_1    lda dcy                     ; in the picture?
        sec
        sbc scry+1
        cmp #14
        jcs ks_r
        pha
        lsr @
        lsr @
        lsr @
        ora #>CVMARK
        sta ks_6+2
        sta ks_7+2
        pla
        asl @
        asl @
        asl @
        asl @
        asl @
        sta cvrow
        lda bb
        sta dcx
ks_2    lda dcx
        sec
        sbc scrx+1
        cmp #21
        bcs ks_3
        ora cvrow
        tax
        lda cvno
ks_6    cmp CVMARK,x
        beq ks_3
ks_7    sta CVMARK,x
        ldx dcx
        ldy dcy
        jsr fgat
        lda (pmisc),y
        bpl ks_3
        tya
        clc
        adc fgbase
        sta spa+1
        lda ptop+1
        and #1                      ; (bit 8 of the tile's number)
        adc fgbase+1
        sta spa+2
        lda #0
        sta spa
        sta spfl
        sta spx
        sta spy
        lda #16
        sta spw
        sta sph
        sta spst
        lda dcx
        sta spx+1
        lda dcy
        sta spy+1
        jsr topix
        jsr blit
ks_3    inc dcx
        lda bb+2
        cmp dcx
        bcs ks_2
ks_r    inc dcy
        lda bb+3
        cmp dcy
        jcs ks_1
        jmp covers
ks_x    rts
cvrow   dta 0
; sprite X at map place spx, spy: its corner, size and pixels
sprset  clc
        lda spx
        adc s_oxl,x
        sta spx
        lda spx+1
        adc s_oxh,x
        sta spx+1
        clc
        lda spy
        adc s_oyl,x
        sta spy
        lda spy+1
        adc s_oyh,x
        sta spy+1
        lda s_w,x
        sta spw
        sta spst
        lda s_h,x
        sta sph
        lda s_flip,x
        sta spfl
        lda s_a0,x
        sta spa
        lda s_a1,x
        sta spa+1
        lda s_a2,x
        sta spa+2
        rts
x16     ldx #0                      ; A * 16: A, t1+1; C=0
        stx t1+1
        ldx #4
x16_1   asl @
        rol t1+1
        dex
        bne x16_1
        clc
        rts

; spx, spy: map units -> pixels on the screen
.macro TOPXM
        lda :1+1                    ; (:1 >> 4) - :2
        lsr @
        lsr @
        lsr @
        lsr @
        sta t1+1
        lda :1
        lsr @
        lsr @
        lsr @
        lsr @
        sta t1
        lda :1+1
        asl @
        asl @
        asl @
        asl @
        ora t1
        sec
        sbc :2
        sta :1
        lda t1+1
        sbc :2+1
        sta :1+1
.endm
topix   TOPXM spx,scpx
        TOPXM spy,scpy
        rts
; the picture's corner in pixels, for these
topix0  mwa scrx scpx
        mwa scry scpy
        ldx #4
tp_1    lsr scpx+1
        ror scpx
        lsr scpy+1
        ror scpy
        dex
        bne tp_1
        rts
scpx    dta a(0)
scpy    dta a(0)

; spw x sph pixels from spa (line step spst, spfl: mirrored) at spx, spy; 0 is see-through
blit    lda spy+1                   ; top
        beq bt_1
        jpl bt_x
        cmp #$FF
        jne bt_x
        lda sph                     ; above: skip -spy lines
        clc
        adc spy
        jcc bt_x
        jeq bt_x
        ldy sph
        sta sph
        tya
        sec
        sbc sph
        tax
bt_0    clc
        lda spa
        adc spst
        sta spa
        bcc bt_01
        inc spa+1
        bne bt_01
        inc spa+2
bt_01   dex
        bne bt_0
        lda #0
        sta spy
bt_1    lda #200                    ; bottom
        sec
        sbc spy
        jcc bt_x
        jeq bt_x
        cmp sph
        bcs bt_2
        sta sph
bt_2    lda spx+1                   ; left
        beq bt_4
        bpl bt_3
        cmp #$FF
        jne bt_x
        lda spw
        clc
        adc spx
        jcc bt_x
        jeq bt_x
        ldy spw
        sta spw
        tya
        sec
        sbc spw
        ldy spfl
        bne bt_5
        clc
        adc spa
        sta spa
        bcc bt_6
        inc spa+1
        bne bt_6
        inc spa+2
        jmp bt_6
bt_5    sta t1
        sec
        lda spa
        sbc t1
        sta spa
        bcs bt_6
        lda spa+1
        bne bt_7
        dec spa+2
bt_7    dec spa+1
bt_6    lda #0
        sta spx
        sta spx+1
        beq bt_4
bt_3    cmp #1
        bne bt_x
bt_4    sec                         ; right: 320 - spx
        lda #<320
        sbc spx
        sta t1
        lda #>320
        sbc spx+1
        bcc bt_x
        bne bt_8
        lda t1
        beq bt_x
        cmp spw
        bcs bt_8
        sta spw
bt_8    lda spy
        jsr scrline
        clc
        lda bdst
        adc spx
        sta bdst
        lda bdst+1
        adc spx+1
        sta bdst+1
        bcc bt_9
        inc bdst+2
bt_9    lda spa
        sta bsrc
        lda spa+1
        sta bsrc+1
        lda spa+2
        sta bsrc+2
        lda spst
        sta bsy
        lda #0
        sta bsy+1
        sta bw+1
        ldx #1
        lda spfl
        beq bt_a
        ldx #$FF
bt_a    stx bsx
        mwa #320 bdy
        ldx spw
        dex
        stx bw
        ldx sph
        dex
        stx bh
        lda #1
        sta bmode
        jmp put
bt_x    rts

; ===========================================================================
;  the blitter list
; ===========================================================================
newlist ldy #$13                    ; (the last one must be done)
nl_w    lda (vbx),y
        bne nl_w
        mwa #LISTW lp
        lda #0
        sta nlist
        rts

put     lda nlist                   ; one entry
        cmp #LISTMAX
        bcc pu_1
        jsr flush
pu_1    ldy #0
        .rept 11,#
        lda bsrc+:1                 ; source, steps, destination, steps
        sta (lp),y
        iny
        .endr
        lda #1
        sta (lp),y
        iny
        lda bw
        sta (lp),y
        iny
        lda bw+1
        sta (lp),y
        iny
        lda bh
        sta (lp),y
        iny
        lda #$FF
        sta (lp),y
        iny
        lda #0
        sta (lp),y
        iny
        sta (lp),y
        iny
        sta (lp),y
        iny
        sta (lp),y
        iny
        lda bmode
        ora #8
        sta (lp),y
        adw lp #21
        inc nlist
        rts

endlist dew lp                      ; the last entry: no more
        ldy #0
        lda (lp),y
        and #7
        sta (lp),y
        rts
golist  ldy #$10
        lda #<VLIST
        sta (vbx),y
        iny
        lda #>VLIST
        sta (vbx),y
        iny
        lda #0
        sta (vbx),y
        iny
        lda #1
        sta (vbx),y
        rts
flush   lda nlist
        beq fl_x
        cmp #LISTMAX-40             ; room for the rest?
        bcc fl_x
        jsr endlist
        jsr golist
        jmp newlist
fl_x    rts

col16l  :21 dta <[#*16]
col16h  :21 dta >[#*16]
ringm   :14 dta >[RING+#*$1500]
ringh   :14 dta ^[RING+#*$1500]
r336l   :16 dta <[#*336]
r336h   :16 dta >[#*336]
