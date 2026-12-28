; ===========================================================================
;  KEEN - Commander Keen 2 VBXE port
;
;  Runs from $0900, loaded by boot.asm (ATR) or cart.asm (CAR) with
;  A = 0 (disk) or 1 (cartridge). Everything else comes from the storage
;  image built by tools/mkimage.py: tiles and sprites into VRAM at start,
;  each level when it begins.
;
;  Keen walks, jumps, falls and collides exactly like the 1990 game (logic
;  ported from K1n9_Duk3's reconstructed source, GPL v2).
;
;  Controls:  joystick = walk, fire = jump, 1-9/0 = level 1-10,
;             N/P = next/previous level, R = restart
;  Status line: L=level, camera x,y, P = CPU time of the last frame's drawing,
;               T/M = last/worst full redraw (scanlines), D = dropped frames,
;               F = full redraws this level, last digit = MEMAC bank step
;
;  Memory: $0600 page buffer, $0700-$08FF loader (free after boot),
;  $0900-$3FFF program, $4000-$7FFF VBXE window, $8000-$84FF tables,
;  $8500-$ADFF level map (BASIC off), $AE00-$AFFF animation queue.
; ===========================================================================

; ---- OS / hardware --------------------------------------------------------
RTCLOK  = $12               ; +2 = frame counter
SDMCTL  = $022F
ATRACT  = $004D
CRSINH  = $02F0
COLOR4  = $02C8
STICK0  = $0278
STRIG0  = $0284
PADDL0  = $0270
PADDL1  = $0271
SKSTAT  = $D20F
KBCODE  = $D209
CH      = $02FC
VCOUNT  = $D40B
PAL     = $D014
SETVBV  = $E45C
SYSVBV  = $E45F
CIOV    = $E456
XITVBV  = $E462
DSKINV  = $E453
DDEVIC  = $0300
DUNIT   = $0301
DCOMND  = $0302
DBUFLO  = $0304
DBUFHI  = $0305
DAUX1   = $030A
DAUX2   = $030B
DSCTLN  = $02D5
DVSTAT  = $02EA
PORTB   = $D301
TRIG3   = $D013
GINTLK  = $03FA
ICCOM   = $0342
ICBAL   = $0344
ICBLL   = $0348

; ---- VBXE (offsets from the FX core base $D640/$D740) ---------------------
VB_VIDEO_CONTROL = $00
VB_CORE_VERSION  = $00
VB_XDL_ADR0      = $01
VB_CSEL          = $04
VB_PSEL          = $05
VB_CR            = $06
VB_CG            = $07
VB_CB            = $08
VB_BL_ADR0       = $10
VB_BLITTER       = $13      ; W: 1 = start  R: busy
VB_MEMAC_CTRL    = $1E
VB_MEMAC_BANK    = $1F

VC_XDL_ENABLED   = $01
VC_NO_TRANS      = $04

XDLC_GMON   = $0002
XDLC_OVOFF  = $0004
XDLC_RPTL   = $0020
XDLC_OVADR  = $0040
XDLC_ATT    = $0800
XDLC_END    = $8000

BM_COPY     = 0
BM_OR       = 3                  ; dst = dst | src
BM_AND      = 4                  ; dst = dst & src
BM_NEXT     = 8
BCB_SIZE    = 21

; ---- memory ---------------------------------------------------------------
WIN      = $4000            ; MEMAC-A window, 16K
MEMAC_ON = $4A              ; window at $4000, CPU access, 16K
PAGEBUF  = $0600            ; one storage page
RTAB     = $8000            ; runtime tables, then the map
MAP      = $8500            ; current level map, 1 byte per tile, max 10.25K
MAP_END  = $AE00           ; (then the animation queue, keenm3.inc)
DISK_FIRST = 4              ; storage page 0 = sector 4

; VRAM layout (must match tools/ck1vbxe.py)
VR_XDL   = $000000
VR_LISTA = $000100          ; 294 x 21 = 6174 bytes
VR_LISTB = $001A00
VR_STATS = $004000          ; 320 x 8 status line (bank 1)
VR_TILES = $010000
VR_SPRITES = $03B100        ; sprites (mkimage.py), up to $048FFF
VR_MTILES = $049000         ; see-through foreground tiles: AND page, OR page each
; The screen is one 336 x 224 buffer that drifts through VRAM: a tile
; crossing moves its origin (gbase) by 16 bytes or by one tile row (5376) and
; only the newly exposed edge is drawn. When gbase would leave [VR_BUFA,
; VR_BUFB], a full redraw puts it back at one end (lists A and B).
VR_BUFA  = $04BA00          ; lowest origin (list A draws here)
        .ifdef TEST_REBASE          ; test build: tiny area, re-centres all the time
VR_BUFB  = VR_BUFA+$12600+$3000
        .else
VR_BUFB  = $074000-$12600   ; highest origin: buffer ends at VR_PICS (list B)
        .endif
        .if VR_BUFA+$12600 > VR_BUFB && .not .def TEST_REBASE
        .error 'the two redraw positions overlap'
        .endif
        .if (<VR_BUFA)<>0 .or (<VR_BUFB)<>0
        .error 'redraw bases must be 256-byte aligned (buf_mid/buf_hi)'
        .endif
VR_LEVEL = $07C000          ; the current level's data, streamed in (16K)

BUF_W    = 336
COLS     = 21
ROWS     = 14
NTILES   = COLS*ROWS        ; 294
VIEW_W   = 320
VIEW_H   = 200

; ---- zero page ------------------------------------------------------------
        org $80
vbx     .ds 2               ; VBXE core base ($D640 / $D740), hi = 0: none
mb4k    .ds 1               ; 1 = MEMAC-A bank numbers count 4K steps, 0 = 16K
va      .ds 3               ; VRAM address for vwin
sdev    .ds 1               ; storage: 0 = disk, 1 = cartridge
curbank .ds 1               ; MEMAC bank as last set (VBI restores it)
src     .ds 2
dst     .ds 2
len     .ds 2
lp      .ds 2               ; list pointer (CPU address in the window)
lp2     .ds 2               ; lp + 12 entries
lp3     .ds 2               ; BCB being written
gp      .ds 2               ; map row pointer (game code)
mp      .ds 2               ; map pointer
col     .ds 1
row     .ds 1
tmp     .ds 2
sx      .ds 2               ; scroll position in pixels
sy      .ds 2
maxsx   .ds 2
maxsy   .ds 2
tx      .ds 1               ; wanted tile origin
ty      .ds 1
ftx     .ds 1               ; tile origin of the front buffer
fty     .ds 1
front   .ds 1               ; 0 = A shown, 1 = B shown
pend    .ds 1               ; VBI: new overlay address waiting
vbilock .ds 1
nxa     .ds 3               ; next overlay address for the VBI
lastclk .ds 1
speed   .ds 1
level   .ds 1
lvw     .ds 1
lvh     .ds 1
overlap .ds 1
acc     .ds 3               ; 24-bit accumulators for list building
racc    .ds 3
t0c     .ds 1               ; timing: frame + VCOUNT at redraw start
t0v     .ds 1
statc   .ds 1
num     .ds 2
digit   .ds 1
spos    .ds 1               ; status: character column
half    .ds 1               ; VCOUNT units per frame (131 NTSC / 156 PAL)
tick_n  .ds 1
bypass  .ds 1               ; VBI: skip the OS (cartridge banked in)
spg     .ds 2               ; storage page
npg     .ds 2
tick_x  .ds 1
gbase   .ds 3               ; VRAM address of the screen's tile (ftx, fty)
tbase   .ds 3               ; origin that BCBs are being built for
rlist   .ds 1               ; full redraw list: 0 = A, 1 = B
; obon: the object being updated (zero page for speed)
kx      .ds 3
ky      .ds 3
kl      .ds 3
kr      .ds 3
kt      .ds 3
kb      .ds 3
xspd    .ds 2
yspd    .ds 2
xmv     .ds 2
ymv     .ds 2
think   .ds 1
temp1   .ds 2
temp2   .ds 2
temp3   .ds 2
shape   .ds 1
bshape  .ds 1
obclass .ds 1
active  .ds 1
contact .ds 1
temp4   .ds 2
health  .ds 2
block   .ds 1
result  .ds 1
amt     .ds 2
hv      .ds 2
zp_end
        .if zp_end > $100
        .error 'zero page full'
        .endif

; ===========================================================================
        org $0900
        jmp start                   ; A = 0 disk, 1 cartridge

; map VRAM address va into the 16K window: sets the bank, dst = CPU address.
; The window always starts on a 16K boundary of VRAM. Its bank number counts
; 16K steps on some FX cores; on others it counts 4K steps with the two low
; bits ignored (mb4k = 1), so the 16K block number is shifted left by 2.
vwin    lda va+1                    ; offset inside the 16K block
        and #$3F
        ora #>WIN
        sta dst+1
        lda va+1                    ; 16K block = va >> 14
        asl @
        lda va+2
        rol @
        sta tmp
        lda va+1
        asl @
        asl @
        lda tmp
        rol @
        ldy mb4k
        beq vw_set
        asl @                       ; 4K-step cores: block * 4
        asl @
vw_set  ora #$80
        sta curbank                 ; shadow first: the VBI restores it
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        lda va
        sta dst
        rts

; bank 0 (XDL, blitter lists) back in the window
bank0   lda #$80
        sta curbank
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        rts

; copy len bytes from (src) to (dst)
copy    ldy #0
cp_l    lda len
        ora len+1
        beq cp_x
        lda (src),y
        sta (dst),y
        inc src
        bne cp_1
        inc src+1
cp_1    inc dst
        bne cp_2
        inc dst+1
cp_2    lda len
        bne cp_3
        dec len+1
cp_3    dec len
        jmp cp_l
cp_x    rts

; ---- VBXE detection (INIT segment, runs before the data chunks) ----------
detect  lda #$40
        sta vbx
        lda #$D6
        sta vbx+1
        ldy #VB_CORE_VERSION
        lda (vbx),y
        and #$0F                    ; low nibble 0 = FX core
        bne det_2
        lda (vbx),y
        cmp #$10
        bcs det_ok
det_2   inc vbx+1
        lda (vbx),y
        and #$0F
        bne det_no
        lda (vbx),y
        cmp #$10
        bcs det_ok
det_no  lda #0
        sta vbx+1
        rts
det_ok  jmp probe

; ---- find out how MEMAC-A counts banks with a 16K window --------------------
; Write a signature through bank 4, then let the blitter copy 4 bytes from
; VRAM $004000 into bank 0 and read them back. Bank 4 lands at $004000 only
; if banks count 4K steps (it is $010000 with 16K steps).
probe   ldy #VB_VIDEO_CONTROL
        lda #0
        sta (vbx),y
        ldy #VB_MEMAC_CTRL
        lda #MEMAC_ON
        sta (vbx),y
        ldy #VB_MEMAC_BANK
        lda #$84
        sta (vbx),y
        ldx #3
pb_1    lda sig,x
        sta WIN,x
        dex
        bpl pb_1
        ldy #VB_MEMAC_BANK
        lda #$80
        sta (vbx),y
        ldx #3
        lda #0
pb_2    sta WIN+$3F00,x             ; clear the target
        dex
        bpl pb_2
        ldx #20
pb_3    lda probe_bcb,x             ; BCB at VRAM $003E00
        sta WIN+$3E00,x
        dex
        bpl pb_3
        ldy #VB_BL_ADR0
        lda #$00
        sta (vbx),y
        iny
        lda #$3E
        sta (vbx),y
        iny
        lda #$00
        sta (vbx),y
        iny
        lda #1
        sta (vbx),y
pb_w    lda (vbx),y
        bne pb_w
        lda #1                      ; signature found -> 4K steps
        sta mb4k
        ldx #3
pb_4    lda WIN+$3F00,x
        cmp sig,x
        bne pb_16
        dex
        bpl pb_4
        jmp pb_x
pb_16   lda #0
        sta mb4k
pb_x    ldy #VB_MEMAC_BANK
        lda #0
        sta (vbx),y
        rts

sig     dta $A5,$5A,$C3,$3C
probe_bcb
        dta $00,$40,$00, a(4), 1    ; src $004000
        dta $00,$3F,$00, a(4), 1    ; dst $003F00
        dta a(3), 0, $FF, 0, 0, 0, 0, BM_COPY

; ===========================================================================
;  main
; ===========================================================================
start   sta sdev
        lda PORTB                   ; BASIC off: RAM at $A000-$BFFF
        ora #2
        sta PORTB
        sta pb_main
        and #$E3                    ; extended bank 0, CPU access
        sta pb_bank
        jsr test128
        jcc no128
        jsr detect
        lda vbx+1
        jne have_vbxe
        ldx #0                      ; print a message with CIO and stop
        lda #9
        sta ICCOM
        lda #<msg_novbxe
        sta ICBAL
        lda #>msg_novbxe
        sta ICBAL+1
        lda #<(msg_end-msg_novbxe)
        sta ICBLL
        lda #0
        sta ICBLL+1
        jsr CIOV
hang    jmp hang

no128   ldx #0                      ; not a 130XE-type machine
        lda #9
        sta ICCOM
        lda #<msg_no128
        sta ICBAL
        lda #>msg_no128
        sta ICBAL+1
        lda #<(msg_no128e-msg_no128)
        sta ICBLL
        lda #0
        sta ICBLL+1
        jsr CIOV
        jmp hang

; C=1 if PORTB banks extended RAM at $4000 (130XE / 128K or more)
test128 lda #$55
        sta $4000
        lda pb_bank
        sta PORTB
        lda #$AA
        sta $4000
        lda pb_main
        sta PORTB
        lda $4000
        cmp #$55
        bne t128_n
        lda pb_bank
        sta PORTB
        ldx $4000
        lda pb_main
        sta PORTB
        cpx #$AA
        bne t128_n
        sec
        rts
t128_n  clc
        rts

; ---- far calls into the logic bank ($4000-$7FFF, extended bank 0) --------
; X/Y = routine address. The VBXE window is off while it runs; the VBI
; switches it on for its own XDL write and back off (curbank = 0).
far_call
        stx far_j+1
        sty far_j+2
        lda #0
        sta curbank
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        lda pb_bank
        sta PORTB
far_j   jsr $FFFF
        lda pb_main
        sta PORTB
        jmp bank0

; ---- far calls into the map bank (extended bank 1) ---------------------------
far_call1
        stx far_j1+1
        sty far_j1+2
        lda #0
        sta curbank
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        lda pb_bank
        ora #$04
        sta PORTB
        lda #1                      ; (wblit: MEMAC off again after each blit)
        sta inb1
far_j1  jsr $FFFF
        lda #0
        sta inb1
        lda pb_main
        sta PORTB
        jmp bank0

; logic bank code: storage pages toc+10 (word), toc+12 pages -> $4000
load_bank
        lda #0
        sta lb_or
        lda toc+10
        sta spg
        lda toc+11
        sta spg+1
        lda toc+12
lb_go   sta npg
        lda #>$4000
        sta lb_d+2
lb_l    jsr sread_page
        lda #0
        sta curbank
        ldy #VB_MEMAC_BANK
        sta (vbx),y
        lda pb_bank
        ora lb_or
        sta PORTB
        ldx #0
lb_c    lda PAGEBUF,x
lb_d    sta $4000,x
        inx
        bne lb_c
        lda pb_main
        sta PORTB
        jsr bank0
        inc lb_d+2
        inc spg
        bne lb_1
        inc spg+1
lb_1    dec npg
        bne lb_l
        rts

; map bank code: toc+13 (word), toc+15 pages -> extended bank 1 at $4000
load_bank1
        lda #4
        sta lb_or
        lda toc+13
        sta spg
        lda toc+14
        sta spg+1
        lda toc+15
        jmp lb_go
lb_or   dta 0

have_vbxe
        lda #1                      ; (no cursor)
        sta CRSINH
        ldx #0                      ; "loading" on the normal screen: PUT
        lda #$0B                    ; CHARACTERS (PUT RECORD stopped at the
        sta ICCOM                   ; first EOL, after the clear screen)
        lda #<msg_load
        sta ICBAL
        lda #>msg_load
        sta ICBAL+1
        lda #<(msg_load_end-msg_load)
        sta ICBLL
        lda #0
        sta ICBLL+1
        jsr CIOV
        lda #0                      ; clear our zero page (keep vbx, mb4k, sdev)
        ldx #zp_end-src-1
