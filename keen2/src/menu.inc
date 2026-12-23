; ===========================================================================
;  menu.inc - M6a: title screen, main menu, saving and restoring (main program)
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEENDEMO.C MenuLoop,
;  MainMenuLoop, DrawMainMenu; KEENSCRN.C DrawTitleScreen, SaveMenu,
;  RestoreMenu. The title screen is LEVEL90 seen from (2, 2) tiles with the
;  TITLE bitmap at column 8, line 1.
;
;  Saving: nine 256-byte slots. The disk saves to its own sectors (TOC +160);
;  the cartridge into its own flash (flash.inc).
; ===========================================================================
MM_LAST  = 5                    ; menu positions 0-5

; ---- the title screen, then the main menu, until a game starts ------------------
menu_loop
        lda #0                      ; pic set 0 -> VR_PICS
        jsr load_pics
        jsr load_title
        lda hsshow                  ; after a game over: the high scores first,
        beq menu_run                ; for about 17 seconds or until a key
        lda #0
        sta hsshow
        jsr draw_scores
        lda #248
        jsr wwait
        lda #2
        ldy #$20
        jsr title_view
menu_run
        jsr draw_title
        jsr wrelease                ; wait for a key or a button
nmn_w    jsr wframe
        jsr wany
        jcc nmn_w
        jsr wrelease
nmn_m    jsr main_menu               ; A = the choice
        cmp #0
        jne nmn_1
        jsr new_game                ; New Game
        jmp load_map
nmn_1    cmp #1
        jne nmn_2
        jsr restore_menu            ; Continue Game
        jcc nmn_back
        jmp load_map
nmn_2    cmp #MM_LAST
        jne nmn_3
        jsr controls_menu
        jmp nmn_back
nmn_3    cmp #3                      ; Story, About ID..., High Scores
        jcc nmn_st
        jeq nmn_ab
        jsr show_scores
        jmp nmn_home
nmn_ab   jsr show_about
        jmp nmn_home
nmn_st   jsr show_story
nmn_home lda #2                      ; back to the title's own view
        ldy #$20
        jsr title_view
nmn_back jsr wclose                  ; the title and the menu again
        jsr draw_title
        jmp nmn_m

; TITLEMAP from storage (TOC +135) into VRAM, then started like a level
load_title
        lda #2
        sta ttx
        lda #$20
        sta tty
        lda #17
        sta level
        lda #2
        sta mapmode
        lda #1
        sta vbilock
        lda toc+135
        sta spg
        lda toc+136
        sta spg+1
        lda toc+137
        jmp lm_go

; pic set A (TOC +138 + 3A) -> VR_PICS
load_pics
        sta wq
        asl @
        adc wq
        tax
        lda #1
        sta vbilock
        lda toc+138,x
        sta spg
        lda toc+139,x
        sta spg+1
        lda toc+140,x
        sta npg
        lda #0
        sta npg+1
        lda #<(VR_PICS>>8)
        sta vpg
        lda #>(VR_PICS>>8)
        sta vpg+1
        jsr load_pages
        lda #0
        sta vbilock
        rts

; the title map seen from A tiles across, Y pixels down
title_view
        sta ttx
        sty tty
        lda #0
        sta winup
        jmp start_level

; start_level's title part: camera at (ttx tiles, tty pixels), no sprites
title_setup
        lda #0
        sta ox3
        sta oy3
        sta oy3+2
        sta nspr
        lda ttx
        sta oxt
        asl @
        asl @
        asl @
        asl @
        sta ox3+1
        lda ttx
        lsr @
        lsr @
        lsr @
        lsr @
        sta ox3+2
        lda tty
        sta oy3+1
        lsr @
        lsr @
        lsr @
        lsr @
        sta oyt
        rts

; DrawPic(8, 1, TITLEPIC) over the title view
draw_title
        jsr wopen
        lda #PN_TITLE
        ldx #8
        ldy #1
        jsr wpic
        lda #0
        sta winup
        rts

