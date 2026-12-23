; ===========================================================================
;  boot.asm - boot sectors 1-3 of KEEN1.ATR (double density, 256-byte
;  sectors from sector 4). Reads the table of contents (storage page 0 =
;  sector 4), loads the program pages to $0900 and starts it with A = 0
;  (loaded from disk).
; ===========================================================================
DSKINV  = $E453
DDEVIC  = $0300
DUNIT   = $0301
DCOMND  = $0302
DSTATS  = $0303
DBUFLO  = $0304
DBUFHI  = $0305
DAUX1   = $030A
DAUX2   = $030B
DSCTLN  = $02D5             ; XL OS: bytes per sector for sectors > 3
TOCBUF  = $0600
PROG    = $0900
FIRST   = 4                 ; storage page 0 = sector 4

pg      = $F0               ; zero page: page to read (word), pages left
left    = $F2
bufp    = $F3

        org $0700
        dta 0, 3, a($0700), a(binit)

boot    lda #<256
        sta DSCTLN
        lda #>256
        sta DSCTLN+1
        lda #0                      ; table of contents -> TOCBUF
        sta pg
        sta pg+1
        lda #>TOCBUF
        sta bufp
        jsr rdpage
        lda TOCBUF+4                ; program pages -> $0900...
        sta pg
        lda TOCBUF+5
        sta pg+1
        lda TOCBUF+6
        sta left
        lda #>PROG
        sta bufp
bt_l    jsr rdpage
        inc pg
        bne bt_1
        inc pg+1
bt_1    inc bufp
        dec left
        bne bt_l
        lda #0                      ; A = 0: storage is the disk
        jmp PROG

; read storage page pg into page bufp (retries until it works)
rdpage  lda #$31
        sta DDEVIC
        lda #1
        sta DUNIT
        lda #$52                    ; 'R'
        sta DCOMND
        lda #0
        sta DBUFLO
        lda bufp
        sta DBUFHI
        lda pg
        clc
        adc #FIRST
        sta DAUX1
        lda pg+1
        adc #0
        sta DAUX2
        jsr DSKINV
        bmi rdpage
        rts

binit   rts

        .if * > $0880
        .error 'boot code over 3 sectors'
        .endif
