; ===========================================================================
;  scrbank.inc - M6b, map bank: the Story, About ID, High Scores and game over
;  screens (see screens.inc). They draw with the main program's primitives:
;  wblit switches MEMAC off again when it is called from this bank (inb1).
; ===========================================================================
vtxt    dta a(0)                    ; ShowText: the text,
vnl     dta 0                       ; its lines,
vlast   dta 0                       ; the last top line,
vmy     dta 0                       ; maxY,
vh      dta 0                       ; lines shown (maxY - 1),
vh1     dta 0                       ; a page (maxY - 2)
vl      dta 0
vr1     dta 0                       ; the footer's rows
vr2     dta 0

; print text number A (get_text, this bank) at sx, sy
btext   sta wtid
        jsr get_text
        lda #<MSGBUF
        sta src
        lda #>MSGBUF
        sta src+1
        jmp wprint

; ---- the story: ShowText(story, 0, 16) over the title map at (42, 2) tiles --------
b_story
        lda #<story_data
        ldx #>story_data
        ldy #STORY_N
        sta vtxt
        stx vtxt+1
        sty vnl
        lda #STORY_L-14             ; (the last top line)
        ldx #16                     ; maxY
        ; (falls through)

; ShowText: text vtxt (vnl lines), window rows 0 to X, A = the last top line
b_text  sta vlast
        stx vmy
        dex
        stx vh                      ; lines shown
        dex
        stx vh1                     ; a page
        clc
        adc vh1
        sta vl                      ; the line count (GetLineOffsets)
        jsr wopen
        lda #4                      ; DrawWindow(4, 0, 43, maxY)
        sta wxl
        lda #43
        sta wxh
        lda #0
        sta wyl
        lda vmy
        sta wyh
        jsr wdraw
        ldy vmy                     ; the sub-section at the bottom
        iny
        sty vr1
        iny
        sty vr2
        lda #4
        ldx #4
        ldy vr1
        jsr wchar
        lda #4
        ldx #43
        ldy vr1
        jsr wchar
        lda #1
        ldx #4
        ldy vr2
        jsr wchar
        lda #3
        ldx #43
        ldy vr2
        jsr wchar
        ldx #5
sst_b    stx wc
        lda #2
        ldy vr2
        jsr wchar
        ldx wc
        inx
        cpx #43
        bne sst_b
        lda #5
        sta vsx
        lda vr1
        sta vsy
        lda #$80
        sta wgrey
        lda #21                     ; "ESC to Exit / (up) (down) to Read"
        jsr btext
        lda #0
        sta wgrey
        sta tline
        jsr wrelease
sst_pg   jsr st_page
sst_rl   lda SKSTAT                  ; a page key: wait until it is let go
        and #4
        beq sst_rl
sst_l    jsr wframe
        jsr wbtn                    ; a button: done
        jcs sst_x
        lda SKSTAT
        and #4
        bne sst_st                  ; no key held
        lda KBCODE
        cmp #$1C                    ; Esc
        jeq sst_x
        tay
        and #$3F
        cmp #$0E                    ; - (up arrow)
        beq sst_u
        cmp #$0F                    ; = (down arrow)
        beq sst_d
sst_st   lda STICK0
        lsr @
        bcc sst_up
        lsr @
        bcc sst_dn
        bcs sst_l
sst_u    tya                         ; with Shift: a page
        and #$40
        beq sst_up
        lda tline                   ; PgUp: back a page
        sec
        sbc vh1
        bcs sst_pu
        lda #0
sst_pu   sta tline
        jmp sst_pg
sst_d    tya
        and #$40
        beq sst_dn
        lda vh                      ; PgDn: on a page, or to the end
        asl @
        adc tline
        cmp vl
        lda vlast
        bcs sst_pd
        lda tline
        adc vh1
sst_pd   sta tline
        jmp sst_pg
sst_up   lda tline                   ; a line back: scroll down, the top line
        jeq sst_l
        dec tline
        lda #1
        jsr st_scroll
        lda tline
        ldy #1
        jsr st_line
        jsr wframe
        jmp sst_l
sst_dn   lda tline                   ; a line on: scroll up, the bottom line
        cmp vlast
        jcs sst_l
        inc tline
        lda #0
        jsr st_scroll
        lda tline
        clc
        adc vh1
        ldy vh
        jsr st_line
        jsr wframe
        jmp sst_l
sst_x    jmp wrelease

; the 15 lines from tline at rows 1-15
st_page lda #1
        sta wr
sst_p    lda wr
        clc
        adc tline
        sec
        sbc #1
        ldy wr
        jsr st_line
        inc wr
        lda wr
        cmp vmy
        bne sst_p
        rts

