; ===========================================================================
;  cart.asm - start-up bank of KEEN2.CAR (AtariMax 1 MB: 128 x 8K banks at
;  $A000; $D500+n selects bank n, $D580 switches the cartridge off).
;  The packer puts this bank at 0 and at 127, so it starts on either kind
;  of AtariMax cartridge. It copies the program from the storage image
;  (page p = bank 1 + p/32) to $0900, switches the cartridge off and starts
;  the program with A = 1 (loaded from cartridge).
;
;  The XL OS halts when the cartridge seems to disappear (TRIG3 differs from
;  GINTLK in the VBI). While banks are switched the OS VBI is bypassed
;  (VVBLKI -> XITVBV) and GINTLK is resynced once the cartridge is off.
; ===========================================================================
SETVBV  = $E45C
XITVBV  = $E462
TRIG3   = $D013
GINTLK  = $03FA
PORTB   = $D301
PROG    = $0900
RUN     = $0600             ; the copier runs from RAM

pg      = $F0               ; zero page: storage page (word)
left    = $F2
dstp    = $F3               ; destination page
srcp    = $F4               ; source pointer (word)

        org $A000

cstart  lda #6                      ; immediate VBI -> straight to XITVBV
        ldx #>XITVBV
        ldy #<XITVBV
        jsr SETVBV
        ldx #copier_end-copier-1
cs_l    lda copier,x
        sta RUN,x
        dex
        bpl cs_l
        jmp RUN

; position-independent: runs at RUN ($0600)
copier  sta $D501                   ; bank 1: table of contents at $A000
        lda $A004
        sta pg
        lda $A005
        sta pg+1
        lda $A006
        sta left
        lda #>PROG
        sta dstp
        lda #0
        sta srcp
cp_page lda pg+1                    ; bank = 1 + pg / 32
        sta srcp+1
        lda pg
        lsr srcp+1
        ror @
        lsr srcp+1
        ror @
        lsr srcp+1
        ror @
        lsr srcp+1
        ror @
        lsr srcp+1
        ror @
        tax
        inx
        sta $D500,x
        lda pg                      ; source page = $A0 + pg % 32
        and #31
        ora #$A0
        sta srcp+1
        lda dstp
        sta cp_st+2-copier+RUN      ; patch the store's high byte
        ldy #0
cp_b    lda (srcp),y
cp_st   sta $0000,y
        iny
        bne cp_b
        inc pg
        bne cp_n
        inc pg+1
cp_n    inc dstp
        dec left
        bne cp_page
        lda PORTB                   ; BASIC off, then the cartridge off
        ora #2
        sta PORTB
cp_off  sta $D580
        lda TRIG3                   ; tell the OS the cartridge is gone
        sta GINTLK
        bne cp_off                  ; (still on: again)
        lda #1                      ; A = 1: storage is the cartridge
        jmp PROG
copier_end

cinit   rts

        .if copier_end-copier > 255
        .error 'copier too long'
        .endif

        :($BFFA-*) dta $FF          ; fill the bank
        dta a(cstart)               ; CARTCS
        dta 0                       ; cartridge present
        dta 4                       ; start the cartridge, no disk boot
        dta a(cinit)                ; CARTAD
