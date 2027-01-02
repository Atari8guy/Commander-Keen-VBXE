; ===========================================================================
;  unlz.inc - unpack what mkimage.py's lz packed
;
;  0-127: n + 1 bytes follow; 128-191: copy n - 126 bytes from distance
;  byte + 1; 192-255: copy n - 189 bytes from distance word + 1
; ===========================================================================

; go to byte soff of storage page A, X (low, high)
seek    cmp spg
        bne sk_1
        cpx spg+1
        beq sk_x
sk_1    sta spg
        stx spg+1
        jmp rdpage
sk_x    rts

; next byte of the storage image. Y stays
getb    ldx soff
        lda PAGEBUF,x
        inc soff
        bne sk_x
        pha
        tya
        pha
        inw spg
        jsr rdpage
        pla
        tay
        pla
        rts

; A pages to address X (high byte), PORTB = rdbank meanwhile
unlz    sta cnt
        stx dst+1
        lda #0
        sta dst
        lda rdbank
        sta PORTB
ul_1    jsr getb
        cmp #128
        bcs ul_3
        sta cnt+1                   ; bytes as they are
        ldy #0
ul_2    jsr getb
        sta (dst),y
        iny
        dec cnt+1
        bpl ul_2
        tya
        jmp ul_7
ul_3    cmp #192
        bcs ul_4
        sbc #125                    ; (C=0: - 126)
        pha
        jsr getb
        sta t0
        lda #0
        sta t0+1
        beq ul_5
ul_4    sbc #189
        pha
        jsr getb
        sta t0
        jsr getb
        sta t0+1
ul_5    clc                         ; from dst - distance - 1
        lda dst
        sbc t0
        sta ptr
        lda dst+1
        sbc t0+1
        sta ptr+1
        pla
        sta cnt+1
        ldy #0
ul_6    lda (ptr),y
        sta (dst),y
        iny
        cpy cnt+1
        bne ul_6
        tya
ul_7    clc
        adc dst
        sta dst
        bcc ul_1
        inc dst+1
        dec cnt                     ; (a page is full)
        bne ul_1
        lda pbmain
        sta PORTB
        rts
