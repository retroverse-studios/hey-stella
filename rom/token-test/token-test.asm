; Hey Stella token test
;
; Shows the last voice token received on the left joystick port, as two hex
; digits on the left of the screen. The two digits on the right count how many
; tokens have arrived. The protocol is in docs/token-spec.md.
;
; The background turns red between the two halves of a token.
;
; Left difficulty switch: B times out a half-received token after 12 frames,
; which is what a dongle needs. A never times out, so you can enter a token by
; hand on a keyboard or joystick.
;
; Build:  dasm token-test.asm -f3 -otoken-test.bin            NTSC, 262 lines
;         dasm token-test.asm -f3 -DPAL=1 -otoken-test-pal.bin  PAL, 312 lines
;
; MIT licence. Copy ReadToken into your own game.

        processor 6502

; ---- TIA and RIOT registers used here ----
VSYNC   = $00
VBLANK  = $01
WSYNC   = $02
COLUP0  = $06
COLUP1  = $07
COLUBK  = $09
CTRLPF  = $0A
PF1     = $0E
PF2     = $0F
INPT4   = $0C           ; read: bit 7 is 0 while left fire is pressed
SWCHA   = $0280         ; joystick directions, 0 = pressed
SWCHB   = $0282         ; console switches
INTIM   = $0284
TIM64T  = $0296

TIMEOUT      = 12       ; frames to wait for the second half of a token
ROW_LINES    = 8        ; TV lines per row of a digit

; The digits take 41 lines. TOP and BOTTOM pad that out to a full picture.
        IFCONST PAL
TOP_LINES    = 95       ; 95 + 41 + 106 = 242 visible lines, 312 in all
BOTTOM_LINES = 106
TOKEN_COLOUR = $2E      ; yellow
COUNT_COLOUR = $BC      ; blue
HALF_COLOUR  = $62      ; red
        ELSE
TOP_LINES    = 70       ; 70 + 41 + 81 = 192 visible lines, 262 in all
BOTTOM_LINES = 81
TOKEN_COLOUR = $1E
COUNT_COLOUR = $9C
HALF_COLOUR  = $42
        ENDIF

; ---- RAM ----
        seg.u vars
        org $80
token     ds 1          ; last complete token
count     ds 1          ; tokens received
phase     ds 1          ; 0 = waiting for the high half, 1 = waiting for the low half
hi        ds 1          ; high half, already shifted into bits 7 to 4
timer     ds 1          ; frames left before a half token is thrown away
prevfire  ds 1          ; 1 if fire was already down last frame
tmp       ds 1
buf       ds 20         ; four digits, five rows each, ready for the kernel
bufL1 = buf             ; token high digit, for PF1 on the left
bufL2 = buf+5           ; token low digit, for PF2 on the left
bufR1 = buf+10          ; count high digit, for PF1 on the right
bufR2 = buf+15          ; count low digit, for PF2 on the right

; ---- ROM ----
        seg code
        org $F000

Reset:
        sei
        cld
        lda #0
        tax
ClearAll:
        sta 0,x                 ; clears the TIA registers and all RAM
        inx
        bne ClearAll
        dex
        txs                     ; stack at $FF

        lda #%00000010          ; score mode: left half uses COLUP0, right half COLUP1
        sta CTRLPF
        lda #TOKEN_COLOUR
        sta COLUP0
        lda #COUNT_COLOUR
        sta COLUP1

Frame:
        lda #2
        sta VBLANK              ; picture off. Bit 6 stays 0 so fire is not latched.
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #0
        sta VSYNC
        lda #44
        sta TIM64T              ; runs out in line 37 of vertical blank

        jsr ReadToken
        jsr FillBuffers
        ldx phase
        lda Background,x
        sta COLUBK

WaitVBlank:
        lda INTIM
        bne WaitVBlank
        sta WSYNC
        sta VBLANK              ; A is 0: picture on

        ldy #TOP_LINES
Top:
        sta WSYNC
        dey
        bne Top

        ldx #0                  ; row of the digits, 0 to 4
Row:
        ldy #ROW_LINES
Line:
        sta WSYNC
        lda bufL1,x             ;  4
        sta PF1                 ;  7  left PF1 is drawn from cycle 28
        lda bufL2,x             ; 11
        sta PF2                 ; 14
        jsr Wait12              ; 26
        jsr Wait12              ; 38
        lda bufR1,x             ; 42
        sta PF1                 ; 45  after left PF1 ends (39), before right PF1 starts (54)
        lda bufR2,x             ; 49
        sta PF2                 ; 52  after left PF2 ends (50), before right PF2 starts (65)
        dey
        bne Line
        inx
        cpx #5
        bne Row

        sta WSYNC
        lda #0
        sta PF1
        sta PF2

        ldy #BOTTOM_LINES
Bottom:
        sta WSYNC
        dey
        bne Bottom

        lda #2
        sta VBLANK              ; picture off for overscan
        lda #36
        sta TIM64T              ; runs out in line 30 of overscan
WaitOverscan:
        lda INTIM
        bne WaitOverscan
        sta WSYNC
        jmp Frame

Wait12:
        rts                     ; jsr and rts together take 12 cycles

