; ===========================================================================
;  keenm3.inc - Milestone 3: a full level
;
;  Ported from K1n9_Duk3's reconstructed Keen 2 v1.31 source (GPL v2)
;  KEENACTS.C  PlayerCheckTiles, OpenDoor, DoorThink, KeenDead, KeenExit,
;              HurtKeen, KillKeen        KEENMAIN.C  GivePoints, tile_anim
;  IDASM.ASM   RndT (rndtable)
;
;  Not yet: Yorp message windows (the tile still changes), switches,
;  teleporters, pogo and shooting (M4/M5).
; ===========================================================================

T_DEAD      = 3
T_EXIT      = 4
SH_DEAD1    = 22
MAXPOBJ     = 16
MAXPL       = 16            ; placed tiles per update
MAXDIRTY    = 48
MAXLATE     = 128           ; animated cells waiting to be drawn
LATEQ       = 32            ; ... and how many a frame draws
MAXBCB      = 154           ; VR_SLIST holds 158

INTILE  = $B000             ; per tile index: intile (signed)
TNLO    = $B100             ;                 tile number
TNHI    = $B200
AMID    = $B300             ; animation frames 0-3: VRAM middle byte (4 pages)
AHI     = $B700             ;                         VRAM high byte (4 pages)
ANLIST  = $BB00             ; animated tile indices
COVER   = $BC00             ; 21 x 14: cell is under something drawn this frame
LATEC   = MAP_END           ; animated cells waiting (128 columns, 128 rows)
LATER   = MAP_END+$80
SPAWN   = $BE00             ; the level's spawn list (type, x, y; 0 ends)
SWLIST  = SPAWN+$E0         ; its bridge switches (x, y, bridge x, y; 0 ends)

; header bytes (lvtab)
LV_NANIM = 5
LV_I143  = 6
LV_I270  = 7                    ; a bridge piece (0: no bridges here)
LV_I480  = 8                    ; a switch, both positions
LV_I276  = 9
LV_I493  = 10

; ===========================================================================
;  game state that survives a level
; ===========================================================================
new_game
        lda #0
        sta fnoren
        sta freq
        ldx #3
ng_1    sta score,x
        sta nextex,x
        dex
        bpl ng_1
        sta ammo+1
        lda #1                      ; Episode 2 starts with the pogo stick
        sta pogo                    ; and three shots
        lda #3
        sta ammo
        lda #0
        sta parts
        sta kcards
        sta kx                      ; objlist[0].x before the first level
        sta kx+1
        sta kx+2
        sta direct
        sta mship
        sta wsaved                  ; Keen starts at his spot on the map
        sta wwarp
        ldx #15
ng_l    sta leveldone,x
        dex
        bpl ng_l
        lda #<20000                 ; first extra Keen at 20000
        sta nextex
        lda #>20000
        sta nextex+1
        lda #4
        sta lives
        lda #1                      ; a new game shows the Keens left
        sta showlv
        rts

; things that start fresh with every level start (start_level)
level_init
        lda #0
        sta npl
        sta nopl
        sta ndirty
        sta gone
        sta done
        sta rndi
        sta kcards
        sta touched
        sta doom
        lda #1
        sta lightson                ; (the VBI changes the palette)
        lda #$FF
        sta animf
        lda parts
        sta parts0
        rts

; the level ended this update: restart it, or go on to the next one
level_over
        lda #0
        sta kcards
        .ifdef TESTKEYS
        lda direct                  ; a level picked with the test keys
        jne lo_test
        .endif
        lda done                    ; back to the world map
        beq lo_md
        cmp #2
        beq lo_mw
        ldx level                   ; completed
        lda #1
        sta leveldone,x
        bne lo_fin
lo_mw   lda #1                      ; the secret warp
        sta wwarp
lo_fin  lda parts                   ; all eight cities: the ending (DoFinale)
        cmp #$FF
        jne load_map
        jmp fin_start
lo_md   lda parts0                  ; died: lose this level's city
        sta parts
        lda #1                      ; the map shows the Keens left
        sta showlv
        dec lives
        bpl lo_m2
