; ===========================================================================
;  snd.inc - M6c: the PC speaker sounds on POKEY (main program)
;
;  From the reconstructed Keen 3 v1.31 source (GPL v2): IDASM.ASM
;  PlaySound and UpdateSPKR. The original sets the PC timer to 145.6 Hz and
;  each tick sends the next divisor of the sound to the speaker (0 = rest,
;  $FFFF = end); a sound starts only if its priority is at least that of
;  the one playing. Here POKEY timer 4 (15 kHz clock / 108) gives the same
;  145 Hz IRQ, and channels 1+2 joined at 1.79 MHz play the square wave
;  (mkimage.py turned the PC divisors into POKEY ones).
;
;  The sounds sit in VRAM; play_snd (callable from any bank) only asks, and
;  snd_svc copies the sound into SNDBUF at $0400 in the main program (the
;  game frame, or a window's frame wait), where the IRQ can always read it.
;  Held notes are packed ($80 nn = nn more ticks of the same).
; ===========================================================================
VR_SND  = $00D200
SNDBUF  = $0400                 ; the sound being played (up to 512 bytes, OS
                                ; cassette and FP buffers: unused here)
AUDF1   = $D200
AUDF2   = $D202
AUDC2   = $D203
AUDF4   = $D206
AUDC4   = $D207
AUDCTL  = $D208
STIMER  = $D209
SKCTLW  = $D20F
IRQEN   = $D20E
POKMSK  = $0010
VTIMR4  = $0214
SOUNDR  = $0041

; sound numbers (SNDSCK3.H)
S_WLDWALK = 1
S_WLDBLOCK = 2
S_WLDENTER = 3
S_KEENWALK = 4
S_KEENBLOK = 5
S_KEENJUMP = 6
S_KEENLAND = 7
S_KEENDIE = 8
S_GOTBONUS = 9
S_GOTITEM = 10
S_GOTPART = 11
S_KEENFIRE = 12
S_KEENPOGO = 13
S_POGOJUMP = 14
S_LVLDONE = 15
S_GAMEOVER = 16
S_HISCORE = 17
S_TELEPORT = 18
S_CHUNKSMASH = 19
S_GOINDOOR = 20
S_BUMPHEAD = 21
S_USEKEY = 22
S_CANNONFIRE = 23
S_SLAM = 24
S_CLICK = 25
S_CRYSTAL = 26
S_PLUMMET = 27
S_EXTRAMAN = 28
S_YORPBUMP = 29
S_KEENWLK2 = 30
S_YORPBOP = 31
S_GETCARD = 32
S_DOOROPEN = 33
S_YORPSCREAM = 34
S_GARGSCREAM = 35
S_GUNCLICK = 36
S_SHOTHIT = 37
S_TANKFIRE = 38
S_VORTSCREAM = 39
S_KEENSICLE = 40
S_KEENSLEFT = 41
S_ANKH = 42
S_MEEP = 43
S_MORTIMER = 44
S_FOOTSLAM = 45
NSND    = 46                    ; table entries (sound 0 is none)

sact    dta 0                   ; the IRQ is playing SNDBUF
sndpos    dta 0
curpri  dta 0                   ; SndPriority
sreq    dta 0                   ; asked for: sound,
sreqp   dta 0                   ; its priority
stick   dta 0                   ; 145 Hz ticks (inttime's low byte)
sndoff  dta 0                   ; 1: sound off (Q)
shold   dta 0                   ; ticks left of a held note
SHDR    :NSND*3 dta 0           ; priority, offset lo, offset hi

; PlaySound: A = sound. Only notes the request (any bank may call it)
; (keeps X and Y)
play_snd
        stx pls_k
        tax
        lda SHDR,x
        cmp curpri
        bcc pls_x
        cmp sreqp
        bcc pls_x
        sta sreqp
        stx sreq
pls_x   ldx pls_k
        rts
pls_k   dta 0

; start the sound asked for: VRAM -> SNDBUF (main program only)
snd_svc
        lda sreq
        jeq sss_x
        lda pb_main                 ; (called from the map bank too: its window code
        sta PORTB                   ; must never see an extended bank)
        ldx #5                      ; (callers may be using these)
sss_s   lda src,x
        pha
        dex
        bpl sss_s
        lda va
        pha
        lda va+1
        pha
        lda va+2
        pha
        ldx sreq
        lda #0
        sta sact
        sta sreq
        lda SHDR+NSND,x
        clc
        adc #<VR_SND
        sta va
        lda SHDR+NSND*2,x
        adc #>VR_SND
        sta va+1
        lda #^VR_SND
        adc #0
        sta va+2
        jsr vwin
        lda dst
        sta src
        lda dst+1
        sta src+1
        ldy #0                      ; (a tight loop: this can happen every second)
sss_c1  lda (src),y
        sta SNDBUF,y
        iny
        bne sss_c1
        cpx #NSND-1                 ; longer than a page? (from the next one's offset)
        beq sss_c2
        lda SHDR+NSND+1,x
        clc
        sbc SHDR+NSND,x
        lda SHDR+NSND*2+1,x
        sbc SHDR+NSND*2,x
        beq sss_c4
sss_c2  inc src+1
sss_c3  lda (src),y
        sta SNDBUF+$100,y
        iny
        bne sss_c3
sss_c4  jsr bank0
        lda sreqp
        sta curpri
        lda #0
        sta sreqp
        sta sndpos
        sta shold
        lda #>SNDBUF
        sta sil+2
        sta sih+2
        lda sndoff
        eor #1
        sta sact
        pla
        sta va+2
        pla
        sta va+1
        pla
        sta va
        ldx #0
sss_r   pla
        sta src,x
        inx
        cpx #6
        bne sss_r
        jmp xwbl_b                  ; (the map bank back, if it was that)
sss_x   rts

; at start-up: the header from VRAM, then POKEY
snd_load
        lda #<VR_SND
        sta va
        lda #>VR_SND
        sta va+1
        lda #^VR_SND
        sta va+2
        jsr vwin
        lda dst
        sta src
        lda dst+1
        sta src+1
        lda #<SHDR
        sta dst
        lda #>SHDR
        sta dst+1
        lda #NSND*3
        sta len
        lda #0
        sta len+1
        jsr copy
        jsr bank0
        ; (falls through)

; POKEY: channels 1+2 joined at 1.79 MHz for the tone, timer 4 for the IRQ.
; (Again after each SIO call: SIO uses channels 3 and 4.)
snd_init
        sei
        lda #<snd_irq
        sta VTIMR4
        lda #>snd_irq
        sta VTIMR4+1
        lda #3                      ; SKCTL: SIO leaves async receive mode ($13),
        sta SKCTLW                  ; which holds channels 3-4 (no timer 4 IRQ)
        lda #$51                    ; 1.79 MHz ch1, join 1+2, 15 kHz base
        sta AUDCTL
        lda #107                    ; 15.7 kHz / 108 = 145 Hz
        sta AUDF4
        lda #0
        sta AUDC2
        sta AUDC4
        sta SOUNDR                  ; (quiet disk I/O)
        lda POKMSK
        ora #$04
        sta POKMSK
        sta IRQEN
        sta STIMER
        cli
        rts

; before SIO: no timer 4 IRQs while SIO uses channels 3 and 4 for the baud rate
snd_stop
        sei
        lda POKMSK
        and #$FB
        sta POKMSK
        sta IRQEN
        lda #0
        sta AUDC2
        cli
        rts

; UpdateSPKR: the timer 4 IRQ (the OS pushed A)
snd_irq inc stick
        lda sact
        beq six
        lda shold                   ; a held note: nothing changes
        beq sih0
        dec shold
six     pla
        rti
sih0    tya
        pha
        txa
        pha
        ldy sndpos
sil     ldx SNDBUF,y                ; (self-modified: the page)
        iny
sih     lda SNDBUF,y
        iny
        bne sinw
        inc sil+2
        inc sih+2
sinw    sty sndpos
        cmp #$80                    ; $80 nn: hold it nn more ticks
        bne sie
        dex
        stx shold
        jmp sir
sie     cmp #$FF
        bne sip
        cpx #$FF
        beq sist
sip     stx AUDF1
        sta AUDF2
        stx stmp
        ora stmp
        beq sic                     ; 0: a rest
        lda #$AA                    ; pure tone, volume 10
sic     sta AUDC2
        jmp sir
sist    lda #0                      ; the end
        sta AUDC2
        sta sact
        sta curpri
sir     pla
        tax
        pla
        tay
        pla
        rti
stmp    dta 0