zc_l    sta src,x
        dex
        bpl zc_l
        lda #131                    ; VCOUNT range per frame
        sta half
        lda #<622                   ; tics per frame * 256: 145.645 / 59.92
        sta ticadd
        lda #>622
        sta ticadd+1
        lda PAL
        and #$0E
        bne ntsc
        lda #156
        sta half
        lda #<748                   ; PAL: 145.645 / 49.86
        sta ticadd
        lda #>748
        sta ticadd+1
ntsc
        lda sdev                    ; the disk: the "loading" screen stays on
        beq ntsc_d
        lda #0
        sta SDMCTL                  ; ANTIC off: full CPU speed, VBXE draws all
        beq ntsc_c
ntsc_d  lda #16
        sta dotc
        sta booting
ntsc_c
        lda #1                      ; overlap on by default (O toggles)
        sta overlap
        lda #$00
        sta COLOR4
        ldy #VB_VIDEO_CONTROL
        lda #0
        sta (vbx),y
        ldy #VB_MEMAC_CTRL
        lda #MEMAC_ON
        sta (vbx),y
        jsr bank0

        jsr load_toc                ; table of contents, tiles, sprites
        jsr xdetect                 ; extended RAM for a cache (disk only)
        jsr load_vram
        jsr load_bank               ; game logic -> extended bank 0
        jsr load_bank1              ; world map code -> extended bank 1
        jsr snd_load                ; the sound header, POKEY
        jsr pal_init
        ldx #xdl_len-1              ; XDL into VRAM $000000
