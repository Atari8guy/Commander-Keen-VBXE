; ===========================================================================
;  keengame.inc - Milestone 2: Keen walks, jumps, falls and collides
;
;  Ported from K1n9_Duk3's reconstructed Keen 3 v1.31 source (GPL v2):
;  KEENACTS.C  KeenWalk, KeenStartJump, KeenJump, AccelerateX, DoGravity,
;              MoveObon, ClipMoveObon, PlayerCheckMapBorders, ScrollScreen
;  KEEN3ACT.C  LoadLevel (start position)   KEENMAIN.C  ReadLevel (bounds)
;
;  Positions are global units (1 pixel = 256, 1 tile = 4096), 24-bit.
;  The original runs at tics = 6 per update on any fast machine (MINTICS);
;  the per-tic loops below are fixed at 6. Updates are paced by a tic
;  accumulator: 145.6 Hz timer / 6 = 24.3 updates per second.
; ===========================================================================

TICS        = 6
TICACC_STEP = TICS*256
BLOCK_LEFT  = 1
BLOCK_DOWN  = 2
BLOCK_RIGHT = 4
BLOCK_UP    = 8
T_WALK      = 0
T_START     = 1
T_JUMP      = 2
SH_WALKR1   = 0
SH_WALKL1   = 4
SH_JUMPR1   = 8
SH_JUMPR6   = 13
SH_JUMPL1   = 14
SH_JUMPL6   = 19
DIR_UP      = 1
DIR_DOWN    = 2
DIR_LEFT    = 4             ; cdir bits = inverted STICK0
DIR_RIGHT   = 8
FL_NORTH    = 3             ; wall flag bits (ck1vbxe.py)
FL_EAST     = 4
FL_SOUTH    = 8
FL_WEST     = 16
VR_SLIST    = $003300       ; edge + Keen list, up to $3FFF (158 BCBs)
TRAILER     = NTILES*BCB_SIZE

; ---- 24-bit += signed 16 (clobbers A, X) -----------------------------------
.macro ADD24S
        lda :1
        clc
        adc :2
        sta :1
        lda :1+1
        adc :2+1
        sta :1+1
        ldx #0
        lda :2+1
        bpl *+3
        dex
        txa
        adc :1+2
        sta :1+2
.endm

; ---- 24-bit -= unsigned 16 ---------------------------------------------------
.macro SUB24U
        lda :1
        sec
        sbc :2
        sta :1
        lda :1+1
        sbc :2+1
        sta :1+1
        lda :1+2
        sbc #0
        sta :1+2
.endm

; ---- 24-bit += unsigned 16 ---------------------------------------------------
.macro ADD24U
        lda :1
        clc
        adc :2
        sta :1
        lda :1+1
        adc :2+1
        sta :1+1
        lda :1+2
        adc #0
        sta :1+2
.endm

; ---- A = tile number of a 24-bit global value (bits 12..19) ---------------
.macro TILEOF
        lda :1+1
        lsr @
        lsr @
        lsr @
        lsr @
        sta ttmp
        lda :1+2
        asl @
        asl @
        asl @
        asl @
        ora ttmp
.endm

; ---- 24-bit copy -------------------------------------------------------------
.macro COPY24
        lda :2
        sta :1
        lda :2+1
        sta :1+1
        lda :2+2
        sta :1+2
.endm

; ===========================================================================
;  per-frame driver
; ===========================================================================
game_frame
        lda mapmode                 ; back on the map after a death: Keens left
        beq gf_s
        lda showlv
        beq gf_s
        lda #0
        sta showlv
        jsr show_lives
gf_s    lda lfail                   ; bad data that stays bad
        beq gf_s0
        jsr bad_data