; ---------------------------------------------------------------------------
; ReadToken: call once a frame.
;
; A token arrives as two 4-bit halves on the direction lines, high half first.
; Fire going down means "the directions are valid now". When the second half
; lands, the byte is in token and count goes up by one.
; ---------------------------------------------------------------------------
ReadToken:
        lda SWCHB
        lsr                     ; bit 0 is the Reset switch, 0 when pressed
        bcs NoReset
        lda #0
        sta token
        sta count
        sta phase
NoReset:
        lda INPT4
        bmi FireUp
        lda prevfire
        bne RunTimer            ; fire is still down from an earlier frame
        inc prevfire
        lda SWCHA
        eor #$FF                ; make a pressed line read as 1
        and #$F0                ; left port: right, left, down, up in bits 7 to 4
        ldx phase
        bne SecondHalf
        sta hi
        lda #TIMEOUT
        sta timer
        inc phase
        rts
SecondHalf:
        lsr
        lsr
        lsr
        lsr
        ora hi
        sta token
        inc count
        lda #0
        sta phase
        rts
FireUp:
        lda #0
        sta prevfire
RunTimer:
        lda phase
        beq TokenDone
        bit SWCHB               ; bit 6 is the left difficulty switch: 1 = A
        bvs TokenDone           ; A: no timeout, for entering tokens by hand
        dec timer
        bne TokenDone
        lda #0
        sta phase               ; the second half never came: start again
TokenDone:
        rts

; ---------------------------------------------------------------------------
; FillBuffers: look up the picture of each hex digit for the kernel.
; ---------------------------------------------------------------------------
FillBuffers:
        lda token
        lsr
        lsr
        lsr
        lsr
        ldx #0
        jsr CopyPF1
        lda token
        and #$0F
        ldx #5
        jsr CopyPF2
        lda count
        lsr
        lsr
        lsr
        lsr
        ldx #10
        jsr CopyPF1
        lda count
        and #$0F
        ldx #15
        ; falls through into CopyPF2

; A = digit 0 to 15, X = where in buf to put its five rows.
CopyPF2:
        jsr TimesFive
CopyPF2Row:
        lda FontPF2,y
        sta buf,x
        iny
        inx
        dec tmp
        bne CopyPF2Row
        rts

CopyPF1:
        jsr TimesFive
CopyPF1Row:
        lda FontPF1,y
        sta buf,x
        iny
        inx
        dec tmp
        bne CopyPF1Row
        rts

; Y = A times 5, and tmp = 5 as the row counter.
TimesFive:
        sta tmp
        asl
        asl
        clc
        adc tmp
        tay
        lda #5
        sta tmp
        rts

Background:
        .byte $00, HALF_COLOUR  ; black when idle, red while half a token is held

; Each digit is 3 wide and 5 tall.
FontPF1:
        .byte %00001110,%00001010,%00001010,%00001010,%00001110   ; 0
        .byte %00000100,%00001100,%00000100,%00000100,%00001110   ; 1
        .byte %00001110,%00000010,%00001110,%00001000,%00001110   ; 2
        .byte %00001110,%00000010,%00001110,%00000010,%00001110   ; 3
        .byte %00001010,%00001010,%00001110,%00000010,%00000010   ; 4
        .byte %00001110,%00001000,%00001110,%00000010,%00001110   ; 5
        .byte %00001110,%00001000,%00001110,%00001010,%00001110   ; 6
        .byte %00001110,%00000010,%00000010,%00000010,%00000010   ; 7
        .byte %00001110,%00001010,%00001110,%00001010,%00001110   ; 8
        .byte %00001110,%00001010,%00001110,%00000010,%00001110   ; 9
        .byte %00001110,%00001010,%00001110,%00001010,%00001010   ; A
        .byte %00001100,%00001010,%00001100,%00001010,%00001100   ; B
        .byte %00001110,%00001000,%00001000,%00001000,%00001110   ; C
        .byte %00001100,%00001010,%00001010,%00001010,%00001100   ; D
        .byte %00001110,%00001000,%00001110,%00001000,%00001110   ; E
        .byte %00001110,%00001000,%00001110,%00001000,%00001000   ; F

FontPF2:
        .byte %00000111,%00000101,%00000101,%00000101,%00000111   ; 0
        .byte %00000010,%00000011,%00000010,%00000010,%00000111   ; 1
        .byte %00000111,%00000100,%00000111,%00000001,%00000111   ; 2
        .byte %00000111,%00000100,%00000111,%00000100,%00000111   ; 3
        .byte %00000101,%00000101,%00000111,%00000100,%00000100   ; 4
        .byte %00000111,%00000001,%00000111,%00000100,%00000111   ; 5
        .byte %00000111,%00000001,%00000111,%00000101,%00000111   ; 6
        .byte %00000111,%00000100,%00000100,%00000100,%00000100   ; 7
        .byte %00000111,%00000101,%00000111,%00000101,%00000111   ; 8
        .byte %00000111,%00000101,%00000111,%00000100,%00000111   ; 9
        .byte %00000111,%00000101,%00000111,%00000101,%00000101   ; A
        .byte %00000011,%00000101,%00000011,%00000101,%00000011   ; B
        .byte %00000111,%00000001,%00000001,%00000001,%00000111   ; C
        .byte %00000011,%00000101,%00000101,%00000101,%00000011   ; D
        .byte %00000111,%00000001,%00000111,%00000001,%00000111   ; E
        .byte %00000111,%00000001,%00000111,%00000001,%00000001   ; F

        org $FFFC
        .word Reset
        .word Reset
