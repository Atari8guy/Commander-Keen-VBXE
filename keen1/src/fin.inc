; ===========================================================================
;  fin.inc - M6c: the ending (map bank)
;
;  From the reconstructed Keen 1 v1.31 source (GPL v2): KEENDEMO.C DoFinale
;  and TypeText. Keen back at the Megarocket with all four parts: the text
;  on the world map, the ship's flight to Earth over the space map
;  (LEVEL81), "?" and "!" over it, the landing, FINALE.CK1 with the bedroom
;  window going on and off and the talk with Mom, the flight to the
;  Mothership, "TO BE CONTINUED....", then ENDTEXT.CK1 in the text viewer.
;
;  The original is a list of steps, each one RF_Refresh (one update at 6
;  tics, like the game) or a WaitVBL (70 Hz: n VBLs = n * 0.35 updates
;  here). It is written as a script: fin_logic runs once a game update and
;  carries on until a step needs an update to pass. Loading a map or the
;  picture is the main program's job (freq, screens.inc fin_req).
; ===========================================================================
F_END   = 0                     ; the end: CheckHighScore, the title
F_MAP   = 1                     ; load the world map (camera, sprites as set)
F_SPACE = 2                     ; load the space map
F_PICT  = 3                     ; FINALE.CK1 on the screen
F_CAM   = 4                     ; x, y (pixels, words)
F_SHIP  = 5                     ; x, y (pixels, words)
F_SHAPE = 6                     ; sprite ($FF none)
F_MARK  = 7                     ; "?" or "!" over the ship ($FF none)
F_WAIT  = 8                     ; n updates
F_WIN   = 9                     ; DrawWindow x0, y0, x1, y1
F_TYPE  = 10                    ; TypeText "...", 0
F_PRINT = 11                    ; Print "...", 0
F_ERASE = 12                    ; EraseWindow (the picture's bottom half again)
F_PIC   = 13                    ; DrawPic number, column, pixel row
F_SND   = 14                    ; PlaySound
F_MOVE  = 15                    ; ship dx, dy, camera dx, dy, updates
F_VEC   = 16                    ; table: ship dx, dy per update, until dx + dy = 0
F_ALIGN = 17                    ; TILE_ALIGN(originx), keeping the old x
F_RESTX = 18                    ; the old x again
F_TEXT  = 19                    ; ShowText(endtext, 0, 22)

SH_MAPKEENL1 = 40
SH_SHIP1 = 115
SH_SHIP2 = 116
SH_POINT = 117
SH_QMARK = 118

fwait   dta 0
fmode   dta 0                   ; 0 commands, 1 MOVE, 2 VEC, 3 TYPE
fcnt    dta 0
fsx     dta a(0)                ; the ship (or map Keen), pixels
fsy     dta a(0)
fcx     dta a(0)                ; the camera, pixels
fcy     dta a(0)
fox     dta a(0)                ; F_ALIGN's x
fshape  dta 0
fmark   dta 0
fdx     dta 0, 0, 0, 0          ; MOVE: ship dx, dy, camera dx, dy
fvx     dta 0                   ; VEC: this step
fvy     dta 0

fin_init
        lda #<fin_script
        sta fget+1
        lda #>fin_script
        sta fget+2
        lda #0
        sta fwait
        sta fmode
        sta freq
        sta fnoren
        sta menter                  ; (still the level just left)
        sta done
        lda #$FF
        sta fshape
        sta fmark
        rts

; the next script byte
fget    lda $FFFF
        inc fget+1
        bne yfg_x
        inc fget+2
yfg_x   rts

fget16  jsr fget                    ; -> A (low), X (high)
        pha
        jsr fget
        tax
        pla
        rts

; start_level's ending part: the camera and sprites as the script set them
fin_setup
        jsr fin_cam
        jmp fin_spr

; camera (fcx, fcy) -> ox3, oy3, oxt, oyt
fin_cam lda #0
        sta ox3
        sta oy3
        lda fcx
        sta ox3+1
        lda fcx+1
        sta ox3+2
        lda fcy
        sta oy3+1
        lda fcy+1
        sta oy3+2
        TILEOF ox3
        sta oxt
        TILEOF oy3
        sta oyt
        rts

; the sprite list: the ship, and the mark 6 px right, 14 px up
fin_spr ldx #0
        lda fshape
        bmi yfs_m
        sta sps
        lda fsx
        sta spx_lo
        lda fsx+1
        sta spx_hi
        lda fsy
        sta spy_lo
        lda fsy+1
        sta spy_hi
        inx
yfs_m   lda fmark
        bmi yfs_x
        sta sps,x
        lda fsx
        clc
        adc #6
        sta spx_lo,x
        lda fsx+1
        adc #0
        sta spx_hi,x
        lda fsy
        sec
        sbc #14
        sta spy_lo,x
        lda fsy+1
        sbc #0
        sta spy_hi,x
        inx
yfs_x   stx nspr
        rts

; ---- once a game update --------------------------------------------------------
fin_logic
        lda fwait
        beq yfl_0
        dec fwait
        rts
yfl_0   lda fmode
        cmp #1
        jeq fm_step
        cmp #2
        jeq fv_step
        cmp #3
        jeq ft_step
fin_cmd jsr fget
        asl @
        tax
        lda fcmd+1,x
        pha
        lda fcmd,x
        pha
        rts                         ; (to the command)
fcmd    dta a(fc_end-1), a(fc_map-1), a(fc_space-1), a(fc_pict-1), a(fc_cam-1)
        dta a(fc_ship-1), a(fc_shape-1), a(fc_mark-1), a(fc_wait-1), a(fc_win-1)
        dta a(fc_type-1), a(fc_print-1), a(fc_erase-1), a(fc_pic-1), a(fc_snd-1)
        dta a(fc_move-1), a(fc_vec-1), a(fc_align-1), a(fc_restx-1), a(fc_text-1)

fc_end  lda #4
        sta freq
        rts
fc_map  lda #1
        bne yfc_ld
fc_space
        lda #2
yfc_ld  sta freq
        lda #0
        sta fnoren
        rts
fc_pict lda #3
        sta freq
        lda #1
        sta fnoren
        rts
fc_cam  jsr fget16
        sta fcx
        stx fcx+1
        jsr fget16
        sta fcy
        stx fcy+1
        jsr fin_cam
        jmp fin_cmd
fc_ship jsr fget16
        sta fsx
        stx fsx+1
        jsr fget16
        sta fsy
        stx fsy+1
        jsr fin_spr
        jmp fin_cmd
fc_shape
        jsr fget
        sta fshape
        jsr fin_spr
        jmp fin_cmd
fc_mark jsr fget
        sta fmark
        jsr fin_spr
        jmp fin_cmd
fc_wait jsr fget
        sec
        sbc #1
        sta fwait
        rts
fc_win  jsr fget
        sta wxl
        jsr fget
        sta wyl
        jsr fget
        sta wxh
        jsr fget
        sta wyh
        jsr wopen
        jsr wdraw
        lda #1
        sta fnoren
        jmp fin_cmd
fc_type lda #3
        sta fmode
        ; (falls through: the first character now)
ft_step jsr fget
        cmp #0
        bne yft_c
        sta fmode
        jmp fin_cmd
yft_c   jsr fchar
        lda #1                      ; WaitVBL(6) a character: 2 updates
        sta fwait
        rts
fc_print
        jsr fget
        cmp #0
        jeq fin_cmd
        jsr fchar
        jmp fc_print

; one character at sx, sy (10: the next line)
fchar   cmp #10
        bne yfh_c
        lda wleft
        sta vsx
        inc vsy
        rts
yfh_c   ldx vsx
        ldy vsy
        jsr wchar
        inc vsx
        rts

fc_erase
        lda #PN_FINALE2
        ldx #4
        ldy #100
        jsr wpic
        jmp fin_cmd
fc_pic  jsr fget
        pha
        jsr fget
        tax
        jsr fget
        tay
        pla
        jsr wpic
        jmp fin_cmd
fc_snd  jsr fget
        jsr play_snd
        jmp fin_cmd
fc_move ldx #0
yfm_l   jsr fget
        sta fdx,x
        inx
        cpx #4
        bne yfm_l
        jsr fget
        sta fcnt
        lda #1
        sta fmode
        lda #0
        sta fnoren
        ; (falls through: the first step now)
fm_step ldx #0                      ; ship x, y, then camera x, y
yfm_s   lda fdx,x
        jsr fadd
        inx
        cpx #4
        bne yfm_s
        jsr fin_cam
        jsr fin_spr
        dec fcnt
        bne yfm_x
        lda #0
        sta fmode
yfm_x   rts

; the signed byte A onto the word fsx/fsy/fcx/fcy (X = 0-3)
fadd    ldy fwrd,x
        clc
        adc fsx,y
        sta fsx,y
        lda fdx,x                   ; (sign)
        and #$80
        beq yfa_p
        lda #$FF
yfa_p   adc fsx+1,y
        sta fsx+1,y
        rts
fwrd    dta 0, 2, 4, 6              ; fsx, fsy, fcx, fcy (they follow each other)

fc_vec  jsr fget16
        sta fvp+1
        stx fvp+2
        lda #2
        sta fmode
        lda #0
        sta fnoren
        ; (falls through)
fv_step jsr fvget
        sta fdx
        sta fvx
        jsr fvget
        sta fdx+1
        sta fvy
        ldx #0
        lda fdx
        jsr fadd
        ldx #1
        lda fdx+1
        jsr fadd
        jsr fin_spr
        lda fvx                     ; dx + dy = 0: that was the last step
        clc
        adc fvy
        bne yfv_x
        sta fmode
yfv_x   rts
fvget
fvp     lda $FFFF
        inc fvp+1
        bne yfvg_x
        inc fvp+2
yfvg_x  rts

fc_align
        lda fcx
        sta fox
        lda fcx+1
        sta fox+1
        lda fcx
        and #$F0
        sta fcx
        jsr fin_cam
        lda #0
        sta fnoren
        lda #$FF                    ; (a full redraw: no window left over)
        sta ftx
        jmp fin_cmd
fc_restx
        lda fox
        sta fcx
        lda fox+1
        sta fcx+1
        jsr fin_cam
        jmp fin_cmd
fc_text lda #<end_data
        ldx #>end_data
        ldy #END_N
        sta vtxt
        stx vtxt+1
        sty vnl
        lda #END_L-20               ; (the last top line: 21 lines shown)
        ldx #22                     ; ShowText(endtext, 0, 22)
        jsr b_text
        jmp fin_cmd

; ---- DoFinale ----------------------------------------------------------------
fin_script
        dta F_CAM, a(3*16), a(35*16)
        dta F_SHIP, a(13*16), a(39*16), F_SHAPE, SH_MAPKEENL1
        dta F_MAP
        dta F_WAIT, 104                             ; WaitVBL(300)
        dta F_WIN, 5, 15, 42, 20
        dta F_TYPE, c'Commander Keen returns to the Bean-', 10
        dta c'with-Bacon Megarocket and quickly', 10
        dta c'replaces the missing parts. He must', 10
        dta c'get home before his parents do!', 10, 0
        dta F_WAIT, 83                              ; WaitVBL(240)
        dta F_CAM, a(0), a(0)                       ; space: the ship leaves Mars
        dta F_SHIP, a(100), a(80), F_SHAPE, SH_SHIP1
        dta F_SPACE
        dta F_VEC, a(fin_v1)
        dta F_MOVE, 3, 1, 0, 0, 21                  ; to Earth
        dta F_MOVE, 3, 1, 3, 1, 201                 ; ... and the screen scrolls
        dta F_MOVE, 0, 1, 0, 3, 20
        dta F_MOVE, 0, 1, 0, 0, 41
        dta F_WAIT, 7                               ; WaitVBL(20)
        dta F_MARK, SH_QMARK, F_WAIT, 31            ; ?
        dta F_MARK, $FF, F_SHAPE, SH_SHIP2
        dta F_MOVE, -2, 0, 0, 0, 51                 ; towards the Mothership
        dta F_MARK, SH_POINT, F_WAIT, 31            ; !
        dta F_MARK, $FF, F_SHAPE, SH_SHIP1
        dta F_VEC, a(fin_v3)                        ; back to Earth, landing
        dta F_WAIT, 21                              ; WaitVBL(60)
        dta F_ALIGN, F_WAIT, 1
        dta F_PICT                                  ; outside Billy's house
        dta F_WIN, 4, 15, 27, 19
        dta F_TYPE, c'Keen makes it home and', 10, c'rushes to beat his', 10, c'parents upstairs.', 0
        dta F_WAIT, 42, F_ERASE, F_WAIT, 21
        dta F_PIC, PN_WINDON, 14, 0, F_SND, S_CLICK, F_WAIT, 42
        dta F_PIC, PN_WINDOFF, 14, 0, F_SND, S_CLICK, F_WAIT, 104
        dta F_WIN, 4, 15, 27, 19
        dta F_TYPE, c'Shhh, honey...let',$27,c's', 10, c'see if little Billy', 10, c'is asleep.', 0
        dta F_WAIT, 62, F_ERASE, F_WAIT, 21
        dta F_PIC, PN_WINDON, 14, 0, F_SND, S_CLICK
        dta F_WIN, 4, 15, 27, 20
        dta F_TYPE, c'Billy...? Are you a--', 10, 0
        dta F_PRINT, c'WHAT IS THIS ONE-EYED', 10, c'GREEN THING IN YOUR', 10, c'ROOM!!!!???', 10, 0
        dta F_WAIT, 83, F_ERASE
        dta F_WIN, 4, 15, 27, 18
        dta F_TYPE, c'Aw, Mom, can',$27,c't I', 10, c'keep him?', 0
        dta F_WAIT, 62, F_ERASE
        dta F_WIN, 4, 15, 29, 19
        dta F_TYPE, c'Well, we',$27,c'll talk about', 10, c'that in the morning,', 10, c'son. You get some rest.', 0
        dta F_WAIT, 62, F_ERASE
        dta F_WIN, 4, 15, 27, 17
        dta F_TYPE, c'OK, Mom. Goodnight.', 0
        dta F_WAIT, 62
        dta F_WIN, 4, 15, 27, 17
        dta F_TYPE, c'Goodnight, dear.', 0
        dta F_WAIT, 62, F_ERASE, F_WAIT, 21
        dta F_PIC, PN_WINDOFF, 14, 0, F_SND, S_CLICK, F_WAIT, 104
        dta F_PIC, PN_WINDON, 14, 0
        dta F_WIN, 4, 15, 29, 21, F_SND, S_CLICK
        dta F_TYPE, c'But there is no sleep', 10, c'for Commander Keen! The', 10
        dta c'Vorticon Mothership', 10, c'looms above, ready to', 10, c'destroy Earth!', 0
        dta F_WAIT, 104
        dta F_RESTX, F_SHAPE, SH_SHIP2              ; back in space
        dta F_SPACE
        dta F_WAIT, 10                              ; WaitVBL(30)
        dta F_VEC, a(fin_v2)                        ; Earth to the Mothership
        dta F_SHAPE, SH_SHIP1, F_WAIT, 21           ; WaitVBL(60)
        dta F_WIN, 12, 3, 32, 5
        dta F_TYPE, c'TO BE CONTINUED....', 0
        dta F_WAIT, 139                             ; WaitVBL(400)
        dta F_ALIGN, F_WAIT, 1
        dta F_SND, S_KEENSLEFT, F_WAIT, 1
        dta F_TEXT
        dta F_END

fin_v1  dta 0,-3, 0,-3, 0,-3, 0,-3, 0,-3, 0,-3, 0,-3, 0,-3, 0,-3, 0,-3, 3,-3
fin_v2  dta -3,-3, -3,-3, -3,-3, -3,-3, -3,-3, -3,-3, -3,-3, -3,-3
        dta -3,-2, -3,-2, -3,-2, -3,-2, -3,-2, -3,-2, -3,-2, -3,-2
        dta -3,-1, -3,-1, -3,-1, -3,-1, -3,-1, -3,-1, -3,-1, -3,-1
        dta -3,0, -3,0, -3,0, -3,0, -3,0, -3,0, -3,0
        dta -3,1, -3,1, -3,2, -3,2, -4,2, -4,2, -4,2, -4,2, -4,3, -3,3
fin_v3  dta 3,-1, 3,-1, 3,-2, 3,-2, 3,-2, 3,-2, 3,-2, 3,-2
        dta 3,0, 3,0, 3,0, 3,0, 3,0, 3,0, 3,0
        dta 3,1, 3,1, 3,1, 3,1, 3,1, 3,1, 3,1, 3,1
        dta 3,2, 3,2, 3,2, 3,2, 3,2, 3,2, 3,2, 3,2
        dta 2,2, 1,2, 1,2, 1,2, 1,2, 1,2, 1,2, 1,2, 0,0