game_end
        lda #1                      ; the GAME OVER screens are never dark
        sta lightson
        jsr check_high              ; no Keens left: GAME OVER, a high score?
        lda #0
        sta winup
        lda #1                      ; then the table, then the title screen
        sta hsshow
        jsr new_game
        jmp menu_loop
lo_m2   jmp load_map
        .ifdef TESTKEYS
lo_test lda done
        beq lo_dead
        ldx level                   ; completed: next level
        inx
        cpx toc+128
        bcc lo_1
        ldx #0
lo_1    txa
        jmp load_level
lo_dead lda parts0                  ; died: lose this level's city
        sta parts
        dec lives
        bpl lo_2
        jsr new_game                ; no Keens left: a new game
        lda #1                      ; (still on the test keys)
        sta direct
lo_2    jmp start_level
        .endif

; ===========================================================================
;  drawing helpers for M3 (used by render in keengame.inc)
; ===========================================================================
; animation: frame = (inttime >> 4) & 3; on a change copy that frame's VRAM
; addresses into tmid/thi for every animated index. C=1 if it changed.
anim_update
        lda inttime
        lsr @
        lsr @
        lsr @
        lsr @
        and #3
        cmp animf
        bne au_1
        clc
        rts
au_1    sta animf
        clc
        adc #>AMID
        sta au_m+2
        adc #4
        sta au_h+2
        ldy lvtab+LV_NANIM
        beq au_x
au_l    ldx ANLIST-1,y
au_m    lda AMID,x
        sta tmid,x
au_h    lda AHI,x
        sta thi,x
        dey
        bne au_l
au_x    sec
        rts

; cover map: cells under Keen's new rectangle and this update's placed tiles
cover_mark
        ldx #0
cm_l    cpx npl
        bcs cm_x
        stx pcur
        jsr pl_rect
        bcc cm_n
        jsr cover_rect
cm_n    ldx pcur
        inx
        jmp cm_l
cm_x    rts

; mark cc0..cc1 x cr0..cr1 (rows touched: cov_r0..cov_r1)
cover_rect
        lda cr0
        cmp cov_r0
        bcs cvr_1
        sta cov_r0
cvr_1   lda cr1
        cmp cov_r1
        bcc cvr_2
        sta cov_r1
cvr_2   lda cr0
        sta erow
cr_r    ldx erow
        lda c21_lo,x
        clc
        adc cc0
        sta tmp
        lda c21_hi,x
        adc #>COVER
        sta tmp+1
        lda cc1
        sec
        sbc cc0
        tay
        lda #1
cr_c    sta (tmp),y
        dey
        bpl cr_c
        lda erow
        cmp cr1
        beq cr_x
        inc erow
        jmp cr_r
cr_x    rts

; clear the rows of the cover map that were marked
cover_clear
        lda cov_r0
        cmp #ROWS
        bcs cc_none
cc_r    tax
        lda c21_lo,x
        sta tmp
        lda c21_hi,x
        clc
        adc #>COVER
        sta tmp+1
        lda #0
        ldy #COLS-1
cc_c    sta (tmp),y
        dey
        bpl cc_c
        lda cov_r0
        cmp cov_r1
        bcs cc_none
        inc cov_r0
        lda cov_r0
        jmp cc_r
cc_none lda #$FF
        sta cov_r0
        lda #0
        sta cov_r1
        rts

; the whole cover map (level start)
cover_clear_all
        lda #0
        ldx #0
cca_l   sta COVER,x
        sta COVER+NTILES-256,x
        inx
        bne cca_l
        jmp cc_none

; cover[erow*21 + ecol] -> A (Z=0 if covered)
covered ldx erow
        lda c21_lo,x
        clc
        adc ecol
        sta tmp
        lda c21_hi,x
        adc #>COVER
        sta tmp+1
        ldy #0
        lda (tmp),y
        rts

