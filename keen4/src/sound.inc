; ===========================================================================
;  sound.inc - the PC speaker's sounds and the AdLib music on POKEY. tools/sound.py made
;  the data and describes it; rules: id_sd.c (Omnispeak, GPL v2 or later).
;
;  play notes what is asked for. The VBI starts it, reads the data in VRAM ahead into a small ring
;  and plays the music; the timer 4 IRQ (280 a second) changes the effect's tone. Channels 1 + 2:
;  melody, 3: second voice or the effect, 4: bass and drums, or the timer while an effect plays.
; ===========================================================================
AUDF1=$D200
AUDF2=$D202
AUDC1=$D201
AUDC2=$D203
AUDF3=$D204
AUDC3=$D205
AUDF4=$D206
AUDC4=$D207
AUDCTL=$D208
IRQEN=$D20E
SKCTL=$D20F
POKMSK=$10
SOUNDR=$41
CRITIC=$42
VTIMR4=$0214
SNDVAR=$0340
sndp=$43                              ; (DOS's, and there is none)

.macro SND                          ; (only A changes)
        lda #SN_:1
        jsr play
.endm

; SD_PlaySound: effect A, if it is as important as the one playing (X, Y and the flags stay)
play    php
        stx pl_x
        tax
        lda s_pri,x
        cmp curpri
        bcc pl_1
        inx
        stx sreq
        sta curpri
pl_1    ldx pl_x
        plp
        rts
; SD_WaitSoundDone
sndwait lda curpri
        bne sndwait
        rts

; POKEY as we need it: at the start, and after the disk used it
sndini  lda #3
        sta SKCTL
        lda #$50
        sta AUDCTL
        lda #0
        sta AUDC1
        sta SOUNDR
        lda fxon                    ; (an effect goes on where it was)
        cmp #1
        beq fxirq
        cmp #2
        beq fxirq
        rts
fxirq   lda #226
        sta AUDF4
        lda #0
        sta AUDC4
        lda POKMSK
        ora #4
        bne io_1
irqoff  lda POKMSK
        and #$FB
io_1    sta POKMSK
        sta IRQEN
        rts
; before a disk sector is read: quiet until some frames after the last one
sndoff  lda #12
        sta squiet
        jsr irqoff
        lda #0
        ldx #7
sz_1    sta AUDF1,x
        dex
        bpl sz_1
        rts

; music: off; on, from window address A (low), X, in window bank Y
muoff   lda #0
        sta muon
        sta mvv
        sta mvv+1
        sta mvv+2
        sta mpv
        rts
mulevel lda #0                      ; the level's song
        ldx HDR+37
        ldy HDR+38
mustart pha
        jsr muoff
        pla
        sta mst_lo
        stx mst_hi
        sty mst_b
        jsr muback
mu_on   lda #1                      ; (0: he wants no music, see menu.inc)
        sta mwait
        sta muon
        rts
muback  lda mst_lo
        sta st_lo+1
        lda mst_hi
        sta st_hi+1
        lda mst_b
        sta st_b+1
        rts

; next byte of stream X: 0 effect, 1 music
mget    ldx #1
sget    lda st_b,x
        ldy #$1F
        sta (vbx),y
        lda st_lo,x
        sta sndp
        lda st_hi,x
        sta sndp+1
        inc st_lo,x
        bne sg_1
        inc st_hi,x
        lda st_hi,x
        cmp #>[WIN+$1000]
        bne sg_1
        lda #>WIN
        sta st_hi,x
        inc st_b,x
sg_1    ldy #0
        lda (sndp),y
        rts

; ---- once a frame, from the VBI: vt = tics since the last one --------------------------
sndvbi  lda squiet
        beq sv_1
        lda CRITIC
        bne sv_x
        dec squiet
        bne sv_x
        jmp sndini
sv_x    rts
sv_1    ldx sreq
        beq sv_2
        lda irqin                   ; (not while the IRQ is at its data)
        bne sv_2
        jsr irqoff                  ; a new effect
        dex
        lda s_pri,x
        sta curpri
        txa
        asl @
        asl @
        ldx #0
        stx sreq
        stx fxon
        stx rgr
        stx rgw
        sta st_lo
        lda #SNDHI
        sta st_hi
        lda #SNDBK
        sta st_b
        jsr sget                    ; where it is
        pha
        jsr sget
        pha
        jsr sget
        pha
        jsr sget
        sta frun
        pla
        sta st_b
        pla
        sta st_hi
        pla
        sta st_lo
        lda frun
        beq sv_3
        jsr sget                    ; a single tone: no need for the timer
        sta AUDF3
        lda #$A8
        sta AUDC3
        bne sv_m
sv_3    lda #1
        sta shold
        sta fxon
        bne sv_4
sv_2    lda frun
        beq sv_5
        dec frun
        bne sv_m
sv_6    lda #0                      ; it is over
        sta fxon
        sta curpri
        beq sv_m
sv_5    lda fxon
        beq sv_m
        cmp #3
        beq sv_6
        cmp #2
        beq sv_m
sv_4    lda rgw                     ; fill the ring
        sec
        sbc rgr
        and #7
        cmp #6
        bcs sv_7
        ldx #0
        jsr sget
        ldy rgw
        sta rv,y
        tya
        pha
        jsr sget
        tax
        pla
        tay
        txa
        sta rn,y
        iny
        tya
        and #7
        sta rgw
        txa
        bne sv_4
        inc fxon                    ; (2: all read)
sv_7    jsr fxirq

sv_m    lda muon
        beq sv_o
sv_t    lda vt
        beq sv_o
        dec vt
        jsr mtic
        jmp sv_t
sv_o    lda curbank                 ; the window as it was
        ldy #$1F
        sta (vbx),y
        lda mvf                      ; ---- to POKEY
        sta AUDF1
        lda m_hi
        sta AUDF2
        lda mvv
        beq *+4
        ora #$A0
        sta AUDC2
        lda fxon
        ora frun
        bne sv_8
        lda mvf+1
        sta AUDF3
        lda mvv+1
        beq *+4
        ora #$A0
        sta AUDC3
sv_8    lda fxon
        bne sv_9
        ldx mpf
        lda mpv
        beq sv_b
        ora mpc
        bne sv_a
sv_b    ldx mvf+2
        lda mvv+2
        beq sv_a
        ora mvdist+2
sv_a    stx AUDF4
        sta AUDC4
sv_9    rts

; a tic of the music
mtic    lda mpv                      ; drums fade fast
        beq mt_2
        sec
        sbc #2
        bcs mt_1
        lda #0
mt_1    sta mpv
mt_2    ldx #2
mt_3    lda mvd,x
        beq mt_4
        dec mvc,x
        bne mt_4
        sta mvc,x
        lda mvv,x
        beq mt_4
        dec mvv,x
mt_4    dex
        bpl mt_3
        dec mwait
        bne mt_x
mt_5    jsr mget                    ; an event
        sta mh
        cmp #0
        bne mt_6
        jsr muback                  ; the end: from the start
        jmp mt_5
mt_6    lsr @
        lsr @
        lsr @
        lsr @
        bne mt_7
        jsr mget
mt_7    sta mwait
        lsr mh
        bcc mt_8
        jsr mget
        sta mvf
        jsr mget
        sta m_hi
        lda #0
        jsr menv
mt_8    lsr mh
        bcc mt_9
        jsr mget
        sta mvf+1
        lda #1
        jsr menv
mt_9    lsr mh
        bcc mt_a
        jsr mget
        sta mvf+2
        lda #2
        jsr menv
mt_a    lsr mh
        bcc mt_x
        jsr mget
        sta mpf
        jsr mget
        pha
        and #$F0
        sta mpc
        pla
        and #15
        sta mpv
mt_x    rts
menv    sta mv                      ; voice A's envelope
        jsr mget
        ldx mv
        pha
        and #7
        tay
        lda fade,y
        sta mvd,x
        sta mvc,x
        pla
        pha
        and #8
        beq *+4
        lda #$60
        eor #$A0
        sta mvdist,x
        pla
        lsr @
        lsr @
        lsr @
        lsr @
        sta mvv,x
        rts

; ---- timer 4: the effect's next step (the OS saved A) -----------------------------------
sndirq  dec shold
        bne sq_x
        txa
        pha
        inc irqin
        ldx rgr
        cpx rgw
        beq sq_w
        lda rn,x
        beq sq_e
        sta shold
        lda rv,x
        jeq sq_1                    ; (0: a rest)
        sta AUDF3
        lda #$A8
sq_1    sta AUDC3
        inx
        txa
        and #7
        sta rgr
        dec irqin
        pla
        tax
sq_x    pla
        rti
sq_w    inc shold                   ; (not there yet)
        bne sq_2
sq_e    sta AUDC3                   ; the end
        lda #3
        sta fxon
        lda POKMSK
        and #$FB
        sta POKMSK
        sta IRQEN
sq_2    dec irqin
        pla
        tax
        pla
        rti

; its variables: in the OS's IOCBs, which nobody uses here (init.inc clears them)
st_lo   = SNDVAR+0  
st_hi   = SNDVAR+2  
st_b    = SNDVAR+4  
fxon    = SNDVAR+6              ; 1 an effect is being read, 2 all read, 3 it is over
frun    = SNDVAR+7              ; frames left of a single tone
shold   = SNDVAR+8  
rgr     = SNDVAR+9  
rgw     = SNDVAR+10 
rv      = SNDVAR+11 
rn      = SNDVAR+19 
squiet  = SNDVAR+27 
vt      = SNDVAR+28 
muon    = SNDVAR+29 
mwait   = SNDVAR+30 
mh      = SNDVAR+31 
mv      = SNDVAR+32 
mst_lo  = SNDVAR+33 
mst_hi  = SNDVAR+34 
mst_b   = SNDVAR+35 
mvf     = SNDVAR+36             ; the voices: AUDF, volume, tics for a step down, tics left
m_hi    = SNDVAR+39 
mvv     = SNDVAR+40 
mvd     = SNDVAR+43 
mvc     = SNDVAR+46 
mvdist  = SNDVAR+49 
mpf     = SNDVAR+52             ; the drum: AUDF, distortion, volume
mpc     = SNDVAR+53 
mpv     = SNDVAR+54 
pl_x    = SNDVAR+55
curpri  = SNDVAR+56              ; the importance of the one that plays; 0: none does
sreq    = SNDVAR+57              ; asked for: number + 1
irqin   = SNDVAR+58             ; 1: the IRQ has been interrupted
SNDVARS = 59
