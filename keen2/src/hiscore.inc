; ===========================================================================
;  hiscore.inc - M6b, map bank part: the story's lines, the high score table
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEENSCRN.C
;  DrawTextLines (one line, padded to 38 with blanks), KEENDEMO.C DemoLoop
;  (the default table) and CheckHighScore (the place, moving the rest down).
;  No drawing here: screens.inc draws (MEMAC sits over this bank).
; ===========================================================================

; line tln of the story -> MSGBUF: 38 characters (+$80 grey); wq2 = $80 if grey
get_line
        lda vtxt
        sta gp
        lda vtxt+1
        sta gp+1
        lda #0
        sta wq
        sta wq2
        ldx tln
        cpx vnl
        bcs ygl_f0                  ; past the end: a blank line
ygl_s    txa
        beq ygl_g
        dex
        ldy #0
        lda (gp),y
        and #$7F
        sec
        adc gp
        sta gp
        bcc ygl_s
        inc gp+1
        bcs ygl_s
ygl_g    ldy #0
        lda (gp),y
        pha
        and #$7F
        sta wq                      ; length
        pla
        and #$80
        sta wq2                     ; grey
        inc gp
        bne ygl_1
        inc gp+1
ygl_1    ldy #0
ygl_c    cpy wq
        bcs ygl_f
        lda (gp),y
        clc
        adc wq2                     ; (c + fontoff) & $FF
        sta MSGBUF,y
        iny
        bne ygl_c
ygl_f0   ldy #0
ygl_f    lda #' '
        ora wq2
ygl_b    cpy #38
        bcs ygl_z
        sta MSGBUF,y
        iny
        bne ygl_b
ygl_z    lda #0
        sta MSGBUF,y
        rts

; the defaults: 100 points each, Yorpy, Gargile, Zzapp! (DemoLoop)
hs_init ldx #127
yhi_l    lda hs_def,x
        sta HSTAB,x
        dex
        bpl yhi_l
        lda sdev                    ; the boot disk's own sector may always be written
        eor #1
        sta hsdisk
        rts

; slot_io read the page: scores -> the table; an empty sector may be used
hs_disk lda PAGEBUF
        cmp #'K'
        bne yhd_z
        lda PAGEBUF+1
        cmp #'H'
        bne yhd_z
        ldx #127
yhd_c    lda PAGEBUF,x
        sta HSTAB,x
        dex
        bpl yhd_c
        bmi yhd_ok
yhd_z    ldx #127
yhd_e    lda PAGEBUF,x
        bne yhd_no
        dex
        bpl yhd_e
yhd_ok   lda #1
        sta hsdisk
yhd_no   rts

; the table -> PAGEBUF for slot_io
hs_put  ldx #127
yhp_l    lda HSTAB,x
        sta PAGEBUF,x
        dex
        bpl yhp_l
        rts

; CheckHighScore: the first entry below score -> wrank (1-7, 0 none); the rest
; move down one; score and parts go in, the name is cleared and hsp points at it
hs_insert
        ldx #0
yhn_l    txa
        asl @
        asl @
        tay
        lda HS_SC,y                 ; scores[i] < score?
        cmp score
        lda HS_SC+1,y
        sbc score+1
        lda HS_SC+2,y
        sbc score+2
        lda HS_SC+3,y
        sbc score+3
        bcc yhn_f
        inx
        cpx #7
        bne yhn_l
        lda #0
        sta wrank
        rts
yhn_f    stx hsi
        inx
        stx wrank
        ldx #5                      ; entries 5 .. i move to 6 .. i+1
yhn_m    cpx hsi
        bcc yhn_p
        txa
        asl @
        asl @
        tay
        lda HS_SC,y
        sta HS_SC+4,y
        lda HS_SC+1,y
        sta HS_SC+5,y
        lda HS_SC+2,y
        sta HS_SC+6,y
        lda HS_SC+3,y
        sta HS_SC+7,y
        lda HS_PT,x
        sta HS_PT+1,x
        ldy nm13,x
        lda #13
        sta wq
yhn_c    lda HS_NM,y
        sta HS_NM+13,y
        iny
        dec wq
        bne yhn_c
        txa
        beq yhn_p
        dex
        jmp yhn_m
yhn_p    ldx hsi                     ; the new entry
        txa
        asl @
        asl @
        tay
        lda score
        sta HS_SC,y
        lda score+1
        sta HS_SC+1,y
        lda score+2
        sta HS_SC+2,y
        lda score+3
        sta HS_SC+3,y
        txa
        pha
        jsr ncities                 ; how many cities
        tay
        pla
        tax
        tya
        sta HS_PT,x
        lda nm13,x
        clc
        adc #<HS_NM
        sta hsp
        lda #>HS_NM
        adc #0
        sta hsp+1
        ldy nm13,x
        ldx #13
        lda #0
yhn_z    sta HS_NM,y
        iny
        dex
        bne yhn_z
        rts
nm13    dta 0, 13, 26, 39, 52, 65, 78

hs_def  dta c'KH'
        :7 dta a(100), a(0)
        :7 dta 0
        dta c'Yorpy',0,0,0,0,0,0,0,0
        dta c'Gargile',0,0,0,0,0,0
        dta c'Zzapp!',0,0,0,0,0,0,0
        dta c'Yorpy',0,0,0,0,0,0,0,0
        dta c'Gargile',0,0,0,0,0,0
        dta c'Zzapp!',0,0,0,0,0,0,0
        dta c'Yorpy',0,0,0,0,0,0,0,0
hs_def_end
        .if hs_def_end-hs_def <> 128
        .error 'high score table must be 128 bytes'
        .endif

        icl 'scrbank.inc'
        icl 'flash.inc'
        icl 'stbank.inc'
        icl 'fin.inc'
        icl '../build/story.inc'
