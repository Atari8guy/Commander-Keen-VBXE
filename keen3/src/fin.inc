; ===========================================================================
;  fin.inc - the script player (map bank): Mortimer's talk (M4), the ending (M6)
;
;  From the reconstructed Keen 3 v1.31 source (GPL v2): KEEN3ACT.C
;  BossLevelIntro, PhotoFlash and DoFinale, KEENDEMO.C TypeText.
;
;  The original is a list of steps, each one RF_Refresh (one update at 6
;  tics, like the game) or a WaitVBL (70 Hz: n VBLs = n * 0.35 updates
;  here). It is written as a script (boss_data, fin_data: mkimage.py puts the
;  texts of the player's own KEEN3.EXE into them): fin_logic runs once a game
;  update and carries on until a step needs an update to pass. Loading a map
;  or the picture is the main program's job (freq, screens.inc fin_req).
; ===========================================================================
F_END   = 0                     ; the end: CheckHighScore, the title
F_SPACE = 1                     ; load the ending's map
F_PICT  = 2                     ; FINALE.CK3 on the screen
F_CAM   = 3                     ; x, y (pixels, words)
F_SHIP  = 4                     ; the Vorticon's x, y (pixels, words)
F_SHAPE = 5                     ; his sprite ($FF none)
F_MARK  = 6                     ; Keen's, 24 px right and 8 px down of it ($FF none)
F_WAIT  = 7                     ; n updates
F_WIN   = 8                     ; DrawWindow x0, y0, x1, y1
F_TYPE  = 9                     ; TypeText "...", 0
F_PRINT = 10                    ; Print "...", 0
F_SND   = 11                    ; PlaySound
F_FULL  = 12                    ; RF_ForceRefresh: windows and pictures go away
F_TEXT  = 13                    ; ShowText(endtext, 0, 22)
F_PLAY  = 14                    ; back to the game (Mortimer has finished)
F_TILE  = 15                    ; SETTILE x, y, n (tile lvtab+32+n)
F_FLASH = 16                    ; PhotoFlash: 24 the bright colours, 0 the normal ones
F_KEY   = 17                    ; Get: the ball, until a key or button

SHF_VORT = 67                   ; GRUNTRIGHT1
SHF_KEEN = 0                    ; KEENWALKR1
FIN_T   = 32                    ; lvtab+: the guests' tiles, with and without a flash

fwait   dta 0
fmode   dta 0                   ; 0 commands, 3 TYPE
fsx     dta a(0)                ; the Vorticon, pixels
fsy     dta a(0)
fcx     dta a(0)                ; the camera, pixels
fcy     dta a(0)
fshape  dta 0
fmark   dta 0
fesc    dta 0                   ; Esc was pressed
bossf   dta 0                   ; Mortimer talks: 1 button still held, 2 it skips

fin_init
        lda #<fin_data
        sta fget+1
        lda #>fin_data
        sta fget+2
        lda #0
        sta fesc
        sta fwait
        sta fmode
        sta freq
        sta fnoren
        sta bossf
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

fin_esc lda #1
        sta fesc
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

; the sprite list: the Vorticon, and Keen 24 px right, 8 px down
fin_spr ldx #0
        lda fshape                  ; ($FF: none)
        cmp #$FF
        beq yfs_m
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
        adc #24
        sta spx_lo,x
        lda fsx+1
        adc #0
        sta spx_hi,x
        lda fsy
        clc
        adc #8
        sta spy_lo,x
        lda fsy+1
        adc #0
        sta spy_hi,x
        inx
yfs_x   stx nspr
        rts

; ---- once a game update --------------------------------------------------------
fin_logic
        lda menter                  ; ($FF: level 16 has just started)
        jmi boss_init
        lda bossf
        beq yfl_1
        lda fesc                    ; Esc, Space or a button: into the game
        jne fc_play
        jsr wbtn
        bcs yfl_b
        lda SKSTAT
        and #4
        bne yfl_2
        lda KBCODE
        cmp #$21
        bne yfl_2
yfl_b   lda bossf                   ; (held since before the talk: not yet)
        cmp #2
        jeq fc_play
        bne yfl_1
yfl_2   lda #2
        sta bossf
yfl_1   lda fwait
        beq yfl_0
        dec fwait
        rts
yfl_0   lda fmode
        jne ft_step
fin_cmd jsr fget
        asl @
        tax
        lda fcmd+1,x
        pha
        lda fcmd,x
        pha
        rts                         ; (to the command)
fcmd    dta a(fc_end-1), a(fc_space-1), a(fc_pict-1), a(fc_cam-1), a(fc_ship-1)
        dta a(fc_shape-1), a(fc_mark-1), a(fc_wait-1), a(fc_win-1), a(fc_type-1)
        dta a(fc_print-1), a(fc_snd-1), a(fc_full-1), a(fc_text-1), a(fc_play-1)
        dta a(fc_tile-1), a(fc_flash-1), a(fc_key-1)

boss_init
        lda #<boss_data
        sta fget+1
        lda #>boss_data
        sta fget+2
        lda #0
        sta fesc
        sta fwait
        sta fmode
        sta menter
        lda #1
        sta bossf
        jmp fin_cmd
fc_play jsr wrelease
        lda #0
        sta mapmode
        sta fnoren
        sta winup
        lda #$FF
        sta ftx
        rts

fc_end  lda #4
        sta freq
        rts
fc_space
        lda #2
        sta freq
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

fc_snd  jsr fget
        jsr play_snd
        jmp fin_cmd
fc_full lda #0
        sta fnoren
        sta winup
        lda #$FF                    ; (a full redraw: no window left over)
        sta ftx
        jmp fin_cmd

fc_tile jsr fget
        sta ctx
        jsr fget
        pha
        jsr fget
        tax
        pla
        tay
        lda lvtab+FIN_T,x
        jsr msettile
        jmp fin_cmd

; PhotoFlash: EGA colours 0-7 (and 16, the sprites' black) as 8-15, or back
fc_flash
        jsr fget
        tax
        lda #0
        ldy #VB_CSEL
        sta (vbx),y
yph_l   ldy #VB_CR
        lda ega_pal,x
        sta (vbx),y
        iny
        lda ega_pal+1,x
        sta (vbx),y
        iny
        lda ega_pal+2,x
        sta (vbx),y
        inx
        inx
        inx
        cpx #24
        beq yph_16
        cpx #48
        bne yph_n
yph_16  txa                         ; all 8: now colour 16 = colour 0 or 8 again
        sec
        sbc #24
        tax
        lda #16
        bne yph_s2
yph_n   jmp yph_l
yph_s2  ldy #VB_CSEL
        sta (vbx),y
        ldy #VB_CR
        lda ega_pal,x
        sta (vbx),y
        iny
        lda ega_pal+1,x
        sta (vbx),y
        iny
        lda ega_pal+2,x
        sta (vbx),y
        jmp fin_cmd

fc_key  jsr wrelease
        jsr wcur
        jsr wrelease
        jmp fin_cmd

fc_text lda #<end_data
        ldx #>end_data
        ldy #END_N
        sta vtxt
        stx vtxt+1
        sty vnl
        lda #END_L-20               ; (the last top line: 21 lines shown)
        ldx #22                     ; ShowText(endtext, 0, 22)
        lda #S_KEENSLEFT
        jsr play_snd
        lda #S_MORTIMER             ; (when that has ended)
        sta endsnd
        jsr b_text
        lda #0
        sta endsnd
        jmp fin_cmd
endsnd  dta 0
