; ===========================================================================
;  mapdiag.inc - test builds only: is the world map's hidden plane (level
;  numbers, gates) what the converter wrote? Sums of its 5,120 bytes in VRAM
;  and in RAM, when the map is loaded and later on. The I key shows them; the
;  window also comes by itself when a sum is wrong.
; ===========================================================================
DG_INFO = 5376                  ; the plane's place after the map (lvtab+17/18)

; src: 20 pages -> num (16 bit)
msum    ldx #20
        ldy #0
        sty num
        sty num+1
ms_l    lda (src),y
        clc
        adc num
        sta num
        bcc ms_1
        inc num+1
ms_1    iny
        bne ms_l
        inc src+1
        dex
        bne ms_l
        rts

; the plane in VRAM / in RAM -> dgw+X
dg_vr   stx dgx
        lda #<(VR_LEVEL+$1000+DG_INFO)
        sta va
        lda #>(VR_LEVEL+$1000+DG_INFO)
        sta va+1
        lda #^(VR_LEVEL+$1000+DG_INFO)
        sta va+2
        jsr vwin
        lda dst
        sta src
        lda dst+1
        sta src+1
        jsr msum
        jsr bank0
        jmp dg_st
dg_ram  stx dgx
        lda #<(MAP+DG_INFO)
        sta src
        lda #>(MAP+DG_INFO)
        sta src+1
        jsr msum
dg_st   ldx dgx
        lda num
        sta dgw,x
        lda num+1
        sta dgw+1,x
        rts

; the map was just loaded: against the converter's sum (lvtab+40)
dg_load ldx #0
        stx dgbad
        jsr dg_vr
        ldx #2
        jsr dg_ram
        ldx #1
dg_l1   lda dgw,x
        cmp lvtab+40,x
        bne dg_l2
        lda dgw+2,x
        cmp lvtab+40,x
        bne dg_l2
        dex
        bpl dg_l1
        rts
dg_l2   inc dgbad
        rts

; now: C=1 if something changed since the map was set up
dg_now  ldx #6
        jsr dg_vr
        ldx #8
        jsr dg_ram
        ldx #1
dg_n1   lda dgw+6,x
        cmp dgw,x
        bne dg_n2
        lda dgw+8,x
        cmp dgw+4,x
        bne dg_n2
        dex
        bpl dg_n1
        clc
        rts
dg_n2   sec
        rts

dg_show lda #0
        sta dgbad
        jsr wopen
        ldx #<dg_text
        ldy #>dg_text
        jsr far_call1
        lda #22
        ldy #9
        jsr wcenter
        lda #<MSGBUF
        sta src
        lda #>MSGBUF
        sta src+1
        jsr wprint
        jsr wrelease
        jsr wcur
        jsr wrelease
        jmp wclose

dgx     .ds 1
dgbad   dta 0
dgw     .ds 10                  ; at load: VRAM, RAM; RAM after set-up; now: VRAM, RAM
