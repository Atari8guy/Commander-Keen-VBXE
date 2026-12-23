; ===========================================================================
;  screens.inc - M6b: Story, About ID, High Scores, game over (main program)
;
;  From the reconstructed Keen 2 v1.31 source (GPL v2): KEENSCRN.C
;  ShowStoryText, ShowText, DrawTextWindow, DrawTextLines, ScrollTextWindow,
;  ShowAboutId, DrawAboutId, DrawHighscores, ShowScoreScreen; KEENDEMO.C
;  CheckHighScore; IDLIBC.C Input. The text, the table logic and the high
;  score defaults live in the map bank (hiscore.inc); drawing stays here.
;
;  The high scores are a 128-byte page kept at $0880: on the disk in its own
;  sector after the save slots; for the cartridge in its own flash, as
;  record 10.
; ===========================================================================
HSTAB   = $0880                 ; 'KH', scores 7x4, parts 7, names 7x13
HS_SC   = HSTAB+2
HS_PT   = HSTAB+30
HS_NM   = HSTAB+37
HS_SLOT = 10                    ; slot_io: the page after the 9 save slots

hsok    dta 0                   ; the table has been read (or set up)
hsdisk  dta 0                   ; the disk may be written
hsshow  dta 0                   ; game over: show the table at the title
inb1    dta 0                   ; far_call1 is running map bank code (wblit: MEMAC off)

; ---- entries: set the title map's view here, then draw from the map bank -------
show_story
        lda #42
        ldy #$20
        jsr title_view
        ldx #<b_story
        ldy #>b_story
        jmp far_call1

show_about
        lda #63
        ldy #$1C
        jsr title_view
        ldx #<b_about
        ldy #>b_about
        jsr far_call1
        lda #0
        jmp wwait

show_scores
        jsr draw_scores
        lda #0
        jmp wwait

draw_scores
        lda #84
        ldy #$20
        jsr title_view
        ldx #<b_scores
        ldy #>b_scores
        jmp far_call1

check_high
        lda #S_GAMEOVER
        jsr play_snd
        jsr snd_svc                 ; (b_check runs in the map bank)
        ldx #<b_check
        ldy #>b_check
        jmp far_call1

; ---- the ending (DoFinale): the script runs in bank 1 (fin.inc) ----------------
fin_boomst                          ; X = 1: TheEarthExplodes
        ldx #1
        dta $2C                     ; (bit abs: skips the ldx #0)
fin_start
        ldx #0                      ; X = 0: DoFinale
        stx finsel
        lda #1                      ; (never dark)
        sta lightson
        ldx #<fin_init
        ldy #>fin_init
        jsr far_call1
        lda #3
        sta mapmode
        rts

finsel  dta 0

; what the script asked for: 1 the world map, 2 space, 3 the picture, 4 the end
fin_req lda freq
        beq sfr_x
        ldx #0
        stx freq
        cmp #3
        beq sfr_pic
        bcs sfr_end
        ldx #0                      ; world map (TOC +132) or space (TOC +150)
        lsr @
        bcs sfr_ld
        ldx #150-132
sfr_ld   lda #17
        sta level
        lda #1
        sta vbilock
        lda toc+132,x
        sta spg
        lda toc+133,x
        sta spg+1
        lda toc+134,x
        jmp lm_go
sfr_pic  lda #1                      ; FINALE.CK2: the top half, then the bottom
        jsr load_pics
        jsr wopen
        lda #PN_FINALE1
        ldx #4
        ldy #0
        jsr wpic
        lda #2
        jsr load_pics
        lda #PN_FINALE2
        ldx #4
        ldy #100
        jmp wpic
sfr_end  jmp game_end
sfr_x    rts