xi_l    lda xdl_tpl,x
        sta WIN,x
        dex
        bpl xi_l
        ldy #VB_XDL_ADR0
        lda #<VR_XDL
        sta (vbx),y
        iny
        lda #>VR_XDL
        sta (vbx),y
        iny
        lda #^VR_XDL
        sta (vbx),y

        lda #<(WIN+VR_LISTA)        ; the two fixed blitter lists
        sta lp
        lda #>(WIN+VR_LISTA)
        sta lp+1
        lda #<VR_BUFA
        sta racc
        lda #>VR_BUFA
        sta racc+1
        lda #^VR_BUFA
        sta racc+2
        jsr build_list
        lda #<(WIN+VR_LISTB)
        sta lp
        lda #>(WIN+VR_LISTB)
        sta lp+1
        lda #<VR_BUFB
        sta racc
        lda #>VR_BUFB
        sta racc+1
        lda #^VR_BUFB
        sta racc+2
        jsr build_list

        lda #1
        sta vbilock
        lda #6                      ; immediate VBI
        ldx #>vbi
        ldy #<vbi
        jsr SETVBV

        jsr new_game
        lda #0                      ; the title screen first
        jsr load_pics
        jsr load_title
        lda #0                      ; ANTIC off, the VBXE screen on
        sta SDMCTL
        sta booting
        sta vbilock                 ; (the VBI puts the title's view in the XDL
xo_w    lda pend                    ;  first: no flash of an old buffer)
        bne xo_w
        lda RTCLOK+2
