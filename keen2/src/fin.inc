; ===========================================================================
;  fin.inc - Milestone 6: the two endings (map bank)
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEEN2ACT.C DoFinale
;  and TheEarthExplodes, KEENDEMO.C TypeText.
;    fin_good  all eight cities saved: the flight home, the Vorticon ship,
;              FINALE.CK2 and the talk with Mom, then the end text
;    fin_boom  a Tantalus Ray fired, or no Keens left: the shot flies to Earth
;
;  The original is a list of steps, each one RF_Refresh (one update at 6
;  tics, like the game) or a WaitVBL (70 Hz: n VBLs = n * 0.35 updates
;  here). It is written as a script: fin_logic runs once a game update and
;  carries on until a step needs an update to pass. Loading a map or the
;  picture is the main program's job (freq, screens.inc fin_req).
;  Esc leaves a flight, as in the original.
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
F_FULL  = 16                    ; RF_ForceRefresh: windows and pictures go away
F_PATH  = 17                    ; table of x, y (words), steps, ship at + x, y, shape, 1: two shapes
F_CLR   = 18                    ; EraseWin: the window's area in blanks
F_TEXT  = 19                    ; ShowText(endtext, 0, 22)
F_BOOM  = 20                    ; the Earth blows up (60 updates)

SHF_SHOT  = 58                   ; TANTALUS1
SHF_FIRE  = 60                   ; FIREARTH1-4
SHF_CHUNK = 64                   ; EARTHCHUNK1-4
SHF_LIL   = 68                   ; LILCHUNK1-4
SHF_LAME  = 72                   ; LAMESHIP
SHF_SHIP  = 132                  ; SMALLSHIPR
SPACE_T  = 32                   ; lvtab+: tile 155, empty space (space map)

fwait   dta 0
fmode   dta 0                   ; 0 commands, 1 MOVE, 2 PATH, 3 TYPE, 4 BOOM
fcnt    dta 0
fsx     dta a(0)                ; the ship (or map Keen), pixels
fsy     dta a(0)
fcx     dta a(0)                ; the camera, pixels
fcy     dta a(0)
fox     dta a(0)                ; F_ALIGN's x
fshape  dta 0
fmark   dta 0
fdx     dta 0, 0, 0, 0          ; MOVE: ship dx, dy, camera dx, dy
fbx     dta a(0), a(0)          ; PATH: the ship from the camera
falt    dta 0                   ; PATH: 1 = shapes n, n + 1 in turn
fpn     dta 0                   ; PATH, BOOM: step
fesc    dta 0                   ; Esc was pressed

fin_init
        ldx finsel                  ; 0 fin_good, 1 fin_boom
        lda fin_lo,x
        sta fget+1
        lda fin_hi,x
        sta fget+2
        lda #0
        sta fesc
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

; the sprite list: the ship, and the mark 6 px right, 14 px up
fin_spr ldx #0
        lda fshape                  ; ($FF: none; the ship is 132)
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
        jeq fp_step
        cmp #3
        jeq ft_step
        cmp #4
        jeq fb_step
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
        dta a(fc_move-1), a(fc_full-1), a(fc_path-1), a(fc_clr-1), a(fc_text-1)
        dta a(fc_boom-1)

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
fc_clr  ldx wxl
ycl_l   stx wc
        lda wyl
        sta wr
ycl_r   lda #' '
        ldx wc
        ldy wr
        jsr wchar
        lda wr
        inc wr
        cmp wyh
        bcc ycl_r
        ldx wc
        inx
        cpx wxh
        bcc ycl_l
        beq ycl_l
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

; ---- PATH: camera = table entry, ship = that + (fbx) -----------------------------
fc_path jsr fget16
        sta fvp+1
        stx fvp+2
        jsr fget
        sta fcnt
        ldx #0
ypa_a   jsr fget
        sta fbx,x
        inx
        cpx #4
        bne ypa_a
        jsr fget
        sta fshape
        jsr fget
        sta falt
        lda #0
        sta fpn
        sta fnoren
        lda #2
        sta fmode
        ; (falls through: the first step now)
fp_step lda fesc                    ; Esc: straight to the high scores
        beq ypa_go
        jmp fc_end
ypa_go  ldx #0
ypa_t   jsr fvget
        sta fcx,x
        inx
        cpx #4
        bne ypa_t
        ldx #0                      ; ship x, then y
ypa_s   lda fcx,x
        clc
        adc fbx,x
        sta fsx,x
        lda fcx+1,x
        adc fbx+1,x
        sta fsx+1,x
        inx
        inx
        cpx #4
        bne ypa_s
        lda falt
        beq ypa_n
        lda fpn
        and #1
        pha                         ; shapes n, n+1, n, ...
        beq ypa_e
        inc fshape