gf_s0
        jsr snd_svc                 ; a sound asked for: start it
        jsr read_ctrl               ; controls, sampled every frame
        lda ticacc
        clc
        adc ticadd
        sta ticacc
        lda ticacc+1
        adc ticadd+1
        sta ticacc+1
        cmp #>TICACC_STEP           ; >= 6 tics banked?
        jcc gf_idle
        sbc #>TICACC_STEP
        sta ticacc+1
        lda cdir_in
        sta cdir
        lda btn_in
        sta btn1
        lda btn2_in
        sta btn2
        ldx #<logic                 ; logic runs in the extended bank
        ldy #>logic
        lda mapmode
        beq gf_l
        cmp #3
        bne gf_wm
        ldx #<fin_logic             ; the ending's script (bank 1)
        ldy #>fin_logic
        jsr far_call1
        jsr fin_req
        jmp gf_c
gf_wm   ldx #<map_logic             ; (the world map's loop, bank 1)
        ldy #>map_logic
        jsr far_call1
        jmp gf_c
gf_l    jsr far_call
gf_c
        inc gticks
        bne gf_0
        inc gticks+1
gf_0    lda mapmode
        jeq gf_lv
        lda menter                  ; the world map: into a level?
        jeq gf_1
        tax
        dex
        cpx #16                     ; (never the map itself as a level)
        jcs gf_bad
        lda leveldone,x
        jne gf_1                    ; done already: nothing happens
        stx menter
        lda #S_WLDENTER
        jsr play_snd
        ldx #<set_slot0x            ; objlist[0].x = map Keen's (spawn quirk)
        ldy #>set_slot0x
        jsr far_call
        COPY24 wkx, kx              ; where Keen and the camera were
        COPY24 wky, ky
        COPY24 wox, ox3
        COPY24 woy, oy3
        lda menter
        jsr load_level
        clc
        rts
gf_bad
        jmp gf_1
gf_lv   lda gone
        ora done
        jeq gf_1
        jsr level_over              ; died or got through: next start
        clc
        rts
gf_1    lda fnoren                  ; the ending: a window or picture is up
        bne gf_x
        jsr render
        inc lticks
        jne gf_x
        inc lticks+1
gf_x    clc
        rts
gf_idle jsr late_idle
        sec                         ; C=1: quiet frame (status line work)
        rts

; joystick + buttons for the chosen scheme -> cdir_in, btn_in, btn2_in
;   0: fire = jump, Space = pogo, both = shoot (Ctrl / Alt in the original)
;   1: joystick only: fire = jump, up + fire = pogo, down + fire = shoot
;   2: Joy2B+: fire = jump, button 2 = pogo, button 3 = shoot
read_ctrl
        lda STICK0
        eor #15
        and #15
        sta cdir_in
        lda STRIG0
        eor #1
        and #1
        sta btn_in
        lda #0
        sta btn2_in
        lda scheme
        beq rc_0
        cmp #1
        beq rc_1
        lda PADDL0                  ; Joy2B+: a pressed button reads low
        cmp #128
        bcs rc_2a
        lda #1
        sta btn2_in
rc_2a   lda PADDL1
        cmp #128
        bcs rc_x
        lda #1
        sta btn_in
        sta btn2_in
rc_x    rts
rc_0    lda SKSTAT                  ; Space held?
        and #4
        bne rc_x
        lda KBCODE
        and #$3F
        cmp #$21
        bne rc_x
        lda #1
        sta btn2_in
        rts
rc_1    lda btn_in
        beq rc_x
        lda cdir_in
        cmp #DIR_UP                 ; straight up + fire: pogo only
        bne rc_1a
        lda #0
        sta btn_in
        lda #1
        sta btn2_in
        rts
rc_1a   cmp #DIR_DOWN               ; straight down + fire: both (shoot)
        bne rc_x
        lda #1
        sta btn2_in
        rts

; ===========================================================================
;  drawing
; ===========================================================================
; camera and Keen in pixels, tile origin, Keen relative to that origin
view_calc
        lda ox3+1
        sta sx
        lda ox3+2
        sta sx+1
        lda oy3+1
        sta sy
        lda oy3+2
        sta sy+1
        lda sx+1                    ; tx = sx / 16
        sta tmp
        lda sx
        lsr tmp
        ror @
        lsr tmp
        ror @
        lsr tmp
        ror @
        lsr tmp
        ror @
        sta tx
        lda sy+1
        sta tmp
        lda sy
        lsr tmp
        ror @
        lsr tmp
        ror @
        lsr tmp
        ror @
        lsr tmp
        ror @
        sta ty
        rts