xo_f    cmp RTCLOK+2
        beq xo_f
        ldy #VB_VIDEO_CONTROL
        lda #VC_XDL_ENABLED|VC_NO_TRANS
        sta (vbx),y
        jsr menu_run                ; title, main menu: a game starts
        lda RTCLOK+2
        sta lastclk

; ---------------------------------------------------------------------------
main_loop
wait    lda RTCLOK+2
        cmp lastclk
        beq wait
        tax
        sec
        sbc lastclk                 ; frames since last pass (1 = on time)
        stx lastclk
        sec
        sbc #1
        beq on_time
        cmp #3                      ; (after loading: no catching up)
        bcs wt_2
        tax                         ; the missed frames' game time isn't lost
wt_1    lda ticacc
        clc
        adc ticadd
        sta ticacc
        lda ticacc+1
        adc ticadd+1
        sta ticacc+1
        inc drops
        bne wt_3
        inc drops+1
wt_3    dex
        bne wt_1
wt_2
on_time
        jsr keys
        jsr game_frame
        jmp main_loop

; ---- overlay address for the VBI: front base + fy*336 + fx ----------------
; set_view: move the overlay only. set_view_a: A = 1 overlay, 3 overlay and
; start the list at VR_SLIST. Both go to the VBI in ONE store to pend, so an
; interrupt can never see half of the request.
set_view
        lda #1
set_view_a
        sta spend                   ; the request, published at the end
        lda #0
        sta pend
        lda sy
        and #15
        tax
        lda sx
        and #15
        clc
        adc fy_lo,x
        sta nxa
        lda fy_hi,x
        adc #0
        sta nxa+1
        lda nxa                     ; + gbase
        clc
        adc gbase
        sta nxa
        lda nxa+1
        adc gbase+1
        sta nxa+1
        lda gbase+2
        adc #0
        sta nxa+2
        lda spend
        sta pend
        rts

; ---- immediate VBI: move the overlay ----------------------------------------
vbi     lda #0                  ; no attract mode (it changes the border colour)
        sta ATRACT
        lda bypass              ; cartridge banked in: no OS VBI now
        beq vbi_0
        jmp XITVBV
vbi_0   lda vbilock
        bne vbi_x
        lda pend                    ; bit 0: move the overlay, bit 1: start the list
        beq vbi_x
        lsr @
        bcc vbi_l                   ; overlay already moved, list was waiting
        lda PORTB                   ; never write through VBXE's window over an
        pha                         ; extended bank: an Ultimate 1MB takes the
        lda pb_main                 ; write too (docs/DEVLOG.md, 1.0.2)
        sta PORTB
        ldy #VB_MEMAC_BANK
        lda #$80
        sta (vbx),y
        lda nxa
        sta WIN+xdl_ov
        lda nxa+1
        sta WIN+xdl_ov+1
        lda nxa+2
        sta WIN+xdl_ov+2
        lda curbank
        sta (vbx),y
        pla
        sta PORTB
vbi_l   lda pend
        and #2
        beq vbi_d
        ldy #VB_BLITTER
        lda (vbx),y
        beq vbi_s
        lda #2                      ; blitter busy: start the list next frame
        sta pend
        jmp SYSVBV
vbi_s   ldy #VB_BL_ADR0
        lda #<VR_SLIST
        sta (vbx),y
        iny
        lda #>VR_SLIST
        sta (vbx),y
        iny
        lda #^VR_SLIST
        sta (vbx),y
        iny
        lda #1
        sta (vbx),y
vbi_d   lda #0
        sta pend
vbi_x   lda vbilock
        bne vbi_y
        lda lightson                ; TurnLightsOn / TurnLightsOff
        cmp palon
        beq vbi_y
        sta palon
        jsr pal_set
vbi_y   jmp SYSVBV