ypa_e   jsr fin_cam
        jsr fin_spr
        pla
        beq ypa_c
        dec fshape
        jmp ypa_c
ypa_n   jsr fin_cam
        jsr fin_spr
ypa_c   inc fpn
        dec fcnt
        bne ypa_x
        lda #0
        sta fmode
ypa_x   rts
fvget
fvp     lda $FFFF
        inc fvp+1
        bne yfvg_x
        inc fvp+2
yfvg_x  rts

fc_full lda #0
        sta fnoren
        sta winup
        lda #$FF                    ; (a full redraw: no window left over)
        sta ftx
        jmp fin_cmd

; ---- BOOM: TheEarthExplodes' 60 pictures. The Earth is the 3 x 3 tiles at
; (47, 22); fpn = n. Distances in pixels: 10 and 5 a step for the small
; chunks (from n = 15), 8 for the big ones (from n = 20).
EAX = 47*16
EAY = 22*16
fc_boom lda #0
        sta fpn
        sta fnoren
        lda #4
        sta fmode
        ; (falls through)
fb_step lda #0
        sta nspr
        lda fpn
        cmp #20
        bne ybo_1
        ldx #8                      ; the Earth's tiles go
ybo_t   stx fdx
        lda fbt_x,x
        sta ctx
        ldy fbt_y,x
        lda lvtab+SPACE_T
        jsr msettile
        ldx fdx
        dex
        bpl ybo_t
ybo_1   lda fpn                     ; (n / 2) % 4
        lsr @
        and #3
        sta fdx+1
        lda fpn
        sec
        sbc #15
        jcc ybo_f
        sta fdx+2                   ; k = n - 15
        asl @                       ; 5k (up to 220) and 10k (up to 440)
        asl @
        adc fdx+2
        sta foff                    ; foff: word 0 = 5k
        asl @
        sta foff+4                  ;       word 2 = 10k
        lda #0
        sta foff+1
        rol @
        sta foff+5
        lda #0
        sta foff+8                  ;       word 4 = 8(n - 20)
        sta foff+9
        lda fpn
        sec
        sbc #20
        bcc ybo_2
        asl @                       ; (up to 39 * 8 = 312)
        asl @
        asl @
        sta foff+8
        lda #0
        rol @
        sta foff+9
ybo_2   ldx #0                      ; each distance d -> -d and d + 16
ybo_n   lda foff,x
        clc
        adc #16
        sta foff+2,x
        lda foff+1,x
        adc #0
        sta foff+3,x
        lda #0
        sec
        sbc foff,x
        sta foff,x
        lda #0
        sbc foff+1,x
        sta foff+1,x
        txa
        clc
        adc #4
        tax
        cpx #12
        bne ybo_n
        ldx #0                      ; 8 small chunks, then 4 big ones
ybo_c   stx fdx
        lda #SHF_LIL
        cpx #8
        bcc ybo_c1
        lda fpn
        cmp #20
        bcc ybo_f
        lda #SHF_CHUNK
ybo_c1  clc
        adc fdx+1
        ldy nspr
        sta sps,y
        lda fbc_y,x
        pha
        lda fbc_x,x
        tax
        lda #<EAX
        clc
        adc foff,x
        sta spx_lo,y
        lda #>EAX
        adc foff+1,x
        sta spx_hi,y
        pla
        tax
        lda #<EAY
        clc
        adc foff,x
        sta spy_lo,y
        lda #>EAY
        adc foff+1,x
        sta spy_hi,y
        inc nspr
        ldx fdx
        inx
        cpx #12
        bne ybo_c
ybo_f   ldx #0                      ; nine fires, one every two steps
ybo_e   txa
        asl @
        sta fdx+2
        lda fpn
        sec
        sbc fdx+2
        bcc ybo_g                   ; not yet (nor the later ones)
        cmp #22
        bcs ybo_en                  ; burnt out
        lsr @
        tay
        lda fbe_f,y
        clc
        adc #SHF_FIRE
        ldy nspr
        sta sps,y
        lda fbe_x,x
        clc
        adc #<EAX
        sta spx_lo,y
        lda #>EAX
        adc #0
        sta spx_hi,y
        lda fbe_y,x
        clc
        adc #<EAY
        sta spy_lo,y
        lda #>EAY
        adc #0
        sta spy_hi,y
        inc nspr
ybo_en  inx
        cpx #9
        bne ybo_e
ybo_g   inc fpn
        lda fpn
        cmp #60
        bne ybo_x
        lda #0
        sta fmode