; ---- the row window (level 15): slide it until WRAP_UP rows above the camera
; are in it. Everything that reads the map stays within 18 rows of the camera.
; A row that leaves goes back to VRAM first, with whatever changed in it.
row_slide
        lda ty                      ; first row wanted: ty - WRAP_UP, 0 .. H + 4 - WRAP_N
        sec
        sbc #WRAP_UP
        bcs rw_1
        lda #0
rw_1    sta wrow
        lda lvh
        sec
        sbc #WRAP_N-4
        cmp wrow
        bcs rw_2
        sta wrow
rw_2    lda wtop
        cmp wrow
        beq rw_x
        bcs rw_up
        inc wtop                    ; down: its first row out, the next one in
        ldx #WRAP_N
        jsr row_swap
        jmp rw_2
rw_up   dec wtop                    ; up: its last row out, the one before it in
        lda wtop
        clc
        adc #WRAP_N
        ldx #<-WRAP_N
        jsr row_swap
        jmp rw_2
rw_x    jmp bank0

; row A -> VRAM, row A + X (80 rows away, the same place in RAM) -> RAM
row_swap
        stx tmp
        pha
        clc
        adc tmp
        jsr row_ptr
        lda dst                     ; (the new row's place in the window)
        sta lp
        lda dst+1
        sta lp+1
        pla
        jsr row_ptr
        ldy #127
rs_l    lda (src),y
        sta (dst),y
        lda (lp),y
        sta (src),y
        dey
        bpl rs_l
        rts

; row A: src = its place in RAM, dst = in VRAM, through the window
row_ptr tax
        lda rowlo,x
        sta src
        lda rowhi,x
        sta src+1
        txa                         ; VR_MAP + row * 128
        lsr @
        ora #>VR_MAP
        sta va+1
        lda #0
        ror @
        sta va
        lda #^VR_MAP
        sta va+2
        jmp vwin

mul16   sta m16                     ; m16 = A * 16
        lda #0
        sta m16+1
        asl m16
        rol m16+1
        asl m16
        rol m16+1
        asl m16
        rol m16+1
        asl m16
        rol m16+1
        rts

; ---------------------------------------------------------------------------
;  draw the new frame
;
;  The screen is one buffer whose origin (gbase) drifts through VRAM. When the
;  camera crosses a tile, gbase moves by 16 bytes (a column) or by 5376 (a
;  tile row) and only the new edge is drawn: it lands in memory that just
;  scrolled out of view, so nothing visible is disturbed. The edge tiles,
;  the tiles under Keen's old position and Keen himself go in one blitter list
;  that the VBI starts right after it moves the overlay. Ordered top row first,
;  then the column, then Keen, then the bottom row, each part finishes before
;  the beam reaches it. A full redraw (lists A/B) is only needed at a level
;  start or when gbase would leave the buffer area.
; ---------------------------------------------------------------------------
render  jsr view_calc
        lda lvtab+LV_WRAP           ; a map with a row window
        beq render_go
        jsr row_slide
render_go
        lda pend                    ; the VBI must have taken the last request
        bne render_go
        ldy #VB_BLITTER             ; and finished (it is rewritten below)
rg_w    lda (vbx),y
        bne rg_w
        jsr anim_update             ; new animation frame: tmid/thi updated
        lda #0
        rol @
        sta animch
        lda RTCLOK+2                ; CPU time of this render -> status P
        sta t0c
        lda VCOUNT
        sta t0v
        lda #0
        sta sbuf
        lda ftx
        cmp #$FF
        bne rn_0
        jmp pick_end                ; a full redraw asked for (level start, window gone)
rn_0    lda tx
        sec
        sbc ftx
        sta dtx
        lda ty
        sec
        sbc fty
        sta dty
        ora dtx
        bne rn_1
        jmp touch_up                ; same tile origin
rn_1    lda dtx                     ; more than one tile at once: full redraw
        clc
        adc #1
        cmp #3
        jcs rn_far
        lda dty
        clc
        adc #1
        cmp #3
        jcs rn_far
        COPY24 ng, gbase            ; ng = gbase + dtx*16 + dty*5376
        lda dtx
        jeq rg_y
        jmi rg_xm
        lda #<16
        sta hv
        lda #>16
        sta hv+1
        ADD24U ng, hv
        jmp rg_y
rg_xm   lda #<16
        sta hv
        lda #>16
        sta hv+1
        SUB24U ng, hv
rg_y    lda dty
        jeq rg_c
        jmi rg_ym
        lda #<$1500
        sta hv
        lda #>$1500
        sta hv+1
        ADD24U ng, hv
        jmp rg_c
rg_ym   lda #<$1500
        sta hv
        lda #>$1500
        sta hv+1
        SUB24U ng, hv
rg_c    lda ng                      ; below the area: redraw at the top end (B)
        cmp #<VR_BUFA
        lda ng+1
        sbc #>VR_BUFA
        lda ng+2
        sbc #^VR_BUFA
        bcs rg_c2
        lda #1
        sta rlist
        jmp rn_full
rg_c2   lda #<VR_BUFB               ; above it: redraw at the bottom end (A)
        cmp ng
        lda #>VR_BUFB
        sbc ng+1
        lda #^VR_BUFB
        sbc ng+2
        bcs rn_edge
        lda #0
        sta rlist
        jmp rn_full

; a full redraw: into the end of the area that the screen shown now (gbase
; .. +$12600) doesn't overlap, so it is never drawn over while it is seen
pick_end
        lda gbase+1                 ; past list A's region: A is free
        cmp #>(VR_BUFA+$12600)
        lda gbase+2
        sbc #^(VR_BUFA+$12600)
        bcs pe_a
        lda #>(VR_BUFB-$12600)      ; short of list B's region: B is free
        cmp gbase+1
        lda #^(VR_BUFB-$12600)
        sbc gbase+2
        bcs pe_b
        ; (over both: the far end, as before)
rn_far  lda gbase+1                 ; whichever end the screen is not near
        cmp #>((VR_BUFA+VR_BUFB)/2)
        lda gbase+2
        sbc #^((VR_BUFA+VR_BUFB)/2)
        lda #0
        bcs rf_1
        lda #1
rf_1    sta rlist
        jmp rn_full
pe_a    lda #0
        beq rf_1
pe_b    lda #1
        bne rf_1

; ---- tile crossing: move the origin, draw the new edges ------------------------
rn_edge COPY24 gbase, ng
        lda tx
        sta ftx
        lda ty
        sta fty
        jsr list_start
        jsr prep
        lda dty                     ; new top row first (seen first)
        cmp #$FF
        bne re_1
        lda #0
        jsr edge_row
re_1    lda dtx                     ; new column
        beq re_3
        bmi re_2
        lda #COLS-1
        jsr edge_col
        jmp re_3
re_2    lda #0
        jsr edge_col
re_3    lda #0
        sta botdone
        lda dty                     ; new bottom row under something drawn:
        cmp #1                      ; draw it first
        bne re_3b
        jsr row13_cov
        beq re_3b
        lda #ROWS-1
        jsr edge_row
        inc botdone
re_3b   jsr tu_body                 ; Keen and the rest
        lda dty                     ; new bottom row last (seen last)
        cmp #1
        bne re_4
        lda botdone
        bne re_4
        lda #ROWS-1
        jsr edge_row
re_4    jmp list_fin

; Keen's new cells and the cover map
prep    ldx #<prep_far              ; sprites clipped, their cells covered
        ldy #>prep_far
        jmp far_call1

; Z=0 if anything is drawn over bottom row 13
row13_cov
        ldx #COLS-1
r13_l   lda COVER+(ROWS-1)*COLS,x
        bne r13_x
        dex
        bpl r13_l
        lda #0
r13_x   rts

; late animated cells, clear the cover map, finish
list_fin
        jsr late_draw
        jsr cover_clear
        jmp list_end

; ---- full redraw into list rlist's end of the area ----------------------------
rn_full ldx rlist                   ; the 294 tile copies end the list
        lda list_lo,x
        clc
        adc #<(TRAILER-1)
        sta lp3
        lda list_hi,x
        adc #>(TRAILER-1)
        sta lp3+1
        lda #BM_COPY
        ldy #0
        sta (lp3),y
        jsr redraw                  ; all tiles (current animation frame)
        lda #0                      ; then the sprites etc. in the VBI list
        sta nold
        sta nopl
        sta ndirty
        sta animch
        sta nlate                   ; (everything is up to date)
        sta lateh
        jsr list_start
        jsr prep
        jsr tu_body
        jmp list_fin

; ---- no tile crossing: just Keen ---------------------------------------------
touch_up
        jsr list_start
        jsr prep
        jsr tu_body
        jmp list_fin

list_start
        lda #<(WIN+VR_SLIST)
        sta lp3
        lda #>(WIN+VR_SLIST)
        sta lp3+1
        lda #0
        sta nbcb
        COPY24 tbase, gbase
        rts

; tiles under Keen's old position, then Keen at the new one
tu_body jsr bands                   ; changed cells, animation, sprites
        jmp m3_after                ; exit door, foreground, sinking doors

; finish the list: the VBI starts it after moving the overlay
list_end
        jsr lap
        sta tpatch
        stx tpatch+1
        lda nbcb
        beq le_none
        jsr end_list
        lda #3                      ; overlay + list, in one request
        jmp set_view_a
le_none jmp set_view

; clear the NEXT flag of the BCB just before (lp3)
end_list
        ldx nbcb                    ; the last entry is no plain tile copy now
        lda #0
        sta bcbkind-1,x
        lda lp3
        sec
        sbc #1
        sta tmp
        lda lp3+1
        sbc #0
        sta tmp+1
        ldy #0
        lda (tmp),y
        and #~BM_NEXT
        sta (tmp),y
        rts

; a column (A) of tiles, rows 0..13
edge_col
        sta ecol
        lda #0
        sta erow
ec_l    jsr erase_bcb
        lda erow
        cmp #ROWS-1
        beq ec_x
        inc erow
        jmp ec_l
ec_x    rts

; a row (A) of tiles, columns 0..20
edge_row
        sta erow
        lda #0
        sta ecol
        lda #COLS-1
        sta ecx
        jmp cell_run

erase_bcb
        lda ecol
        sta ecx
; the map tiles at (ftx + ecol .. ecx, fty + erow), one copy each
cell_run
        lda erow
        tax
        clc
        adc fty
        tay
        lda rowlo,y
        clc
        adc ftx
        sta gp
        lda rowhi,y
        adc #0
        sta gp+1
        lda tbase+1                 ; dst = tbase + row*5376 + col*16
        clc
        adc rowoff_mid,x
        sta e24+1
        lda tbase+2
        adc rowoff_hi,x
        sta e24+2
        ldy ecol
        lda tbase
        clc
        adc c16_lo,y
        sta e24
        lda e24+1
        adc c16_hi,y
        sta e24+1
        bcc eb_l
        inc e24+2
eb_l    ldx nbcb                    ; list full: skip (never seen in tests)
        cpx #MAXBCB
        bcs eb_x
        ldy bcbkind,x               ; slot still a tile copy from last frame?
        dey
        beq eb_k                    ; then only src and dst change
        lda #1
        sta bcbkind,x
        tya                         ; 2: a see-through tile: its mode too
        ldy #BCB_SIZE-1
        cmp #1
        bne eb_t
        lda bcb_tile,y
        sta (lp3),y
        bne eb_k                    ; (never 0)
eb_t    lda bcb_tile,y
        sta (lp3),y
        dey
        bpl eb_t
eb_k    ldy ecol
        lda (gp),y
        tax
        ldy #1
        lda tmid,x
        sta (lp3),y
        iny
        lda thi,x
        sta (lp3),y
        ldy #6
        lda e24
        sta (lp3),y
        iny
        lda e24+1
        sta (lp3),y
        iny
        lda e24+2
        sta (lp3),y
        inc nbcb
        lda lp3
        clc
        adc #BCB_SIZE
        sta lp3
        bcc eb_1
        inc lp3+1
eb_1    lda ecol
        cmp ecx
        beq eb_x
        inc ecol
        lda e24
        clc
        adc #16
        sta e24
        bcc eb_l
        inc e24+1
        bne eb_l
        inc e24+2
        jmp eb_l
eb_x    rts
ecx     dta 0
c16_lo  :COLS dta <(#*16)
c16_hi  :COLS dta >(#*16)

; m3 (24-bit) = A * 336 = A*256 + A*64 + A*16
mul336  sta m3+1
        lda #0
        sta m3
        sta m3+2
        lda m3+1
        sta m6                      ; A*64 and A*16 in 16 bits
        lda #0
        sta m6+1
        asl m6
        rol m6+1
        asl m6
        rol m6+1
        asl m6
        rol m6+1
        asl m6
        rol m6+1                    ; *16
        lda m6
        clc
        adc m3
        sta m3
        lda m6+1
        adc m3+1
        sta m3+1
        jcc ml_1
        inc m3+2
ml_1    asl m6
        rol m6+1
        asl m6
        rol m6+1                    ; *64
        lda m6
        clc
        adc m3
        sta m3
        lda m6+1
        adc m3+1
        sta m3+1
        jcc ml_2
        inc m3+2
ml_2    rts

; row * 5376 ($1500), rows 0..13
rowoff_mid :ROWS dta <(#*$15)
rowoff_hi  :ROWS dta >(#*$15)

; ===========================================================================
;  game state (RAM)
; ===========================================================================
ldir    .ds 1
inttime .ds 2
cdir    .ds 1
btn1    .ds 1
btn2    .ds 1               ; second button (pogo; both = shoot)
pbtn1   .ds 1               ; last update's buttons (ctrl2)
pbtn2   .ds 1
cdir0   .ds 1
btn2_in .ds 1
scheme  .ds 1               ; 0 Fire + Space, 1 joystick only, 2 Joy2B+
cur     .ds 1
border  .ds 1               ; EGA border colour (3, or 14 in the flash)
pbc     .ds 1               ; pobj being updated
ctv     .ds 2
es_xs   .ds 2
es_ys   .ds 2
mu6     .ds 2
mapmode .ds 1               ; 1: the world map is running
direct  .ds 1               ; 1: level picked with a test key (no map)
leveldone .ds 16
wkx     .ds 3               ; Keen and the camera on the map
wky     .ds 3
wox     .ds 3
woy     .ds 3
wsaved  .ds 1
entx    .ds 16              ; level entrances on the map
enty    .ds 16
entt    .ds 16              ; 0 one tile, 1 2x2, $FF none
menter  .ds 1
mlev    .ds 1
mx      .ds 1
my      .ds 1
mk      .ds 1
mi      .ds 1
mval    .ds 1
mtl     .ds 1
mtr     .ds 1
mtt     .ds 1
mtb     .ds 1
mt0     .ds 1
mt1     .ds 1
nb      .ds 3
nt      .ds 3
mdd     .ds 3
mbx     .ds 1
mby     .ds 1
mwall   .ds 1
manim   .ds 1
infoofs .ds 2
; window and menu variables: the boot loader's second page, free once running
showmsg = $0801
showlv  = $0802
winup   = $0803               ; a window is on the screen
wsrc    = $0804
wdst    = $0807
wsp     = $080A
ww      = $080C
wh      = $080D
wmode   = $080E
wcx     = $080F
wpy     = $0810
wt24    = $0811
wm      = $0814
wq      = $0816
wq2     = $0817
wch     = $0818
wtile   = $0819
wxl     = $081B
wyl     = $081C
wxh     = $081D
wyh     = $081E
wr      = $081F
wc      = $0820
vsx     = $0821
vsy     = $0822
wleft   = $0823
wwid    = $0824
whgt    = $0825
wsw     = $0826
wsh     = $0827
wmd     = $0828
wn      = $0829
wstk_w  = $082A
wstk_h  = $083A
wgrey   = $084A
wnum    = $084B
wlen    = $084F
wdig    = $0850
wi      = $0859
wx0     = $085A
wy0     = $085B
wan     = $085C
wpy0    = $085D
wwh     = $085E
wmp     = $085F
wdel2   = $0860
wdir    = $0861
wslot   = $0862
wtid    = $0863
wdp     = $0865
ttx     = $0867             ; title map view: x in tiles
tline   = $0868             ; text viewer: top line, line asked for
tln     = $0869
wrank   = $086A             ; high score: place 1-7, 0 none
hsi     = $086B
tty     = $086C
flres   = $086F             ; fl_io: 0 done, 1 failed, 2 use the disk
fnoren  = $0870             ; the ending: no rendering
freq    = $0871             ; the ending asks the main program: 1-4
hsp     = $086D             ; (2) the new high score's name
wpick   = $0864
ankht   = $0872             ; (2) ankhtime: tics of invincibility left
sparks  = $0874             ; sparksgone
krq     = $0875             ; test key K: shoot a spark or the heart
wand    .ds 1
wxor    .ds 1
cq_r    .ds 3
wtab    .ds 16
wdel    .ds 1
ry1     .ds 1
ry2     .ds 1
tpatch  .ds 2               ; last redraw, scanlines: patch only
ttotal  .ds 2               ;                           patch + blit
tmax    .ds 2               ; worst total since level start
drops   .ds 2               ; frames missed since level start
redraws .ds 2
bf_n    .ds 1
bf_k    .ds 1
bf_y    .ds 1
numobj  .ds 1
txs     .ds 2
tys     .ds 2
cmpv    .ds 2
oxt     .ds 1
oyt     .ds 1
monx    .ds 3
mony    .ds 3
ca      .ds 1
cb      .ds 1
sv_x    .ds 1
sv_y    .ds 1
samt    .ds 1
bcbkind .ds MAXBCB+2        ; 1: this VR_SLIST entry holds the tile template
nhot    .ds 1               ; how many of them can hurt an enemy
ihot    .ds 1
ahot    .ds MAXOBJ
alist   .ds MAXOBJ
nalist  .ds 1
ai      .ds 1
aj      .ds 1
stype   .ds 1               ; spawn_all
ctmp    .ds 1               ; actor_contact
rdp     .ds 1               ; ride: the object's slot, dymove, yinto
rdd     .ds 2
rdi     .ds 2
wtop    .ds 1               ; the row window's first row
wrow    .ds 1
sptx    .ds 1
spty    .ds 1
ra_lo   .ds 17              ; Rnd state
ra_hi   .ds 17
rlast   .ds 2
r_i     .ds 1
r_j     .ds 1
rmask   .ds 2
rmax    .ds 2
rv      .ds 2
tmp24   .ds 3
cdir_in .ds 1
btn_in  .ds 1
kdead   .ds 1
floor   .ds 1
anim    .ds 1
fr      .ds 1
cv      .ds 2
ext     .ds 2
m6      .ds 2
m6b     .ds 2
m16     .ds 2
m3      .ds 3
dd      .ds 3
t24     .ds 3
ttmp    .ds 1
tob     .ds 1
tot     .ds 1
tol     .ds 1
tor     .ds 1
ctl     .ds 1
ctr     .ds 1
ctt     .ds 1
ctb     .ds 1
ctx     .ds 1
cty     .ds 1
lx      .ds 1
ox3     .ds 3
oy3     .ds 3
oxmax   .ds 3
oymax   .ds 3
pxmax   .ds 3
pymax   .ds 3
ticacc  .ds 2
ticadd  .ds 2
lticks  .ds 2
kbx     .ds 2
kby     .ds 2
sbuf    .ds 1
svis    .ds 1
sh      .ds 1
nbcb    .ds 1
spend   .ds 1
ec0     .ds 1
ec1     .ds 1
er0     .ds 1
er1     .ds 1
ecol    .ds 1
erow    .ds 1
spon    .ds 1
spbx    .ds 2
spby    .ds 2
sskip   .ds 1
botdone .ds 1
sph     .ds 1
dtx     .ds 1
dty     .ds 1
ng      .ds 3
e24     .ds 3
