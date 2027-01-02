; ===========================================================================
;  anim.inc - animated tiles (RFL_AnimateTiles and its list)
;
;  Every animated tile number of a level has one timer, and each of its cells
;  knows it (bank 3, bits 2-7: timer + 1). Only cells in the 21 x 14 tiles of the
;  ring follow their timers, in the map too: the others keep the tile they had.
; ===========================================================================
ANI=$8000                   ; from the level: frames (128 at most) ...
fr_lo=ANI                   ; tile number in its plane
fr_hi=ANI+$80
fr_time=ANI+$100            ; tics
fr_next=ANI+$180
tim_first=ANI+$200           ; ... timers (63 at most): first frame, plane
tim_plane=ANI+$240
b_anim=ANI+$300             ; background tiles that are animated (512)
tim_cur=ANI+$500             ; now: frame, tics left (signed)
tim_l=ANI+$540
tim_h=ANI+$580
OAMAX=90                    ; the original's limit, too
oa_x=ANI+$600               ; cells in the ring: place, tile, timer
oa_y=ANI+$680
oa_lo=ANI+$700
oa_hi=ANI+$780
oa_tm=ANI+$800
noa     dta 0
colx    dta $FF                     ; column just added: its corner isn't added twice
reg     dta 1                       ; cell: 1 = new in the ring

; timers to their start
aninit  ldx #63
ai_1    ldy tim_first,x
        tya
        sta tim_cur,x
        lda fr_time,y
        sta tim_l,x
        lda #0
        sta tim_h,x
        dex
        bpl ai_1
        sta noa
        rts

; the view has moved: forget the cells that left the ring
anleave ldx #0
        ldy #0
al_1    cpx noa
        beq al_3
        lda oa_x,x
        sec
        sbc scrx+1
        cmp #21
        bcs al_2
        lda oa_y,x
        sec
        sbc scry+1
        cmp #14
        bcs al_2
        lda oa_x,x
        sta oa_x,y
        lda oa_y,x
        sta oa_y,y
        lda oa_lo,x
        sta oa_lo,y
        lda oa_hi,x
        sta oa_hi,y
        lda oa_tm,x
        sta oa_tm,y
        iny
al_2    inx
        bne al_1
al_3    sty noa
        rts

