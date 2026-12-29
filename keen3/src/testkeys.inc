; ===========================================================================
;  testkeys.inc - test builds only (map bank): the keys T, K and C
; ===========================================================================
dgkey   = $0876             ; the test key just pressed
; T: the original's C+T+Space cheat; K: a shot at the next spark or the heart
dg_keys lda dgkey
        cmp #$2D
        bne dk_1
        lda #1
        sta pogo
        lda #100
        sta ammo
        lda #0
        sta ammo+1
        lda #15
        sta kcards
dk_1    cmp #$05
        bne dk_2
        sta krq
dk_2    cmp #$12                    ; C: next control scheme
        bne dk_4
        ldx scheme
        inx
        cpx #3
        bcc dk_5
        ldx #0
dk_5    stx scheme
dk_4    rts