; DrawPic: picture A (pic_tab), X = column, Y = pixel row
wpic    pha
        jsr wpos
        pla
        sta wq
        asl @
        adc wq
        asl @
        tax
        lda pic_tab,x
        sta wsrc
        lda pic_tab+1,x
        sta wsrc+1
        lda pic_tab+2,x
        sta wsrc+2
        lda pic_tab+3,x
        sta wsp
        sec
        sbc #1
        sta ww
        lda pic_tab+4,x
        sta wsp+1
        sbc #0
        sta wwh
        lda pic_tab+5,x
        sec
        sbc #1
        sta wh
        lda #BM_COPY
        sta wmode
        jsr wblit
        lda #0
        sta wwh
        rts

; wait for a button or key, A = timeout in 4-frame steps (0 = none)
wwait   sta tln
        jsr wrelease
nww_l    ldx #4
nww_f    stx tline
        jsr wframe
        jsr wany
        bcs nww_x
        ldx tline
        dex
        bne nww_f
        lda tln
        beq nww_l
        dec tln
        bne nww_l
nww_x    jmp wrelease

; ---- the main menu: A = the item chosen -------------------------------------------
main_menu
        jsr wopen
        lda #18
        ldy #8
        jsr wexp
        lda vsx
        sta wx0
        lda vsy
        sta wy0
        lda #1
        jsr wtext
        ldx wx0
        inx
        stx vsx
        lda wy0
        sta vsy
        lda #0
        sta wpick
        lda #0
        sta wmp
        sta wan
        lda #20
        sta wdel2
nmm_l    lda #6                      ; up to 6 frames, until the stick moves
        sta wq2
nmm_f    jsr wframe
        jsr mm_btn
        jsr mm_dir
        jne nmm_c
        dec wq2
        jne nmm_f
nmm_c    jsr mm_cur
        jsr mm_dir
        cmp #1
        jeq nmm_up
        cmp #2
        jeq nmm_dn
        lda #7                      ; WaitVBL(7)
        sta wq2
nmm_7    jsr wframe
        jsr mm_btn
        dec wq2
        jne nmm_7
        jmp nmm_k
nmm_up   lda wmp
        jeq nmm_u0
        dec wmp
        lda #$FF                    ; move up slowly
        jsr mm_slide
        jmp nmm_moved
nmm_u0   lda #MM_LAST
        sta wmp
        jsr mm_erase
        jmp nmm_moved
nmm_dn   lda wmp
        cmp #MM_LAST
        jcs nmm_d0
        inc wmp
        lda #1
        jsr mm_slide
        jmp nmm_moved
nmm_d0   lda #0
        sta wmp
        jsr mm_erase
nmm_moved
        lda wy0
        clc
        adc wmp
        sta vsy
        jsr mm_cur
nmm_hold jsr mm_dir                  ; held: repeat after 20 frames
        jeq nmm_h1
        jsr wframe
        dec wdel2
        jne nmm_hold
nmm_h1   lda #20
        sta wdel2
        lda #$FF
        sta CH
nmm_k    jsr wany                    ; a button or a key picks it
        jcs nmm_pk
        lda wpick
        jeq nmm_l
nmm_pk
        jsr wrelease
        ldx #8
nmm_8    jsr wframe
        dex
        jne nmm_8
        lda wmp
        rts

; remember a button or key pressed during the waits
mm_btn  jsr wany
        bcc mbt_x
        lda #1
        sta wpick
mbt_x   rts

; A = 1 up, 2 down, 0 neither (Z set)
mm_dir  lda STICK0
        eor #$0F
        and #3
        rts

; the cursor (characters 9-11, one step per call) at sx, sy
mm_cur  lda wan
        clc
        adc #9
        sta wch
        ldx vsx
        lda vsy
        asl @
        asl @
        asl @
        tay
        lda wch
        jsr wchar_p
        inc wan
        lda wan
        cmp #3
        jcc nmm_cx
        lda #0
        sta wan
nmm_cx   rts

mm_erase
        ldx vsx
        lda vsy
        asl @
        asl @
        asl @
        tay
        lda #' '
        jmp wchar_p

; the cursor slides a line: A = +1 or -1 per frame, 8 frames
mm_slide
        sta wdir
        lda vsy
        asl @
        asl @
        asl @
        sta wpy0
        lda #8
        sta wq2
nms_l    lda wan
        clc
        adc #9
        ldx vsx
        ldy wpy0
        jsr wchar_p
        jsr wframe
        lda #' '
        ldx vsx
        ldy wpy0
        jsr wchar_p
        inc wan
        lda wan
        cmp #3
        jcc nms_1
        lda #0
        sta wan