; the cell at dcx, dcy (t1 bits, t2 background, t2+1 foreground) is new in the ring
anenter lda reg
        beq ae_x
        lda dcx
        cmp colx
        beq ae_x
        lda t1
        lsr @
        lsr @
        tax
        dex
        ldy noa
        cpy #OAMAX
        bcs ae_x
        lda tim_plane,x
        bne ae_f
        lda t1
        and #1
        sta t0
        clc                         ; (b_anim is at an odd page)
        adc #>b_anim
        sta ptr+1
        lda #<b_anim
        sta ptr
        ldy t2
        lda (ptr),y                 ; (the map's tile may have been changed since)
        beq ae_x
        tya
        jmp ae_1
ae_f    lda t1
        and #2
        lsr @
        sta t0
        ldy t2+1
        lda (popq),y
        and #2
        beq ae_x
        tya
ae_1    ldy noa
        sta oa_lo,y
        lda t0
        sta oa_hi,y
        txa
        sta oa_tm,y
        lda dcx
        sta oa_x,y
        lda dcy
        sta oa_y,y
        inc noa
ae_x    rts

; tt tics later
animate ldx HDR+27                  ; timers
        beq anm_x
        dex
anm_1    sec
        lda tim_l,x
        sbc tt
        sta tim_l,x
        bcs anm_2
        dec tim_h,x
anm_2    lda tim_h,x
        bmi anm_3
        ora tim_l,x
        bne anm_4
anm_3    ldy tim_cur,x
        lda fr_next,y
        sta tim_cur,x
        tay
        clc
        lda tim_l,x
        adc fr_time,y
        sta tim_l,x
        bcc anm_4
        inc tim_h,x
anm_4    dex
        bpl anm_1
        ldx noa                     ; the cells
        beq anm_x
        lda #0
        sta reg
anm_5    dex
        ldy oa_tm,x
        lda tim_cur,y
        tay
        lda fr_lo,y
        cmp oa_lo,x
        bne anm_6
        lda fr_hi,y
        cmp oa_hi,x
        beq anm_7
anm_6    stx t2
        jsr anset
        ldx t2
        lda oa_x,x
        sta dcx
        lda oa_y,x
        sta dcy
        txa
        pha
        jsr cell
        pla
        tax
anm_7    txa
        bne anm_5
        inc reg
anm_x    rts

; cell X of the list gets frame Y, in the map too
anset   lda fr_lo,y
        sta oa_lo,x
        lda fr_hi,y
        sta oa_hi,x
        ldy oa_y,x
        lda ROWLO,y
        sta ptr
        lda ROWHI,y
        sta ptr+1
        ldy oa_tm,x
        lda tim_plane,y
        sta t1
        beq as_1
        lda #4                      ; plane 1: bank 2
as_1    clc
        adc #4
        ora pbbank
        sta t1+1
        lda oa_x,x
        tay
        lda t1+1
        sta PORTB
        lda oa_lo,x
        sta (ptr),y
        lda pbbank
        ora #12
        sta PORTB
        lda t1
        bne as_2
        lda (ptr),y
        and #$FE
        ora oa_hi,x
        jmp as_3
as_2    lda oa_hi,x
        asl @
        sta t1
        lda (ptr),y
        and #$FD
        ora t1
as_3    sta (ptr),y
        lda pbmain
        sta PORTB
        rts

; the foreground tile in column X, row Y becomes chl, chh: in the map, and in the
; next picture
change  inc frees
        bne ch_0
        jsr unfree
ch_0    stx chx
        sty chy
        lda ROWLO,y
        sta ptr
        lda ROWHI,y
        sta ptr+1
        ldy chx
        lda pbbank
        ora #8
        sta PORTB
        lda chl
        sta (ptr),y
        lda pbbank
        ora #12
        sta PORTB
        lda (ptr),y
        and #$FD
        ldx chh
        beq cg_1
        ora #2
cg_1    sta (ptr),y
        lda pbmain
        sta PORTB
        ldx noa                     ; no longer animated
cg_2    dex
        bmi cg_4
        lda oa_x,x
        cmp chx
        bne cg_2
        lda oa_y,x
        cmp chy
        bne cg_2
        dec noa
        ldy noa                     ; the last one takes its place
        lda oa_x,y
        sta oa_x,x
        lda oa_y,y
        sta oa_y,x
        lda oa_lo,y
        sta oa_lo,x
        lda oa_hi,y
        sta oa_hi,x
        lda oa_tm,y
        sta oa_tm,x
cg_4    ldx nch
        cpx #CHMAX
        bcs cg_5
        lda chx
        sta chq_x,x
        lda chy
        sta chq_y,x
        inc nch
        rts
cg_5    lda #$FF                    ; too many: all of the picture
        sta orgx
        rts
CHMAX=64
chq_x=$7F00                  ; changed cells that the ring doesn't show yet
chq_y=$7F40
nch     dta 0
chx     dta 0
chy     dta 0
chl     dta 0
chh     dta 0

; draw them
changed lda nch
        beq cg_x
        lda #0
        sta reg
cg_6    dec nch
        ldx nch
        lda chq_x,x
        sta dcx
        sec
        sbc scrx+1
        cmp #21
        bcs cg_7
        lda chq_y,x
        sta dcy
        sec
        sbc scry+1
        cmp #14
        bcs cg_7
        jsr cell
cg_7    lda nch
        bne cg_6
        inc reg
cg_x    rts

; the maps back from VRAM: banks 1, 2, 3
mapback lda #<MAPPG
        sta vp
        lda #>MAPPG
        sta vp+1
        ldy #4
mb_1    sty t2
        lda #$40
        sta mb_d+2
        lda HDR+9
        sta t2+1
mb_2    jsr vwin
        lda t2
        ora pbbank
        sta PORTB
        ldy #0
mb_3    lda (dst),y
mb_d    sta $4000,y
        iny
        bne mb_3
        lda pbmain
        sta PORTB
        inw vp
        inc mb_d+2
        dec t2+1
        bne mb_2
        lda t2
        clc
        adc #4
        tay
        cpy #16
        bne mb_1
        jmp bank0