; ---- keyboard ---------------------------------------------------------------
keys    lda CH
        cmp #$FF
        jeq k_x
        ldx #$FF
        stx CH
        cmp #$2F                    ; Q: sound off / on
        bne k_q
        lda sndoff
        eor #1
        sta sndoff
        lda #0
        sta sact
        sta AUDC2
        rts
k_q     cmp #$3E                    ; S: save (on the world map)
        bne k_0
        jmp save_menu
k_0     cmp #$0C                    ; Return: the status screen
        bne k_e
        jmp show_status
k_e     cmp #$1C                    ; Esc: quit to the title screen? (AskQuit)
        bne k_t
        jmp ask_quit
k_t
        .ifdef TESTKEYS             ; ---- test builds only ----
        cmp #$28                    ; R: a new game, on the world map
        bne k_1
        jsr new_game
        jmp load_map
k_1     cmp #$23                    ; N: next level
        bne k_2
        ldx level
        inx
        cpx toc+128
        bcc k_go
        ldx #0
k_go    txa
        pha
        jsr new_game                ; picking a level starts a new game
        lda #1                      ; (test keys: no world map until R)
        sta direct
        pla
        jmp load_level
k_2     cmp #$0A                    ; P: previous level
        bne k_3b
        ldx level
        dex
        bpl k_go
        ldx toc+128
        dex
        jmp k_go
k_3b    cmp #$12                    ; C: next control scheme
        bne k_5
        ldx scheme
        inx
        cpx #3
        bcc k_c
        ldx #0
k_c     stx scheme
        rts
k_5     cmp #$2D                    ; T: the original's C+T+Space cheat
        bne k_6
        lda #1
        sta pogo
        lda #100
        sta ammo
        lda #0
        sta ammo+1
        lda #15
        sta kcards
        rts
k_6     cmp #$3A                    ; D: this level is done
        bne k_7
        lda mapmode
        bne k_x
        lda #1
        sta done
        rts
k_7     cmp #$38                    ; F: one more city saved (seven at most)
        bne k_6b
        lda parts
        cmp #$7F
        beq k_x
        sec
        rol @
        sta parts
        and #$7F
        sta parts
        rts
k_6b    cmp #$0D                    ; I: check the map's hidden data
        bne k_6c
        lda mapmode
        cmp #1
        bne k_x
        jsr dg_now
        jmp dg_show
k_6c    cmp #$16                    ; X: the Earth explodes
        bne k_6d
        jmp fin_boomst
k_6d    cmp #$2A                    ; E: the happy end, with all eight cities
        bne k_6e
        lda #$FF
        sta parts
        jmp fin_start
k_6e    ldx #9                      ; 1-9, 0
k_4     cmp keytab,x
        beq k_lv
        dex
        bpl k_4
k_x     rts
k_lv    cpx toc+128
        bcs k_x
        jmp k_go
        .else
k_x     rts
        .endif

        .ifdef TESTKEYS
keytab  dta $1F,$1E,$1A,$18,$1D,$1B,$33,$35,$30,$32     ; 1..9, 0
        .endif

; ---- redraw the back buffer for tile origin (tx, ty), then swap -------------
redraw  lda RTCLOK+2
        sta t0c
        lda VCOUNT
        sta t0v
        ldx rlist                   ; list A or B
        lda list_lo,x
        sta lp
        lda list_hi,x
        sta lp+1
        lda #0
        sta row
        lda overlap
        beq rd_all
        lda #2                      ; overlap: patch 2 rows, start, patch the rest
        jsr patch_rows
        jsr blit_start
        lda #ROWS
        jsr patch_rows
        jsr lap
        sta tpatch
        stx tpatch+1
        jmp rd_wait
rd_all  lda #ROWS
        jsr patch_rows
        jsr lap
        sta tpatch
        stx tpatch+1
        jsr blit_start
rd_wait ldy #VB_BLITTER
rd_w    lda (vbx),y
        bne rd_w
        jsr lap
        sta ttotal
        stx ttotal+1
        cpx tmax+1                  ; keep the worst
        bcc rd_m
        bne rd_m2
        cmp tmax
        bcc rd_m
rd_m2   sta tmax
        stx tmax+1
rd_m    inc redraws
        bne rd_n
        inc redraws+1
rd_n    ldx rlist                   ; the screen now starts at that list's base
        lda #0
        sta gbase
        lda buf_mid,x
        sta gbase+1
        lda buf_hi,x
        sta gbase+2
        lda tx
        sta ftx
        lda ty
        sta fty
        rts

; start the back list (VRAM address of the list)
blit_start
        ldx rlist
        ldy #VB_BL_ADR0
        lda #<VR_LISTA
        cpx #0
        beq bs_1
        lda #<VR_LISTB
bs_1    sta (vbx),y
        iny
        lda #>VR_LISTA
        cpx #0
        beq bs_2
        lda #>VR_LISTB
bs_2    sta (vbx),y
        iny
        lda #0
        sta (vbx),y
        iny
        lda #1
        sta (vbx),y
        rts

; scanlines since t0c/t0v -> A (lo), X (hi)
lap     lda VCOUNT
        sec
        sbc t0v
        sta tmp
        lda #0
        sbc #0
        sta tmp+1                   ; tmp = vcount difference (signed)
        lda RTCLOK+2
        sec
        sbc t0c
        tax                         ; whole frames
        beq lp_2
lp_1    lda tmp
        clc
        adc half
        sta tmp
        bcc lp_1b
        inc tmp+1
lp_1b   dex
        bne lp_1
lp_2    lda tmp+1                   ; started just after the clock ticked: wrap
        bpl lp_3
        lda tmp
        clc
        adc half
        sta tmp
        lda tmp+1
        adc #0
        sta tmp+1
        jmp lp_2
lp_3    asl tmp                     ; VCOUNT counts 2 scanlines
        rol tmp+1
        lda tmp
        ldx tmp+1
        rts

; patch source addresses of rows [row .. A-1] in the list at (lp)
; row and lp advance; map rows from rowlo/rowhi + tx
patch_rows
        sta tmp+1                   ; end row