nms_1    lda wpy0
        clc
        adc wdir
        sta wpy0
        dec wq2
        jne nms_l
        rts

; DrawChar at a pixel row: A = character, X = column, Y = pixel row
wchar_p sta wch
        jmp wcharp

; ---- Controls: pick one of the three schemes ----------------------------------
controls_menu
        jsr wopen
        lda #26
        ldy #5
        jsr wexp
        lda #2
        jsr wtext
ncm_k    jsr wgetkey
        cmp #$1C                    ; Esc
        jeq ncm_x
        jsr key_digit
        jcc ncm_k
        cmp #1
        jcc ncm_k
        cmp #4
        jcs ncm_k
        sec
        sbc #1
        sta scheme
ncm_x    rts

; ---- input helpers ----------------------------------------------------------------
; wait for a key: A = its KBCODE
; Get: the rolling ball at sx, sy until a key; A = its code
wgetkey jsr wcur
        cmp #$FF                    ; (a button: keep waiting for a key)
        beq wgetkey
        rts

; A = KBCODE -> A = 0-9 with C=1, or C=0
key_digit
        ldx #9
nkd_l    cmp kd_tab,x
        jeq nkd_y
        dex
        jpl nkd_l
        clc
        rts
nkd_y    txa
        sec
        rts
kd_tab  dta $32,$1F,$1E,$1A,$18,$1D,$1B,$33,$35,$30

; ---- save slots -------------------------------------------------------------------
; read (A = $52) or write (A = $57) save slot wslot (1-9) via PAGEBUF; C=1 failed
slot_io sta DCOMND
        lda sdev                    ; the cartridge: its own flash, if it takes writes
        beq nsi_d
        lda inb1
        bne nsi_b1
        ldx #<fl_io
        ldy #>fl_io
        jsr far_call1
        jmp nsi_fr
nsi_b1   jsr fl_io                   ; (called from the map bank)
nsi_fr   lda flres
        lsr @                       ; C = 1 failed
        rts
nsi_d    jsr snd_stop
        lda #1
        sta vbilock
        lda #$31
        sta DDEVIC
        lda #1
        sta DUNIT
        lda #<256
        sta DSCTLN
        lda #>256
        sta DSCTLN+1
        lda wslot
        clc
        adc toc+160
        sta DAUX1
        lda toc+161
        adc #0
        sta DAUX2
        lda DAUX1                   ; sector = 4 + page + slot - 1
        clc
        adc #DISK_FIRST-1
        sta DAUX1
        jcc nsi_go
        inc DAUX2
        jmp nsi_go
nsi_go   lda #<PAGEBUF
        sta DBUFLO
        lda #>PAGEBUF
        sta DBUFHI
        jsr DSKINV
        php
        jsr snd_init
        lda #0
        sta vbilock
        plp
        jmi nsi_bad
        clc
        rts
nsi_bad  sec
        rts

; the game state <-> PAGEBUF: signature, then each field in gs_tab
gs_pack ldx #0
        ldy #4
ngp_f    lda gs_tab,x
        sta src
        lda gs_tab+1,x
        sta src+1
        lda gs_tab+2,x
        jeq ngp_sig
        sta wq
        sty wq2
        ldy #0
ngp_b    lda (src),y
        sty wr
        ldy wq2
        sta PAGEBUF,y
        inc wq2
        ldy wr
        iny
        cpy wq
        jne ngp_b
        ldy wq2
        inx
        inx
        inx
        jne ngp_f
ngp_sig  ldx #3
ngp_s    lda nsig,x
        sta PAGEBUF,x
        dex
        jpl ngp_s
        rts

gs_unpack
        ldx #0
        ldy #4
ngu_f    lda gs_tab,x
        sta src
        lda gs_tab+1,x
        sta src+1
        lda gs_tab+2,x
        jeq ngu_x
        sta wq
        sty wq2
        ldy #0
ngu_b    sty wr
        ldy wq2
        lda PAGEBUF,y
        inc wq2
        ldy wr
        sta (src),y
        iny
        cpy wq
        jne ngu_b
        ldy wq2
        inx
        inx
        inx
        jne ngu_f
ngu_x    rts