c21_lo  :ROWS dta <(#*COLS)
c21_hi  :ROWS dta >(#*COLS)

; buffer rectangle (cc0..cc1, cr0..cr1) of placed tile X; C=0 if not in view.
; Also pt_r (row) and pt_o (pixel offset in that row, signed) for drawing.
pl_rect lda pl_x,x                  ; column = x - ftx (0..20)
        sec
        sbc ftx
        cmp #COLS
        bcs pr_no
        sta cc0
        sta cc1
        lda fty                     ; y relative to the buffer top, signed 16
        jsr mul16
        lda pl_ylo,x
        sec
        sbc m16
        sta pr_y
        lda pl_yhi,x
        sbc m16+1
        sta pr_y+1
        bmi pr_neg
        bne pr_no                   ; >= 256: below the buffer
        lda pr_y
        cmp #ROWS*16
        bcs pr_no
        lsr @
        lsr @
        lsr @
        lsr @
        sta cr0
        lda pr_y
        clc
        adc #15
        bcs pr_last
        lsr @
        lsr @
        lsr @
        lsr @
        cmp #ROWS
        bcc pr_1
pr_last lda #ROWS-1
pr_1    sta cr1
        sec
        rts
pr_neg  cmp #$FF                    ; -15..-1: only its bottom part shows
        bne pr_no
        lda pr_y
        cmp #<-15
        bcc pr_no
        lda #0
        sta cr0
        sta cr1
        sec
        rts
pr_no   clc
        rts

; one opaque 16-pixel tile copy at (lp3) for placed tile X (pl_rect done)
placed_bcb
        lda nbcb
        cmp #MAXBCB
        bcc pb_ok
        rts
pb_ok   lda #16                     ; height and source start
        sta ph
        lda #0
        sta po
        lda pr_y+1
        bpl pb_b
        lda pr_y                    ; above the top: skip -y rows
        eor #$FF
        clc
        adc #1
        sta po
        lda #16
        sec
        sbc po
        sta ph
        lda #0
        sta pr_y
        jmp pb_go
pb_b    lda pr_y                    ; past the bottom (row 224): clip
        clc
        adc #16
        bcs pb_c
        cmp #ROWS*16+1
        bcc pb_go
pb_c    lda #ROWS*16
        sec
        sbc pr_y
        sta ph
pb_go   ldy #BCB_SIZE-1
pb_t    lda bcb_tile,y
        sta (lp3),y
        dey
        bpl pb_t
        ldy #1                      ; source = VR_TILES + tile*256 + po*16
        lda pl_tlo,x
        sta (lp3),y
        iny
        lda pl_thi,x
        clc
        adc #^VR_TILES
        sta (lp3),y
        lda po
        asl @
        asl @
        asl @
        asl @
        ldy #0
        sta (lp3),y
        lda pr_y                    ; dst = tbase + y*336 + col*16
        jsr mul336
        lda cc0
        jsr mul16
        lda m3
        clc
        adc m16
        sta m3
        lda m3+1
        adc m16+1
        sta m3+1
        lda m3+2
        adc #0
        sta m3+2
        ldy #6
        lda m3
        clc
        adc tbase
        sta (lp3),y
        iny
        lda m3+1
        adc tbase+1
        sta (lp3),y
        iny
        lda m3+2
        adc tbase+2
        sta (lp3),y
        ldy #14
        lda ph
        sec
        sbc #1
        sta (lp3),y
        jmp bcb_next

; advance lp3 past the BCB just written
bcb_next
        ldx nbcb                    ; not a plain tile copy any more
        lda #0
        sta bcbkind,x
        inc nbcb
        lda lp3
        clc
        adc #BCB_SIZE
        sta lp3
        bcc bn_x
        inc lp3+1
bn_x    rts

; ---- the M3 part of a frame's list --------------------------------------------
; before Keen: old placed tiles erased, changed map cells, animated cells that
; something is drawn over; then Keen, the exit door, foreground tiles over
; Keen, the sinking doors. Animated cells nothing covers are queued (late).
m3_before
        jsr opl_erase
        jsr dirty_draw
        lda animch
        beq mb_x
        jmp anim_cells
mb_x    jmp late_keep

m3_after
        lda #0                      ; exit door (phase 0)
        jsr placed_draw
        lda npl
        beq ma_1                    ; (bands did it)
        jsr spr_fg
ma_1    lda #1                      ; sinking doors (phase 1)
        jsr placed_draw
        jmp opl_save

; erase where placed tiles were last frame (map tiles, current origin)
opl_erase
        ldx #0
oe_l    cpx nopl
        bcs oe_x
        stx pcur
        lda op_x,x                  ; as placed tiles: column/rows
        sta pl_x+MAXPL
        lda op_ylo,x
        sta pl_ylo+MAXPL
        lda op_yhi,x
        sta pl_yhi+MAXPL
        ldx #MAXPL
        jsr pl_rect
        bcc oe_n
        lda cc0
        sta ecol
        lda cr0
        sta erow
oe_r    jsr erase_bcb
        lda erow
        cmp cr1
        beq oe_n
        inc erow
        jmp oe_r
oe_n    ldx pcur
        inx
        jmp oe_l
oe_x    rts

; remember this frame's placed tiles for erasing next frame
opl_save
        ldx #0
os_l    cpx npl
        bcs os_x
        lda pl_x,x
        sta op_x,x
        lda pl_ylo,x
        sta op_ylo,x
        lda pl_yhi,x
        sta op_yhi,x
        inx
        jmp os_l
os_x    stx nopl
        rts

; changed map cells in view
dirty_draw
        ldx #0
dd_l    cpx ndirty
        bcs dd_x
        stx pcur
        lda dq_x,x
        sec
        sbc ftx
        cmp #COLS
        bcs dd_n
        sta ecol
        lda dq_y,x
        sec
        sbc fty
        cmp #ROWS
        bcs dd_n
        sta erow
        jsr erase_bcb
dd_n    ldx pcur
        inx
        jmp dd_l
dd_x    lda #0
        sta ndirty
        rts

; every animated cell in view: covered ones now, the rest queued
anim_cells
        lda #0
        sta nlate
        sta lateh
        sta erow
ac_r    ldy erow
        lda erow
        clc
        adc fty
        tay
        lda rowlo,y
        clc
        adc ftx
        sta mp
        lda rowhi,y
        adc #0
        sta mp+1
        ldy #0
ac_c    lda (mp),y
        tax
        lda tflag,x
        and #32
        bne ac_f
ac_n    iny
        cpy #COLS
        bne ac_c
        inc erow
        lda erow
        cmp #ROWS
        bne ac_r
        rts

ac_f    sty ecol
        jsr covered
        beq ac_late
        jsr erase_bcb
        jmp ac_n1
ac_late ldx nlate
        cpx #MAXLATE
        bcs ac_n1
        lda ecol
        sta LATEC,x
        lda erow
        sta LATER,x
        inc nlate
ac_n1   ldy ecol
        jmp ac_n

; queued animated cells, after the bottom edge: LATEQ a frame (level 5 shows
; 110 at once). The frames between updates (late_idle) and the next updates
; carry on with the rest.
late_draw
        lda #LATEQ
        sta latect
ld_l    ldx lateh
        cpx nlate
        bcs ld_x
        lda nbcb
        cmp #MAXBCB
        bcs ld_x
        lda LATEC,x
        sta ecol
        lda LATER,x
        sta erow
        jsr erase_bcb
        inc lateh
        dec latect
        bne ld_l
ld_x    rts

; an update without a new animation frame: what is still queued moves with the
; origin; a cell that something is drawn over now is drawn first (before the
; sprites), one that left the buffer is dropped (new edges are up to date)
late_keep
        lda #0
        sta lated
lk_l    ldx lateh
        cpx nlate
        bcs lk_x
        lda LATEC,x
        sec
        sbc dtx
        cmp #COLS
        bcs lk_n
        sta ecol
        lda LATER,x
        sec
        sbc dty
        cmp #ROWS
        bcs lk_n
        sta erow
        jsr covered
        beq lk_k
        jsr erase_bcb
        jmp lk_n
lk_k    ldx lated
        lda ecol
        sta LATEC,x
        lda erow
        sta LATER,x
        inc lated
lk_n    inc lateh
        jmp lk_l
lk_x    lda lated
        sta nlate
        lda #0
        sta lateh
        rts

; a frame without an update: draw some more of the queue
late_idle
        lda lateh
        cmp nlate
        bcs li_x
        lda pend                    ; the last list must be taken and done
        bne li_x
        ldy #VB_BLITTER
        lda (vbx),y
        bne li_x
        jsr list_start
        jsr late_draw
        jmp list_end
li_x    rts

; placed tiles of phase A
placed_draw
        sta pphase
        ldx #0
pd_l    cpx npl
        bcs pd_x
        stx pcur
        lda pl_ph,x
        cmp pphase
        bne pd_n
        jsr pl_rect
        bcc pd_n
        ldx pcur
        jsr placed_bcb
pd_n    ldx pcur
        inx
        jmp pd_l
pd_x    rts

; ===========================================================================
;  RAM
; ===========================================================================
score   .ds 4               ; binary, low byte first
nextex  .ds 4               ; next extra Keen
lives   .ds 1
ammo    .ds 2
pogo    .ds 1
parts   .ds 1               ; bits: the cities saved (London .. Washington D.C.)
lateh   .ds 1               ; the next queued animated cell
latect  .ds 1
lated   .ds 1
parts0  .ds 1               ; parts at the level start
kcards    .ds 1               ; bits: keycards 1-4
touched .ds 1                   ; buttontouched: Keen is at a switch
swx     .ds 1                   ; switchxtile, switchytile
swy     .ds 1
lightson dta 1                  ; 0: the lights are off
palon   dta 1                   ; what the palette shows
gone    .ds 1
done    .ds 1
starts  .ds 1               ; level starts (for the test harness)
gticks  .ds 2               ; logic updates, never reset
rndi    .ds 1
dtime   .ds 2               ; KeenDead timer (temp1)
exx     .ds 1               ; KeenExit door tile (temp1/temp2)
exy     .ds 1
ctile   .ds 1
ctype   .ds 1
dtop    .ds 1
dcur    .ds 1
dy      .ds 1
pobjcount .ds 1           ; pobjlist (doors, cannons, border flash, falling block)
btx     .ds 1                   ; ToggleSwitch: the bridge's first cell
bty     .ds 1
po_type .ds MAXPOBJ
po_x    .ds MAXPOBJ         ; tile x, y
po_y    .ds MAXPOBJ
po_t1   .ds MAXPOBJ         ; temp1 .. temp4
po_t1h  .ds MAXPOBJ
po_t2   .ds MAXPOBJ
po_t2h  .ds MAXPOBJ
po_t3   .ds MAXPOBJ
po_t3h  .ds MAXPOBJ
po_t4   .ds MAXPOBJ
po_t4h  .ds MAXPOBJ
dslot   .ds 1
npl     .ds 1
pl_ph   .ds MAXPL
pl_tlo  .ds MAXPL
pl_thi  .ds MAXPL
pl_x    .ds MAXPL+1
pl_ylo  .ds MAXPL+1
pl_yhi  .ds MAXPL+1
nopl    .ds 1
op_x    .ds MAXPL
op_ylo  .ds MAXPL
op_yhi  .ds MAXPL
pt_lo   .ds 1
pt_hi   .ds 1
pt_x    .ds 1
pt_y    .ds 2
pr_y    .ds 2
ph      .ds 1
po      .ds 1
pcur    .ds 1
pphase  .ds 1
ndirty  .ds 1
dq_x    .ds MAXDIRTY
dq_y    .ds MAXDIRTY
nlate   .ds 1
animf   .ds 1
animch  .ds 1
ncov    .ds 1
cc0     .ds 1
cc1     .ds 1
cr0     .ds 1
cr1     .ds 1
svis_n  .ds 1
cov_r0  .ds 1
cov_r1  .ds 1
nc0     .ds 1
nc1     .ds 1
nr0     .ds 1
nr1     .ds 1
sy0     .ds 1
drx     .ds 3
dry     .ds 3
drs     .ds 1