; DrawTextLines: line A of the story at row Y, columns 5-42
st_line sta tln
        sty vsy
        jsr get_line
        lda vsy                     ; the row in its background colour first
        asl @
        asl @
        asl @
        tay
        ldx #5
        jsr wpos
        lda #<303
        sta ww
        lda #>303
        sta wwh
        lda #7
        sta wh
        lda #0
        sta wand
        lda wq2                     ; grey lines: colour 7, else 15
        sta wgrey
        eor #$80
        lsr @
        lsr @
        lsr @
        lsr @
        ora #7
        sta wxor
        lda #BM_COPY
        sta wmode
        jsr wblit
        lda #$FF
        sta wand
        lda #0
        sta wxor
        sta wwh
        lda wgrey                   ; then the characters that aren't blank
        ora #' '
        sta wgrey
        lda #5
        sta vsx
sst_c    ldx vsx
        lda MSGBUF-5,x
        cmp wgrey
        beq sst_cn
        ldy vsy
        jsr wchar
sst_cn   inc vsx
        lda vsx
        cmp #43
        bne sst_c
        lda #0
        sta wgrey
sst_cx   rts

; ScrollTextWindow: rows 1-15 by 8 pixels, A = 0 up (the text moves up), 1 down
st_scroll
        bne sss_d
        ldx #5
        ldy #16
        jsr wpos
        jsr wd2s
        ldx #5
        ldy #8
        jsr wpos
        lda #<BUF_W
        ldx #>BUF_W
        bne sss_go
sss_d    lda vh1                     ; bottom up: both steps negative
        asl @
        asl @
        asl @
        adc #7
        tay                         ; the last pixel row of row maxY-2
        ldx #5
        jsr wpos
        jsr wd2s
        lda vh
        asl @
        asl @
        asl @
        adc #7
        tay                         ; ... of row maxY-1
        ldx #5
        jsr wpos
        lda #<($10000-BUF_W)
        ldx #>($10000-BUF_W)
sss_go   sta wsp
        sta wdp
        stx wsp+1
        stx wdp+1
        lda #<303
        sta ww
        lda #>303
        sta wwh
        lda vh1                     ; (maxY-2) * 8 - 1 rows
        asl @
        asl @
        asl @
        sec
        sbc #1
        sta wh
        lda #BM_COPY
        sta wmode
        jsr wblit
        lda #<BUF_W
        sta wdp
        lda #>BUF_W
        sta wdp+1
        lda #0
        sta wwh
        rts

wd2s    ldx #2                      ; wsrc = wdst
sws_l    lda wdst,x
        sta wsrc,x
        dex
        bpl sws_l
        rts

; ---- About ID: the logo and PrintGrey text over the title map at (63, 2 - 1/4) ---
b_about
        jsr wopen
        lda #PN_IDLOGO
        ldx #17
        ldy #23
        jsr wpic
        lda #7
        sta vsx
        sta wleft
        lda #9
        sta vsy
        lda #$80
        sta wgrey
        lda #20                     ; (in two parts: MSGBUF holds 256)
        jsr btext
        lda #33
        jsr btext
        lda #0
        sta wgrey
        rts

; ---- the high scores over the title map at (84, 2) -------------------------------
b_scores
        jsr hs_load
        jsr wopen
        lda #PN_HIGHSCOR
        ldx #15
        ldy #7
        jsr wpic
        lda #PN_NAME
        ldx #9
        ldy #44
        jsr wpic
        lda #PN_SCORE
        ldx #23
        ldy #44
        jsr wpic
        lda #PN_PARTS
        ldx #33
        ldy #44
        jsr wpic
        lda #$80
        sta wgrey
        lda #<HS_NM
        sta hsp
        lda #>HS_NM
        sta hsp+1
        lda #0
        sta hsi
sds_l    lda #0                      ; the parts collected, as map tiles
        sta wan
sds_p    ldx hsi
        lda HS_PT,x
        ldx wan
        and bit_of2,x
        beq sds_pn
        lda hsi
        and #3
        clc
        adc hs_tile,x
        sta wtile
        lda #0
        sta wtile+1
        txa
        asl @
        adc #32
        tax
        lda hsi
        asl @
        asl @
        asl @
        asl @
        adc #64
        tay
        jsr wtile16
sds_pn   inc wan
        lda wan
        cmp #4
        bne sds_p
        lda hsi                     ; the score, right-aligned at column 29
        asl @
        asl @
        tax
        ldy #0
sds_s    lda HS_SC,x
        sta wnum,y
        inx
        iny
        cpy #4
        bne sds_s
        lda hsi
        asl @
        adc #8
        sta vsy
        jsr wdec
        lda #29
        sec
        sbc wlen
        sta vsx
        jsr wprint
        lda #9                      ; the name at column 9
        sta vsx
        lda hsp
        sta src
        lda hsp+1
        sta src+1
        jsr wprint
        lda hsp
        clc
        adc #13
        sta hsp
        bcc sds_n
        inc hsp+1
