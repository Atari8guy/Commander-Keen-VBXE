; generated: patch the source address of the 21 tile copies in one row
; in: mp = map row + tx, lp = first entry of the row, lp2 = lp + 252
; 33 cycles per tile
        ldy #0
        lda (mp),y
        tax
        lda tmid,x
        ldy #1
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #1
        lda (mp),y
        tax
        lda tmid,x
        ldy #22
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #2
        lda (mp),y
        tax
        lda tmid,x
        ldy #43
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #3
        lda (mp),y
        tax
        lda tmid,x
        ldy #64
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #4
        lda (mp),y
        tax
        lda tmid,x
        ldy #85
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #5
        lda (mp),y
        tax
        lda tmid,x
        ldy #106
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #6
        lda (mp),y
        tax
        lda tmid,x
        ldy #127
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #7
        lda (mp),y
        tax
        lda tmid,x
        ldy #148
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #8
        lda (mp),y
        tax
        lda tmid,x
        ldy #169
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #9
        lda (mp),y
        tax
        lda tmid,x
        ldy #190
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #10
        lda (mp),y
        tax
        lda tmid,x
        ldy #211
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #11
        lda (mp),y
        tax
        lda tmid,x
        ldy #232
        sta (lp),y
        lda thi,x
        iny
        sta (lp),y
        ldy #12
        lda (mp),y
        tax
        lda tmid,x
        ldy #1
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #13
        lda (mp),y
        tax
        lda tmid,x
        ldy #22
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #14
        lda (mp),y
        tax
        lda tmid,x
        ldy #43
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #15
        lda (mp),y
        tax
        lda tmid,x
        ldy #64
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #16
        lda (mp),y
        tax
        lda tmid,x
        ldy #85
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #17
        lda (mp),y
        tax
        lda tmid,x
        ldy #106
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #18
        lda (mp),y
        tax
        lda tmid,x
        ldy #127
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #19
        lda (mp),y
        tax
        lda tmid,x
        ldy #148
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
        ldy #20
        lda (mp),y
        tax
        lda tmid,x
        ldy #169
        sta (lp2),y
        lda thi,x
        iny
        sta (lp2),y