pr_row  lda row
        cmp tmp+1
        bcc pr_go
        rts
pr_go   lda row
        clc
        adc ty
        tay
        lda rowlo,y
        clc
        adc tx
        sta mp
        lda rowhi,y
        adc #0
        sta mp+1
        lda lp                      ; second half of the row: entries 12..20
        clc
        adc #<(12*BCB_SIZE)
        sta lp2
        lda lp+1
        adc #>(12*BCB_SIZE)
        sta lp2+1
        icl 'patchrow.inc'
        lda lp                      ; next row of the list
        clc
        adc #<(COLS*BCB_SIZE)
        sta lp
        lda lp+1
        adc #>(COLS*BCB_SIZE)
        sta lp+1
        inc row
        jmp pr_row

; ---- build a fixed list at (lp) for the buffer at racc (24-bit) ------------
build_list
        lda #0
        sta row
bl_row  lda racc
        sta acc
        lda racc+1
        sta acc+1
        lda racc+2
        sta acc+2
        lda #0
        sta col
bl_col  ldy #BCB_SIZE-1
bl_t    lda bcb_tile,y
        sta (lp),y
        dey
        bpl bl_t
        ldy #6                      ; destination
        lda acc
        sta (lp),y
        iny
        lda acc+1
        sta (lp),y
        iny
        lda acc+2
        sta (lp),y
        lda acc                     ; next tile: +16
        clc
        adc #16
        sta acc
        bcc bl_1
        inc acc+1
        bne bl_1
        inc acc+2
bl_1    lda lp
        clc
        adc #BCB_SIZE
        sta lp
        bcc bl_2
        inc lp+1
bl_2    inc col
        lda col
        cmp #COLS
        bne bl_col
        lda racc+1                  ; next row: +16*336 = 5376 = $1500
        clc
        adc #$15
        sta racc+1
        bcc bl_3
        inc racc+2
bl_3    inc row
        lda row
        cmp #ROWS
        bne bl_row
        lda lp                      ; last entry: no NEXT
        sec
        sbc #1
        sta lp
        bcs bl_4
        dec lp+1
bl_4    ldy #0
        lda #BM_COPY
        sta (lp),y
        rts

; ---- level load: copy tables + map from VRAM, reset the view --------------
load_level
        sta level
        lda #0
        sta mapmode
        lda #1
        sta vbilock
        lda level                   ; stream the level from storage
        asl @
        asl @
        tax
        lda toc+64,x
        sta spg
        lda toc+65,x
        sta spg+1
        lda toc+66,x
lm_go   sta lnpg
        lda spg
        sta lspg
        lda spg+1
        sta lspg+1
        lda #8                      ; tries
        sta ltry
lm_try  lda lspg
        sta spg
        lda lspg+1
        sta spg+1
        lda lnpg
        sta npg
        lda #0
        sta npg+1
        lda #<(VR_LEVEL>>8)
        sta vpg
        lda #>(VR_LEVEL>>8)
        sta vpg+1
        jsr load_pages
        jsr lm_sum                  ; as the converter wrote it?
        beq lm_ok
        inc lbad
        lda #1                      ; no: read it again, not from the RAM cache
        sta xskip
        dec ltry
        bne lm_try
        lda #1                      ; never right: say so (game_frame)
        sta lfail
lm_ok   lda #0
        sta xskip
        jmp start_level
lnpg    dta 0
lspg    dta a(0)
ltry    dta 0
lfail   dta 0                       ; the data stayed bad
lbad    dta 0                       ; bad loads since the start (I key)

; the level data in VRAM: Z=1 if the sum of its bytes, without header bytes
; 44 and 45, is the word stored there
lm_sum  lda #<VR_LEVEL
        sta va
        lda #>VR_LEVEL
        sta va+1
        lda #^VR_LEVEL
        sta va+2
        jsr vwin
        lda #<WIN
        sta src
        lda #>WIN
        sta src+1
        ldx lnpg
        jsr msum
        ldx #1
lm_s1   lda num
        sec
        sbc WIN+44,x
        sta num
        bcs lm_s2
        dec num+1
lm_s2   dex
        bpl lm_s1
        lda num
        eor WIN+44
        sta num
        lda num+1
        eor WIN+45
        ora num
        pha
        jsr bank0
        pla
        rts

; X pages at src -> num (16-bit sum)
msum    ldy #0
        sty num
        sty num+1
ms_l    lda (src),y
        clc
        adc num
        sta num
        bcc ms_1
        inc num+1
ms_1    iny
        bne ms_l
        inc src+1
        dex
        bne ms_l
        rts

; the world map (TOC +132), then start it like a level
load_map
        lda #16
        sta level
        lda #1
        sta mapmode
        sta vbilock
        lda toc+132
        sta spg
        lda toc+133
        sta spg+1
        lda toc+134
        jmp lm_go

; (re)start the level from the copy in VRAM: tables, map, Keen
start_level
        lda #1
        sta vbilock
        lda #<VR_LEVEL
        sta va
        lda #>VR_LEVEL
        sta va+1
        lda #^VR_LEVEL
        sta va+2
        lda #8                      ; tries for the copy to RAM
        sta ltry
sl_copy jsr vwin                    ; level blob starts at offset 0
        ldx #47                     ; level header (48 bytes)
ll_h    lda WIN,x
        sta lvtab,x
        dex
        bpl ll_h
        ldx #0                      ; animated tile indices
ll_a    lda WIN+48,x
        sta ANLIST,x
        inx
        cpx #208
        bne ll_a
        ldx #0                      ; tile tables