sds_n    inc hsi
        lda hsi
        cmp #7
        jne sds_l
        lda #0
        sta wgrey
        rts
hs_tile dta 221, 237, 241, 245      ; joystick, battery, vacuum, Everclear

; ---- CheckHighScore: at a game over ---------------------------------------------
b_check
        jsr hs_load
        jsr hs_insert               ; wrank (1-7, 0 none), hsp = the new name
        jsr wopen
        lda wrank
        beq sch_no
        lda #32                     ; a place: a window for the name
        ldy #13
        jsr wexp
        lda vsx
        sta wx0
        lda vsy
        sta wy0
        jmp sch_p
sch_no   lda #8                      ; (7 in the original; 8 centres it here)
        sta vsx
        lda #10
        sta vsy
sch_p    lda vsy                     ; DrawPic(sx + 9, sy * 8, GAMEOVERPIC)
        asl @
        asl @
        asl @
        tay
        lda vsx
        clc
        adc #9
        tax
        lda #PN_GAMEOVER
        jsr wpic
        lda wrank
        bne sch_r
        lda #77                     ; no place: GAME OVER for about 5 seconds
        jmp wwait
sch_r    ldx wx0                     ; sx = leftedge = x + 1, sy = y + 4
        inx
        stx vsx
        stx wleft
        lda wy0
        clc
        adc #4
        sta vsy
        lda #22                     ; "SCORE:" and the score
        jsr btext
        ldx #3
sch_sc   lda score,x
        sta wnum,x
        dex
        bpl sch_sc
        jsr wdec
        jsr wprint
        lda #0                      ; the parts: tiles 448-451
        sta wan
sch_pt   ldx wan
        lda parts
        and bit_of2,x
        beq sch_pn
        txa
        clc
        adc #<448
        sta wtile
        lda #>448
        sta wtile+1
        txa
        asl @
        adc wleft
        adc #11
        tax
        lda vsy                     ; (sy + 2) * 8 - 4
        asl @
        asl @
        asl @
        adc #12
        tay
        jsr wtile16
sch_pn   inc wan
        lda wan
        cmp #4
        bne sch_pt
        lda wleft
        sta vsx
        lda vsy
        clc
        adc #4
        sta vsy
        lda #23                     ; CONGRATULATIONS! You got (the) place!
        jsr btext
        lda wrank
        clc
        adc #24
        jsr btext
        lda #32
        jsr btext
        jsr wname
        jsr hs_save
        jmp wrelease

; Input(name, 12): typed at sx, sy into (hsp); Return or Esc ends it
wname   lda hsp
        sta dst
        lda hsp+1
        sta dst+1
        lda #0
        sta wn
swn_l    jsr wgetkey
        cmp #$0C                    ; Return
        beq swn_x
        cmp #$1C                    ; Esc
        beq swn_x
        cmp #$34                    ; Backspace
        bne swn_c
        ldy wn
        beq swn_l
        dey
        sty wn
        lda #0
        sta (dst),y
        dec vsx
        lda #' '
        ldx vsx
        ldy vsy
        jsr wchar
        jmp swn_l
swn_c    cmp #$80                    ; (no Ctrl)
        bcs swn_l
        and #$3F                    ; (Shift: the same key)
        tay
        lda key_asc,y               ; key code -> character, 0 none
        beq swn_l
swn_u    cmp #' '
        bcc swn_l
        cmp #'z'+1
        bcs swn_l
        ldy wn
        cpy #12
        bcs swn_l
        sta (dst),y
        inc wn
        ldx vsx
        ldy vsy
        jsr wchar
        inc vsx
        jmp swn_l
swn_x    rts

; key codes 0-63 -> what a name can hold (letters in capitals), 0 for none
key_asc dta c'LJ;',0,0,c'K+*O',0,c'PU',0,c'I-=V',0,c'C',0,0,c'BXZ4',0,c'36',0,c'521'
        dta c', .N',0,c'M/',0,c'R',0,c'EY',0,c'TWQ9',0,c'07',0,c'8<>FHD',0,0,c'GSA'


; ---- the table on disk -------------------------------------------------------
hs_load lda hsok
        bne shl_x
        inc hsok
        jsr hs_init                 ; the defaults first
        lda #HS_SLOT
        sta wslot
        lda #$52
        jsr slot_io
        bcs shl_x
        jsr hs_disk                 ; scores there, or an empty sector
shl_x    rts

hs_save lda hsdisk
        beq shs_x
        jsr hs_put
        lda #HS_SLOT
        sta wslot
        lda #$57
        jmp slot_io
shs_x    rts