; C=1 if PAGEBUF holds a saved game
gs_valid
        ldx #3
ngv_l    lda PAGEBUF,x
        cmp nsig,x
        jne ngv_n
        dex
        jpl ngv_l
        sec
        rts
ngv_n    clc
        rts
nsig     dta c'K2S',1
gs_tab  dta a(score),4, a(nextex),4, a(lives),1, a(ammo),2, a(pogo),1, a(parts),1
        dta a(leveldone),16, a(wkx),3, a(wky),3, a(wox),3, a(woy),3, a(0),0

; AskQuit (Esc during play): the title screen, by way of the high scores
ask_quit
        lda mapmode
        cmp #3
        beq naq_x                   ; (not during the ending)
        jsr wopen
        lda #20
        ldy #2
        jsr wexp
        lda #35
        jsr wtext
naq_k    jsr wgetkey
        cmp #$2B                    ; Y
        beq naq_y
        cmp #$23                    ; N
        beq naq_n
        cmp #$1C                    ; Esc
        bne naq_k
naq_n    jsr wrelease
        jmp wclose
naq_y    lda #0
        sta winup
        jmp game_end
naq_x    ldx #<fin_esc               ; leaves a flight
        ldy #>fin_esc
        jmp far_call1

; the level data could not be read right in eight tries
bad_data
        lda #0
        sta lfail
        jsr wopen
        lda #22
        ldy #3
        jsr wexp
        lda #37
        jsr wtext
        jsr wack
        jmp wclose

; "Disk error" window
disk_err
        jsr wopen
        lda #22
        ldy #3
        jsr wexp
        lda sdev                    ; the cartridge has its own message
        beq nde_d
        lda #34
        dta $2C                     ; (bit abs: skips the lda #3)
nde_d    lda #3
        jsr wtext
        jsr wack
        jmp wclose

; ---- SaveMenu (S on the world map) --------------------------------------------------
save_menu
        jsr wopen
        lda mapmode
        cmp #1
        jeq nsv_ok
        lda #22
        ldy #3
        jsr wexp
        lda #4
        jsr wtext
        jsr wack
        jmp wclose
nsv_ok   lda #20
        ldy #3
        jsr wexp
        lda #5
        jsr wtext
nsv_k    jsr wgetkey
        cmp #$1C
        jeq wclose
        jsr key_digit
        jcc nsv_k
        cmp #0
        jeq nsv_k
        sta wslot
        lda #$52                    ; is it in use?
        jsr slot_io
        jcs nsv_err
        jsr gs_valid
        jcc nsv_w
        lda #20
        ldy #3
        jsr wexp
        lda #6
        jsr wtext
nsv_y    jsr wgetkey
        cmp #$1C
        jeq wclose
        cmp #$23                    ; N: ask again
        jeq nsv_ok
        cmp #$2B                    ; Y
        jne nsv_y
nsv_w    COPY24 wkx, kx              ; where Keen and the camera are now
        COPY24 wky, ky
        COPY24 wox, ox3
        COPY24 woy, oy3
        jsr gs_pack
        lda #$57
        jsr slot_io
        jcs nsv_err
        lda #29
        ldy #3
        jsr wexp
        lda #7
        jsr wtext
        jsr wgetkey
        jmp wclose
nsv_err  jsr wclose
        jmp disk_err

; ---- RestoreMenu (Continue Game): C=1 if a game was loaded ---------------------------
restore_menu
        lda #' '                    ; erase the menu's cursor
        ldx vsx
        ldy vsy
        jsr wchar
nrs_a    jsr wopen
        lda #25
        ldy #2
        jsr wexp
        lda #8
        jsr wtext
nrs_k    jsr wgetkey
        cmp #$1C
        jeq nrs_no
        jsr key_digit
        jcc nrs_k
        cmp #0
        jeq nrs_k
        sta wslot
        lda #$52
        jsr slot_io
        jcs nrs_err
        jsr gs_valid
        jcs nrs_ok
        lda #25
        ldy #2
        jsr wexp
        lda #9
        jsr wtext
        jsr wgetkey
        jmp nrs_a
nrs_err  jsr disk_err
        jmp nrs_a
nrs_no   clc
        rts
nrs_ok   jsr new_game
        jsr gs_unpack
        lda #1
        sta wsaved
        sec
        rts
