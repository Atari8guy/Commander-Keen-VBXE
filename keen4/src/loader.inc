; ===========================================================================
;  loader.inc - load a level: header, maps, tiles; then Keen at his start. Only needed
;  while nothing is drawn: load_level (keen.asm) copies it from VRAM to CVMARK
; ===========================================================================
        jsr muoff                   ; (its song makes room for another)
        lda demo
        beq lod_1
        ldy #0                      ; (no picture yet)
        tya
        sta (vbx),y
        lda #$2C                    ; (BIT: no score box)
        sta sbx
        bne lod_2
lod_1    lda #M_ENTER
        jsr message
lod_2
        lda level
        asl @
        asl @
        tax
        lda #$FF                    ; (PAGEBUF holds something else)
        sta spg
        sta spg+1
        ldy TOC+16,x
        lda TOC+17,x
        tax
        lda #0
        sta soff
        tya
        jsr seek
        lda pbmain
        sta rdbank
        lda #HDRPG                  ; header and tile properties, animated tiles
        ldx #>HDR
        jsr unlz
        lda #ANIPG
        ldx #>ANI
        jsr unlz
        lda #INFPG                  ; map places
        ldx #>INFSAVE
        jsr unlz
        lda #TABPG                  ; where the tiles are
        ldx #>TILETAB
        jsr unlz
        jsr cdown
        lda #TAB8PG                 ; its creatures
        ldx #>TAB8
        jsr unlz
        lda #1                      ; (four of their tables have a page each)
        ldx #>s_h
        jsr unlz
        lda #1
        ldx #>s_flip
        jsr unlz
        lda #1
        ldx #>a_col
        jsr unlz
        lda #1
        ldx #>s_w
        jsr unlz
        lda HDR+30
        ldx #>LVT
        jsr unlz
        mwa HDR+32 vp               ; their sprites, by way of bank 1
        lda pbbank
        ora #4
        sta rdbank
        lda HDR+31
        jsr bkpages
        mwa HDR+35 vp               ; its song
        lda HDR+34
        jsr bkpages
        jsr cdown
        mwa #MAPPG vp               ; the planes: banks 1, 2, 3, and kept in VRAM,
        ldy #4                      ; because play changes them
ll_1    sty rdb
        tya
        ora pbbank
        sta rdbank
        lda HDR+9
        jsr bkload
        lda rdb
        clc
        adc #4
        tay
        cpy #16
        bne ll_1
        jsr cdown
        lda pbmain
        sta rdbank
        lda HDR                     ; rows: $4000 + y * width
        sta t0
        lda #0
        sta t1
        lda #$40
        sta t1+1
        ldx #0
ll_2    lda t1
        sta ROWLO,x
        clc
        adc t0
        sta t1
        lda t1+1
        sta ROWHI,x
        adc #0
        sta t1+1
        inx
        bne ll_2
        mwa #TILEPG vp              ; the tiles this level uses
        mwa #TILETAB ptr
        mwa HDR+2 cnt
        jsr tiles
        jsr cdown
        sec                         ; foreground number n: page fgbase + n
        lda vp
        sta fgbase
        lda vp+1
        sta fgbase+1
        inw vp                      ; (number 0: none)
        mwa #TILETAB+$601 ptr
        mwa HDR+4 cnt
        dew cnt
        jsr tiles
        jsr cdown
        lda demo
        beq lod_3
        lda #0
        sta rndix                   ; (and again when its creatures are there)
        sta soff
        lda TOC+TOCDEMO
        ldx TOC+TOCDEMO+1
        jsr seek
        lda pbbank
        sta rdbank
        lda #DEMOPG
        ldx #$40
        jsr unlz
        lda #>[demstub-1]           ; (when the level is ready: sl_0 returns there)
        pha
        lda #<[demstub-1]
        pha
lod_3    jsr bank0
        lda #$FF                    ; (CVMARK isn't clean)
        sta cvno
        jmp sl_0

; cnt tiles to VRAM page vp: their places in the storage image at (ptr): 512 low
; bytes, 512 high bytes, 512 bytes in the page
tiles   lda cnt
        ora cnt+1
        beq tl_x
        ldy #0
        lda (ptr),y
        pha
        inc ptr+1
        inc ptr+1
        lda (ptr),y
        tax
        inc ptr+1
        inc ptr+1
        lda (ptr),y
        sta soff
        lda ptr+1
        sec
        sbc #4
        sta ptr+1
        pla
        jsr seek
        lda ptr
        pha
        lda ptr+1
        pha
        lda cnt
        pha
        lda cnt+1
        pha
        lda #1
        ldx #>TILEBUF
        jsr unlz
        jsr vwin
        ldy #0
tl_1    lda TILEBUF,y
        sta (dst),y
        iny
        bne tl_1
        inw vp
        pla
        sta cnt+1
        pla
        sta cnt
        pla
        sta ptr+1
        pla
        sta ptr
        inw ptr
        dew cnt
        jmp tiles
tl_x    rts
        .if * > LOADER+512
        .error 'loader.inc is too long'
        .endif