ybo_x   rts
foff    .ds 12
fbt_x   dta 47,48,49,47,48,49,47,48,49
fbt_y   dta 22,22,22,23,23,23,24,24,24
fbc_x   dta 0,2,0,2, 4,6,4,6, 8,10,8,10
fbc_y   dta 4,4,6,6, 0,0,2,2, 8,8,10,10
fbe_f   dta 0,1,2,3,2,3,2,3,2,1,0    ; explFrames, every entry twice
fbe_x   dta 16,8,24,8,24,0,16,16,32
fbe_y   dta 16,8,8,24,24,16,0,32,16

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

fin_lo  dta <fin_good, <fin_boom
fin_hi  dta >fin_good, >fin_boom

; ---- TheEarthExplodes ----------------------------------------------------------
fin_boom
        dta F_CAM, a(0), a(0), F_SHAPE, $FF
        dta F_SPACE
        dta F_WAIT, 42                              ; WaitVBL(120)
        dta F_SND, S_TANKFIRE
        dta F_PATH, a(fin_p1), 21, a(6*16), a(5*16), SHF_SHOT, 1
        dta F_SND, S_EARTHPOW
        dta F_BOOM
        dta F_END

; ---- DoFinale ----------------------------------------------------------------
fin_good
        dta F_CAM, a(0), a(0)
        dta F_SHIP, a(7*16), a(3*16), F_SHAPE, SHF_SHIP
        dta F_SPACE
        dta F_WAIT, 1
        dta F_WIN, 4, 17, 36, 24
        dta F_TYPE, c'After disabling the weaponry of', 10
        dta c'the Vorticon Mothership, Billy', 10
        dta c'heads for earth.  Even great', 10
        dta c'space heroes need a nap after', 10
        dta c'defeating a vicious horde', 10
        dta c'of violence-bent aliens!', 0
        dta F_WAIT, 104                             ; WaitVBL(300)
        dta F_FULL
        dta F_PATH, a(fin_p2), 121, a(7*16), a(3*16), SHF_SHIP, 0
        dta F_WAIT, 42                              ; WaitVBL(120)
        dta F_CAM, a(0), a(12*16)                   ; the Vorticon ship
        dta F_SHIP, a(10*16), a(17*16), F_SHAPE, SHF_LAME
        dta F_FULL, F_WAIT, 1
        dta F_WIN, 4, 17, 36, 24
        dta F_TYPE, c'The Vorticon ship limps back', 10
        dta c'toward Vorticon VI to tell of  ', 10
        dta c'their defeat at the hands of', 10
        dta c'Commander Keen.  The Grand', 10
        dta c'Intellect will not be pleased.', 10, 0
        dta F_WAIT, 42
        dta F_FULL
        dta F_MOVE, -1, -1, 0, 0, 120
        dta F_PICT                                  ; FINALE.CK2
        dta F_WIN, 4, 18, 29, 22
        dta F_TYPE, c'Wake up, Billy.  It', 10
        dta c'Snowed last night!', 10
        dta c'There',$27,c's no school!', 0
        dta F_WAIT, 42, F_CLR
        dta F_WIN, 4, 16, 29, 24
        dta F_TYPE, c'Wonderful, Mother.  That', 10
        dta c'will give me time to rid', 10
        dta c'the Galaxy of the', 10
        dta c'Vorticon menace and', 10
        dta c'discover the secret of', 10
        dta c'the mysterious Grand', 10
        dta c'Intellect!', 10, 0
        dta F_WAIT, 42, F_CLR
        dta F_WIN, 4, 18, 29, 23
        dta F_TYPE, c'Ok, hon, but you',$27,c'd', 10
        dta c'better have a nourishing', 10
        dta c'vitamin fortified bowl', 10
        dta c'of Sugar Stoopies first.', 10, 0
        dta F_WAIT, 42, F_CLR
        dta F_WIN, 4, 18, 16, 20
        dta F_TYPE, c'Ok, mom...', 0
        dta F_WAIT, 42, F_CLR
        dta F_WIN, 12, 3, 32, 5
        dta F_TYPE, c'TO BE CONTINUED....', 0
        dta F_WAIT, 139                             ; WaitVBL(400)
        dta F_FULL, F_WAIT, 1
        dta F_SND, S_KEENSLEFT, F_WAIT, 1
        dta F_TEXT
        dta F_END

; the camera on the two flights: i * 41 * 17 tiles / 20, i * 648 * 312 pixels / 120
fin_p1  dta a(0), a(0)
        .rept 20
        dta a([#+1]*656/20), a([#+1]*272/20)
        .endr
fin_p2  dta a(0), a(0)
        .rept 120
        dta a([#+1]*648/120), a([#+1]*312/120)
        .endr
