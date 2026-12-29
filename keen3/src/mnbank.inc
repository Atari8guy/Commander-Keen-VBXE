; ===========================================================================
;  mnbank.inc - the main menu, the Controls menu and the saved game's fields,
;  in the map bank for room (called by menu.inc; see scrbank.inc)
; ===========================================================================
; ---- the main menu: A = the item chosen -------------------------------------------
b_menu
        jsr wopen
        lda #18
        ldy #8
        jsr wexp
        lda vsx
        sta wx0
        lda vsy
        sta wy0
        lda #1
        jsr btext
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

; ---- Controls: pick one of the three schemes ----------------------------------
b_controls
        jsr wopen
        lda #26
        ldy #5
        jsr wexp
        lda #2
        jsr btext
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

; the game state <-> PAGEBUF: signature, then each field in gs_tab
b_gs_pack
        lda mestate                 ; riding Messie, Keen is saved where he got on
        beq ngp_0                   ; (as in the original), so the camera too
        SUB24I wox, wkx, 9*TG
        SUB24I woy, wky, 3*TG
ngp_0   ldx #0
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

b_gs_unpack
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
b_gs_valid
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
nsig     dta c'K3S',1
gs_tab  dta a(score),4, a(nextex),4, a(lives),1, a(ammo),2, a(pogo),1
        dta a(leveldone),16, a(wkx),3, a(wky),3, a(wox),3, a(woy),3, a(0),0