ll_t    lda WIN+$100,x
        sta tmid,x
        lda WIN+$200,x
        sta thi,x
        lda WIN+$300,x
        sta tflag,x
        lda WIN+$400,x
        sta INTILE,x
        lda WIN+$D00,x
        sta TNLO,x
        lda WIN+$E00,x
        sta TNHI,x
        inx
        bne ll_t
        lda #<(WIN+$500)            ; animation frames -> AMID/AHI (2K)
        sta src
        lda #>(WIN+$500)
        sta src+1
        lda #<AMID
        sta dst
        lda #>AMID
        sta dst+1
        lda #<$800
        sta len
        lda #>$800
        sta len+1
        jsr copy
        ldx #0                      ; spawn list -> SPAWN (the bank reads it)
ll_sp   lda WIN+$F00,x
        sta SPAWN,x
        inx
        bne ll_sp
        lda #<(WIN+$1000)           ; map -> MAP
        sta src
        lda #>(WIN+$1000)
        sta src+1
        lda #<MAP
        sta dst
        lda #>MAP
        sta dst+1
        lda #<(MAP_END-MAP)
        sta len
        lda #>(MAP_END-MAP)
        sta len+1
        jsr copy
        lda #>(WIN+$1000)           ; is the map in RAM what is in VRAM?
        sta src+1
        lda #>MAP
        sta dst+1
        ldy #0
        sty src
        sty dst
        ldx #>(MAP_END-MAP)
sl_v    lda (src),y
        cmp (dst),y
        bne sl_vbad
        iny
        bne sl_v
        inc src+1
        inc dst+1
        dex
        bne sl_v
        beq sl_vok
sl_vbad inc rfix                    ; no: the cartridge off, once more
        lda sdev
        beq sl_vb1
        jsr cart_off
sl_vb1  dec ltry
        jne sl_copy
        lda #1
        sta lfail
sl_vok  jsr bank0

        lda lvtab
        sta lvw
        lda lvtab+1
        sta lvh
        lda #<MAP                   ; row table: MAP + i*width, 128 rows
        sta rowlo
        lda #>MAP
        sta rowhi
        ldx #1
rt_l    lda rowlo-1,x
        clc
        adc lvw
        sta rowlo,x
        lda rowhi-1,x
        adc #0
        sta rowhi,x
        inx
        bpl rt_l

        ldx #<lv_setup              ; bank: bounds, Keen's start
        ldy #>lv_setup
        jsr far_call
        jsr level_init
        lda mapmode                 ; the world map: entrances, done marks, Keen
        beq sl_m
        cmp #2
        bne sl_f
        jsr title_setup             ; the title screen
        jmp sl_m0
sl_f    cmp #3
        bne sl_wm
        ldx #<fin_setup             ; the ending (bank 1)
        ldy #>fin_setup
        jsr far_call1
        jmp sl_m0
sl_wm
        .ifdef TESTKEYS
        jsr dg_load
        .endif
        ldx #<map_setup
        ldy #>map_setup
        jsr far_call1
        .ifdef TESTKEYS
        ldx #4
        jsr dg_ram
        .endif
sl_m0   lda #0
        sta ndirty                  ; (the first draw is a full one)
sl_m    jsr cover_clear_all
        lda #0                      ; no list entry is known to hold anything
        ldx #MAXBCB+1
ki_l    sta bcbkind,x
        dex
        bpl ki_l
        lda #0
        sta spend
        sta pend                    ; no request left over from the last level
        sta nold
        sta tmax
        sta tmax+1
        sta drops
        sta drops+1
        sta redraws
        sta redraws+1
        sta ticacc
        sta ticacc+1
        sta lticks
        sta lticks+1
        lda #$FF                    ; force a full first draw
        sta ftx
        jsr render                  ; tiles + Keen, then show
        lda #0                      ; the first draw doesn't count as worst
        sta tmax
        sta tmax+1
        lda RTCLOK+2
        sta lastclk
        inc starts                  ; (last: the level is fully started)
        lda #0
        sta vbilock
        rts

; ---- palette: EGA colours as overlay palette 1 ------------------------------
pal_init
        ldy #VB_PSEL
        lda #1
        sta (vbx),y
        ldy #VB_CSEL
        lda #0
        sta (vbx),y
        ldx #0
pi_l    ldy #VB_CR
        lda ega_pal,x
        sta (vbx),y
        ldy #VB_CG
        lda ega_pal+1,x
        sta (vbx),y
        ldy #VB_CB
        lda ega_pal+2,x
        sta (vbx),y
        inx
        inx
        inx
        cpx #51
        bne pi_l
        rts

; the lights: A = 1 the usual colours, A = 0 the dark ones (colors[1]: 0-7
; black, 8-15 the dim colours 0-7). Called in the vertical blank.
pal_set tax
        ldy #VB_PSEL
        lda #1
        sta (vbx),y
        dey                         ; VB_CSEL
        lda #0
        sta (vbx),y
        cpx #0
        bne pi_1                    ; (X = 1 -> 0 below)
        ldx #24
ps_l    ldy #VB_CR
        lda #0
        sta (vbx),y
        iny
        sta (vbx),y
        iny                         ; VB_CB: on to the next colour
        sta (vbx),y
        dex
        dex
        dex
        bne ps_l
        ; X = 0: colours 0-7 of the table follow
        lda #24
        dta $2C
pi_1    lda #51
        ldx #0
        sta ps_end+1
ps_m    ldy #VB_CR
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
ps_end  cpx #51
        bne ps_m
        rts

; ===========================================================================
;  numbers for the windows (wdec): put_score into the scratch line
; ===========================================================================
; score (32-bit) as 8 digits
put_score
        ldx #3
psc_c   lda score,x
        sta sc4,x
        dex
        bpl psc_c
        ldx #0                      ; powers of ten 10^7 .. 10^0
psc_d   lda #0
        sta digit
psc_s   lda sc4                     ; subtract while it fits
        sec
        sbc p10_0,x
        sta sct
        lda sc4+1
        sbc p10_1,x
        sta sct+1
        lda sc4+2
        sbc p10_2,x
        sta sct+2
        lda sc4+3
        sbc #0
        bcc psc_o
        sta sc4+3
        lda sct
        sta sc4
        lda sct+1
        sta sc4+1
        lda sct+2
        sta sc4+2
        inc digit
        lda digit
        cmp #9
        bcc psc_s
psc_o   lda digit
        ora #'0'
        stx sct+3
        jsr putc
        ldx sct+3
        inx
        cpx #8
        bne psc_d
        rts
p10_0   dta <10000000,<1000000,<100000,<10000,<1000,<100,<10,<1
p10_1   dta >10000000,>1000000,>100000,>10000,>1000,>100,>10,>1
p10_2   dta ^10000000,^1000000,^100000,^10000,^1000,^100,^10,^1
sc4     .ds 4
sct     .ds 4

; text buffer: putc stores (wdec's scratch line)
putc    ldx spos
        sta stext,x
        inc spos
        rts

; ===========================================================================
;  data
; ===========================================================================
msg_novbxe
        dta c'KEEN 2 VBXE needs a VBXE with the FX core.',$9B
msg_end
msg_load
        dta $7D,$9B,c'  COMMANDER KEEN 2 VBXE  v1.0.2'
        .ifdef TESTKEYS
        dta c' TEST'
        .endif
        dta $9B,$9B
        dta c'  Loading, please wait.',$9B,$9B,c'  '
msg_load_end
msg_no128
        dta c'KEEN 2 VBXE needs 128K (130XE banks).',$9B
msg_no128e
pb_main .ds 1
pb_bank .ds 1

; buffer bases for the overlay address (middle and high bytes; low = 0)
buf_mid dta >VR_BUFA, >VR_BUFB
buf_hi  dta ^VR_BUFA, ^VR_BUFB
list_lo dta <(WIN+VR_LISTA), <(WIN+VR_LISTB)
list_hi dta >(WIN+VR_LISTA), >(WIN+VR_LISTB)

; fy * 336, fy = 0..15
fy_lo   :16 dta <(#*BUF_W)
fy_hi   :16 dta >(#*BUF_W)

; one 16x16 tile copy: src(3) src_step_y(2) src_step_x(1) dst(3)
; dst_step_y(2) dst_step_x(1) width-1(2) height-1(1) and xor coll zoom patt ctrl
bcb_tile
        dta 0,0,0, a(16), 1
        dta 0,0,0, a(BUF_W), 1
        dta a(15), 15, $FF, 0, 0, 0, 0, BM_COPY|BM_NEXT

; XDL: 24 blank lines, 200-line playfield, 2 blank, 8-line status line
xdl_tpl dta a(XDLC_OVOFF|XDLC_RPTL), 23
        dta a(XDLC_GMON|XDLC_RPTL|XDLC_OVADR|XDLC_ATT), VIEW_H-1
xdl_ov  = *-xdl_tpl
        dta b(<VR_BUFA), b(>VR_BUFA), b(^VR_BUFA), a(BUF_W)
        dta b($11), b($FF)
        dta a(XDLC_OVOFF|XDLC_RPTL|XDLC_END), 1   ; (no status line any more)
xdl_len = *-xdl_tpl

; standard EGA palette
ega_pal dta $00,$00,$00, $00,$00,$AA, $00,$AA,$00, $00,$AA,$AA
        dta $AA,$00,$00, $AA,$00,$AA, $AA,$55,$00, $AA,$AA,$AA
        dta $55,$55,$55, $55,$55,$FF, $55,$FF,$55, $55,$FF,$FF
        dta $FF,$55,$55, $FF,$55,$FF, $FF,$FF,$55, $FF,$FF,$FF
        dta $00,$00,$00             ; 16: black that the blitter won't skip

        icl '../build/sprites.inc'
        icl 'keengame.inc'
        icl 'keenm3.inc'
        icl 'msprite.inc'
        .ifdef TESTKEYS
        icl 'mapdiag.inc'
        .endif
        icl 'storage.inc'
        icl 'win.inc'
        icl 'menu.inc'
        icl 'screens.inc'
        icl 'snd.inc'
        icl '../build/picinfo.inc'


prog_end

; ===========================================================================
;  logic bank: loaded to extended bank 0, runs at $4000 (far_call)
; ===========================================================================
        org $4000
bank_start
lv_setup
        jsr set_bounds
        jsr objects_clear           ; objlist: Keen's old x only, then LoadLevel
        lda #0
        sta pobjcount
        lda #3                      ; cyan border
        sta border
        jsr set_border
        jsr spawn_all
        jsr reset_keen
        jsr rnd_init
        jmp objects_init
        icl 'keenlogic.inc'
        icl 'keenm3l.inc'
        icl 'objects.inc'
        icl 'enemies.inc'
        icl 'actors.inc'
        icl 'rays.inc'
        icl 'sprprep.inc'
        icl '../build/hitbox.inc'
bank_end
        .if bank_end > OB
        .error 'logic bank code runs into the object table'
        .endif
        .if bank_end > $8000
        .error 'logic bank over 16K'
        .endif
; ===========================================================================
;  map bank: extended bank 1 at $4000 (far_call1)
; ===========================================================================
        org $4000
bank1_start
        icl 'map.inc'
bank1_end
        .if bank1_end > $8000
        .error 'map bank over 16K'
        .endif
        org prog_end
; runtime tables in the load buffer area (free once loading is done)
tmid    = RTAB              ; tile -> VRAM middle byte
thi     = RTAB+$100         ;         VRAM high byte
tflag   = RTAB+$200         ; wall flags
rowlo   = RTAB+$300         ; map row addresses (128 rows)
rowhi   = RTAB+$380
lvtab   = RTAB+$400         ; level header (48 bytes)
stext   = RTAB+$430         ; status line text, shown text
sshown  = RTAB+$458
        .if (MAP-RTAB) < $480
        .error 'runtime tables overlap the map'
        .endif
        .if prog_end > WIN
        .error 'program runs into the MEMAC window'
        .endif
