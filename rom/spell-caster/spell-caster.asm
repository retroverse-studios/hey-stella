; Spell Caster
; A wizard duel for the Atari 2600 that you play by speaking.
;
; The enemy wizard starts a spell and a timer runs down. Say the counter
; before it runs out and the spell bounces back. Get to the end of the timer
; and you take the hit.
;
;   enemy casts    you say
;   ember          frost
;   frost          ember
;   thunder        shield
;   shadow         banish
;
;   mirror   turns back any spell. Two per duel.
;   heal     gives back one heart. One per duel.
;
; Words arrive as voice tokens on the left joystick port. See
; docs/token-spec.md. With no dongle, hold the fire button on the title screen
; to play with a joystick: left and right choose a spell, fire casts it.
;
; Build:  python3 gfx.py
;         dasm spell-caster.asm -f3 -ospell-caster.bin            NTSC, 262 lines
;         dasm spell-caster.asm -f3 -DPAL=1 -ospell-caster-pal.bin  PAL, 312 lines
;
; MIT licence. Part of Hey Stella, https://heystella.retroverse.studio

        processor 6502

; ---- TIA and RIOT registers used here ----
VSYNC   = $00
VBLANK  = $01
WSYNC   = $02
NUSIZ0  = $04
NUSIZ1  = $05
COLUP0  = $06
COLUP1  = $07
COLUPF  = $08
COLUBK  = $09
CTRLPF  = $0A
PF0     = $0D
PF1     = $0E
PF2     = $0F
RESP0   = $10
AUDC0   = $15
AUDC1   = $16
AUDF0   = $17
AUDF1   = $18
AUDV0   = $19
AUDV1   = $1A
GRP0    = $1B
GRP1    = $1C
HMP0    = $20
HMOVE   = $2A
INPT4   = $0C           ; read: bit 7 is 0 while left fire is pressed
SWCHA   = $0280         ; joystick directions, 0 = pressed
SWCHB   = $0282         ; console switches
INTIM   = $0284
TIM64T  = $0296

; ---- Colours and screen height, per TV system ----
        IFCONST PAL
EXTRA_LINES  = 25       ; added above and below the picture: 312 lines in all
COL_EMBER    = $48
COL_FROST    = $BC
COL_THUNDER  = $2E
COL_SHIELD   = $0A
COL_MIRROR   = $9C
COL_SHADOW   = $A8
COL_HEAL     = $58
COL_BANISH   = $8A
COL_PLAYER   = $D8
COL_ENEMY    = $66
COL_OK       = $56
COL_WARN     = $2C
COL_DANGER   = $64
COL_FLASH    = $62
COL_TITLE    = $2C
        ELSE
EXTRA_LINES  = 0
COL_EMBER    = $38
COL_FROST    = $9E
COL_THUNDER  = $1E
COL_SHIELD   = $0A
COL_MIRROR   = $AC
COL_SHADOW   = $66
COL_HEAL     = $C8
COL_BANISH   = $5A
COL_PLAYER   = $88
COL_ENEMY    = $46
COL_OK       = $C6
COL_WARN     = $1C
COL_DANGER   = $44
COL_FLASH    = $42
COL_TITLE    = $1C
        ENDIF
COL_SPENT    = $04      ; a spell you have none left of

; ---- Spells. The number is the voice token minus $10. ----
SP_EMBER   = 0
SP_FROST   = 1
SP_THUNDER = 2
SP_SHIELD  = 3
SP_MIRROR  = 4
SP_SHADOW  = 5
SP_HEAL    = 6
SP_BANISH  = 7
SP_NONE    = 8

TOKEN_YES    = $07
TOKEN_START  = $09
TOKEN_SPELLS = $10

; ---- What the game is doing ----
ST_TITLE    = 0
ST_WINDUP   = 1         ; the enemy is gathering a spell
ST_INCOMING = 2         ; the spell is on its way and the timer is running
ST_REFLECT  = 3         ; you countered it
ST_HIT      = 4         ; it hit you
ST_VICTORY  = 5
ST_DEFEAT   = 6

; ---- Sounds ----
SFX_WINDUP  = 1
SFX_REFLECT = 2
SFX_HIT     = 3
SFX_FIZZLE  = 4
SFX_HEAL    = 5
SFX_VICTORY = 6
SFX_DEFEAT  = 7

TOKEN_TIMEOUT = 12      ; frames to wait for the second half of a token
HOLD_FRAMES   = 20      ; fire held this long on the title means "I have a joystick"
MAX_HP        = 3
START_MIRRORS = 2
START_HEALS   = 1
FULL_TIMER    = 16      ; segments in the timer bar
WRONG_COST    = 4       ; segments lost for a wrong spell
P0_X          = 16      ; your wizard, left
BAND_LINES    = 6       ; TV lines per row of a wizard or a rune
P1_X          = 116     ; the enemy wizard, right

; ---- RAM ----
        seg.u vars
        org $80
frame       ds 1
state       ds 1
stateTimer  ds 1
voiceMode   ds 1        ; 1 = words from the dongle, 0 = joystick
; token reader
token       ds 1        ; last complete token
newToken    ds 1        ; 1 on the frame a token arrives
tokPhase    ds 1        ; 0 = waiting for the high half, 1 = for the low half
tokHi       ds 1
tokTimer    ds 1
prevFire    ds 1
fireHold    ds 1        ; frames fire has been held without a break
; joystick
sel         ds 1        ; which spell the joystick has chosen, 0 to 5
joyPrev     ds 1
joyPrevFire ds 1
; the duel
hp          ds 1
enemyHp     ds 1
mirrors     ds 1
heals       ds 1
level       ds 1        ; wizards beaten this game, capped
wins        ds 1        ; the same, for the bar on the victory screen
roundsWon   ds 1        ; spells countered in this duel
enemySpell  ds 1
timerSeg    ds 1        ; segments left on the timer bar
segCount    ds 1        ; frames left in this segment
tickLen     ds 1        ; frames per segment: smaller is harder
lastCast    ds 1        ; the last spell you cast
castShow    ds 1        ; frames left to show it
rng         ds 1
; sound
sfx         ds 1
sfxTimer    ds 1
tickBlip    ds 1
; drawing, worked out each frame before the picture starts
bgCol       ds 1
eRuneCol    ds 1
pRuneCol    ds 1
eWizCol     ds 1
pWizCol     ds 1
timerCol    ds 1
timerDraw   ds 1
eRunePtr    ds 2
pRunePtr    ds 2
eWizPtr     ds 2
pWizPtr     ds 2
pipsL1      ds 2        ; [0] the hearts row, [1] the charges row
pipsL2      ds 2
pipsR1      ds 2
pipsR2      ds 2
wordA       ds 1        ; first row of the big word on a text screen
wordB       ds 1
wordPrompt  ds 1
wordColA    ds 1
wordColB    ds 1
wordLines   ds 1        ; TV lines per row of the word being drawn
rowCount    ds 1
tmp         ds 1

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

        ; The wizards never move sideways, so place them once.
        lda #P0_X
        ldx #0
        jsr PlaceSprite
        lda #P1_X
        ldx #1
        jsr PlaceSprite
        sta WSYNC
        sta HMOVE
        lda #7                  ; four times normal width
        sta NUSIZ0
        sta NUSIZ1
        lda #SP_NONE
        sta enemySpell
        sta lastCast

; ===========================================================================
; One TV frame
; ===========================================================================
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

        inc frame
        jsr ReadToken
        jsr GameLogic
        jsr Sound
        jsr Prepare

WaitVBlank:
        lda INTIM
        bne WaitVBlank
        sta WSYNC
        sta VBLANK              ; A is 0: picture on

        IF EXTRA_LINES > 0
        ldy #EXTRA_LINES
        jsr BlankLines
        ENDIF

        lda state
        beq TextScreen
        cmp #ST_VICTORY
        bcs TextScreen
        jmp DuelScreen

; ---------------------------------------------------------------------------
; Title, victory and defeat: two big words, both wizards, a bar and a prompt.
; 192 lines.
; ---------------------------------------------------------------------------
TextScreen:
        lda #0
        sta CTRLPF
        sta COLUBK
        ldy #8
        jsr BlankLines

        lda #6
        sta wordLines
        lda wordColA
        sta COLUPF
        ldx wordA
        jsr DrawWord            ; 31 lines
        ldy #5
        jsr BlankLines
        lda wordColB
        sta COLUPF
        ldx wordB
        jsr DrawWord            ; 31 lines
        ldy #9
        jsr BlankLines

        lda pWizCol
        sta COLUP0
        lda eWizCol
        sta COLUP1
        jsr DrawWizards         ; 60 lines
        ldy #8
        jsr BlankLines

        lda #1
        sta CTRLPF              ; mirrored, so the bar grows from the middle
        sta WSYNC
        ldx timerDraw
        lda BarPF1,x
        sta PF1
        lda BarPF2,x
        sta PF2
        lda #COL_TITLE
        sta COLUPF
        ldy #5
        jsr WaitLines
        ldy #6
        jsr BlankLines

        lda #0
        sta CTRLPF
        lda #4
        sta wordLines
        lda #COL_SHIELD
        sta COLUPF
        ldx wordPrompt
        jsr DrawWord            ; 21 lines
        ldy #7
        jsr BlankLines
        jmp Overscan

; ---------------------------------------------------------------------------
; The duel. Hearts, the enemy and its spell, the timer, you and your spell,
; and what you have left. 192 lines.
; ---------------------------------------------------------------------------
DuelScreen:
        lda #%00000010          ; score mode: left half COLUP0, right half COLUP1
        sta CTRLPF
        lda #COL_PLAYER
        sta COLUP0
        lda #COL_ENEMY
        sta COLUP1
        lda bgCol
        sta COLUBK
        ldy #6
        jsr BlankLines
        ldx #0
        ldy #8
        jsr DrawPips            ; hearts, 9 lines
        ldy #7
        jsr BlankLines

        lda #1
        sta CTRLPF              ; mirrored playfield for the runes
        lda eRuneCol
        sta COLUPF
        lda eWizCol
        sta COLUP1
        lda pWizCol
        sta COLUP0
        jsr DrawEnemyBand       ; 60 lines
        ldy #6
        jsr BlankLines

        sta WSYNC
        ldx timerDraw
        lda BarPF1,x
        sta PF1
        lda BarPF2,x
        sta PF2
        lda timerCol
        sta COLUPF
        ldy #5
        jsr WaitLines
        ldy #6
        jsr BlankLines

        lda pRuneCol
        sta COLUPF
        jsr DrawPlayerBand      ; 60 lines
        ldy #10
        jsr BlankLines

        lda #%00000010
        sta CTRLPF
        lda #COL_MIRROR
        sta COLUP0
        lda #COL_HEAL
        sta COLUP1
        ldx #1
        ldy #8
        jsr DrawPips            ; mirrors on the left, heal on the right, 9 lines
        ldy #13
        jsr BlankLines
        ; falls into Overscan

Overscan:
        IF EXTRA_LINES > 0
        ldy #EXTRA_LINES
        jsr BlankLines
        ENDIF
        lda #2
        sta VBLANK
        lda #35
        sta TIM64T              ; runs out in line 30 of overscan
WaitOverscan:
        lda INTIM
        bne WaitOverscan
        sta WSYNC
        jmp Frame

; ===========================================================================
; Drawing routines. Each line starts with a WSYNC, so a routine that loops
; N times draws N lines.
; ===========================================================================

; Y lines of nothing. Also clears the playfield and the sprites.
BlankLines:
        lda #0
BlankLine:
        sta WSYNC
        sta PF0
        sta PF1
        sta PF2
        sta GRP0
        sta GRP1
        dey
        bne BlankLine
        rts

; Y lines, leaving whatever is on screen alone.
WaitLines:
        sta WSYNC
        dey
        bne WaitLines
        rts

Wait12:
        rts                     ; jsr and rts together take 12 cycles

; A row of blocks on each side. X = 0 for hearts, 1 for charges. Y = lines,
; and one cleared line follows. The left and right halves differ, so PF1 and
; PF2 are written twice a line.
DrawPips:
        sta WSYNC
        lda pipsL1,x            ;  4
        sta PF1                 ;  7  left PF1 is drawn from cycle 28
        lda pipsL2,x            ; 11
        sta PF2                 ; 14
        jsr Wait12              ; 26
        jsr Wait12              ; 38
        lda pipsR1,x            ; 42
        sta PF1                 ; 45  after left PF1 ends (39), before right PF1 starts (54)
        lda pipsR2,x            ; 49
        sta PF2                 ; 52  after left PF2 ends (50), before right PF2 starts (65)
        dey
        bne DrawPips
        sta WSYNC               ; one more line, to clear up
        lda #0
        sta PF1
        sta PF2
        rts

; The enemy's rune in the middle and the enemy wizard on the right. 60 lines.
DrawEnemyBand:
        ldy #9
EnemyRow:
        ldx #BAND_LINES
EnemyLine:
        sta WSYNC
        lda (eRunePtr),y
        sta PF2
        lda (eWizPtr),y
        sta GRP1
        dex
        bne EnemyLine
        dey
        bpl EnemyRow
        rts

; Your wizard on the left and your rune in the middle. 60 lines.
DrawPlayerBand:
        ldy #9
PlayerRow:
        ldx #BAND_LINES
PlayerLine:
        sta WSYNC
        lda (pWizPtr),y
        sta GRP0
        lda (pRunePtr),y
        sta PF2
        dex
        bne PlayerLine
        dey
        bpl PlayerRow
        rts

; Both wizards and no rune, for the text screens. 60 lines.
DrawWizards:
        ldy #9
WizardsRow:
        ldx #BAND_LINES
WizardsLine:
        sta WSYNC
        lda (pWizPtr),y
        sta GRP0
        lda (eWizPtr),y
        sta GRP1
        dex
        bne WizardsLine
        dey
        bpl WizardsRow
        rts

; A word, five rows tall. X = its first row in the Word tables. Each row is
; wordLines tall, and one cleared line follows. All 40 columns are free, so six
; registers are written a line.
DrawWord:
        lda #5
        sta rowCount
WordRow:
        ldy wordLines
WordLine:
        sta WSYNC
        lda WordPF0L,x          ;  4
        sta PF0                 ;  7
        lda WordPF1L,x          ; 11
        sta PF1                 ; 14
        lda WordPF2L,x          ; 18
        sta PF2                 ; 21
        nop                     ; 23
        nop                     ; 25
        lda WordPF0R,x          ; 29
        sta PF0                 ; 32  after left PF0 ends (28), before right PF0 starts (49)
        nop                     ; 34
        lda WordPF1R,x          ; 38
        sta PF1                 ; 41  after left PF1 ends (39), before right PF1 starts (54)
        nop                     ; 43
        nop                     ; 45
        lda WordPF2R,x          ; 49
        sta PF2                 ; 52  after left PF2 ends (50), before right PF2 starts (65)
        dey
        bne WordLine
        inx
        dec rowCount
        bne WordRow
        ; One more line to clear the playfield. Leaving this to the caller ran
        ; past the end of the line and drew the right half again on the left.
        sta WSYNC
        lda #0
        sta PF0
        sta PF1
        sta PF2
        rts

; Put a sprite at about column A. X = 0 or 1. Uses one line.
PlaceSprite:
        sta WSYNC
        sec
PlaceLoop:
        sbc #15
        bcs PlaceLoop
        eor #7
        asl
        asl
        asl
        asl
        sta HMP0,x
        sta RESP0,x
        rts

; ===========================================================================
; ReadToken: call once a frame.
;
; A token arrives as two 4-bit halves on the direction lines, high half first.
; Fire going down means "the directions are valid now". When the second half
; lands, the byte is in token and newToken is 1 for this frame.
; ===========================================================================
ReadToken:
        lda #0
        sta newToken
        lda INPT4
        bmi TokenFireUp
        lda prevFire
        bne TokenTimer          ; fire is still down from an earlier frame
        inc prevFire
        lda SWCHA
        eor #$FF                ; make a pressed line read as 1
        and #$F0                ; left port: right, left, down, up in bits 7 to 4
        ldx tokPhase
        bne TokenSecondHalf
        sta tokHi
        lda #TOKEN_TIMEOUT
        sta tokTimer
        inc tokPhase
        rts
TokenSecondHalf:
        lsr
        lsr
        lsr
        lsr
        ora tokHi
        sta token
        inc newToken
        lda #0
        sta tokPhase
        rts
TokenFireUp:
        lda #0
        sta prevFire
TokenTimer:
        lda tokPhase
        beq TokenDone
        dec tokTimer
        bne TokenDone
        lda #0
        sta tokPhase            ; the second half never came: start again
TokenDone:
        rts

; ===========================================================================
; The rules
; ===========================================================================
GameLogic:
        lda SWCHB
        lsr                     ; bit 0 is the Reset switch, 0 when pressed
        bcs NoReset
        ; Back to the title. Done here and not by restarting the program, so
        ; the picture stays steady while the switch is held.
        lda #ST_TITLE
        sta state
        lda #0
        sta sfxTimer
        sta tickBlip
        sta castShow
        sta fireHold
        sta tokPhase
        rts
NoReset:
        ; How long has fire been held? A token only ever holds it for 3 frames.
        lda INPT4
        bmi FireReleased
        inc fireHold
        bne FireCounted
        dec fireHold            ; stay at 255
        bne FireCounted
FireReleased:
        lda #0
        sta fireHold
FireCounted:
        lda castShow
        beq NoCastShown
        dec castShow
NoCastShown:

        lda state
        cmp #ST_WINDUP
        bne NotInWindup
        jmp DoWindup
NotInWindup:
        cmp #ST_INCOMING
        bne NotInIncoming
        jmp DoIncoming
NotInIncoming:
        cmp #ST_REFLECT
        beq DoReflect
        cmp #ST_HIT
        beq DoHit
        cmp #ST_VICTORY
        beq DoVictory
        cmp #ST_DEFEAT
        beq DoDefeat
        ; the title
        jmp CheckStart

DoDefeat:
        lda stateTimer
        beq CheckStartJump      ; give the bad news a moment before taking a restart
        dec stateTimer
        rts
CheckStartJump:
        jmp CheckStart

DoVictory:
        dec stateTimer
        bne LogicDone
        lda level
        cmp #6
        bcs LevelCapped
        inc level
LevelCapped:
        jmp NewDuel

DoReflect:
        dec stateTimer
        bne LogicDone
        lda enemyHp
        bne NextRound
        lda #ST_VICTORY
        sta state
        lda #180
        sta stateTimer
        lda wins
        cmp #FULL_TIMER
        bcs WinsCapped
        inc wins
WinsCapped:
        lda #SFX_VICTORY
        jmp StartSfx

DoHit:
        dec stateTimer
        bne LogicDone
        lda hp
        bne NextRound
        lda #ST_DEFEAT
        sta state
        lda #90
        sta stateTimer
        lda #SFX_DEFEAT
        jmp StartSfx
NextRound:
        jmp StartWindup
LogicDone:
        rts

DoWindup:
        jsr PlayerInput         ; nothing to counter yet, but show what was heard
        dec stateTimer
        bne LogicDone
        ; Pick the spell and set the clock.
        jsr Random
        and #3
        tax
        lda EnemySpells,x
        sta enemySpell
        lda #FULL_TIMER
        sta timerSeg
        lda level
        asl
        clc
        adc roundsWon           ; how hard: two steps a level, one a round
        cmp #8
        bcc NotHardest
        lda #8
NotHardest:
        sta tmp
        lda #14
        sec
        sbc tmp                 ; 14 frames a segment at the start, 6 at the hardest
        sta tickLen
        sta segCount
        lda #ST_INCOMING
        sta state
        rts

DoIncoming:
        jsr PlayerInput
        lda state
        cmp #ST_INCOMING
        bne LogicDone           ; a cast settled it
        dec segCount
        bne LogicDone
        lda tickLen
        sta segCount
        dec timerSeg
        beq TakeHit
        lda timerSeg
        cmp #6
        bcs LogicDone
        lda #3
        sta tickBlip            ; a tick for each of the last few segments
        rts

TakeHit:
        lda #ST_HIT
        sta state
        lda #50
        sta stateTimer
        dec hp
        lda #SFX_HIT
        jmp StartSfx

Countered:
        lda #ST_REFLECT
        sta state
        lda #50
        sta stateTimer
        dec enemyHp
        inc roundsWon
        lda #SFX_REFLECT
        jmp StartSfx

; Wait on the title or the defeat screen for someone to start a game.
; The word "start" or "yes" means a dongle. Holding fire means a joystick.
CheckStart:
        lda newToken
        beq NoStartWord
        lda token
        cmp #TOKEN_START
        beq StartByVoice
        cmp #TOKEN_YES
        beq StartByVoice
NoStartWord:
        lda fireHold
        cmp #HOLD_FRAMES
        bcs StartByJoystick
        rts
StartByJoystick:
        lda #0
        beq StartGame
StartByVoice:
        lda #1
StartGame:
        sta voiceMode
        lda #0
        sta level
        sta wins
        lda frame
        ora #1                  ; never zero, or the generator sticks
        sta rng
        ; falls into NewDuel

NewDuel:
        lda #MAX_HP
        sta hp
        lda #START_MIRRORS
        sta mirrors
        lda #START_HEALS
        sta heals
        lda #0
        sta roundsWon
        sta sel
        sta castShow
        lda #1
        sta joyPrevFire         ; the press that started the game is not a cast
        lda #SP_NONE
        sta lastCast
        lda level
        clc
        adc #3
        cmp #6
        bcc EnemyHpSet
        lda #5
EnemyHpSet:
        sta enemyHp
        ; falls into StartWindup

StartWindup:
        lda #ST_WINDUP
        sta state
        lda #45
        sta stateTimer
        lda #SP_NONE
        sta enemySpell
        lda #SFX_WINDUP
        jmp StartSfx

; Take a spell from the dongle or the joystick and cast it.
PlayerInput:
        lda voiceMode
        beq JoystickInput
        lda newToken
        beq InputDone
        lda token
        sec
        sbc #TOKEN_SPELLS
        cmp #SP_NONE
        bcs InputDone           ; not one of the eight spell words
        jmp Cast

JoystickInput:
        lda SWCHA
        eor #$FF
        and #$C0                ; bit 7 right, bit 6 left
        sta tmp
        eor joyPrev
        and tmp                 ; the ones that were not down last frame
        tay
        lda tmp
        sta joyPrev
        tya
        bpl NotRight
        inc sel
        lda sel
        cmp #6
        bcc NotRight
        lda #0
        sta sel
NotRight:
        tya
        and #$40
        beq NotLeft
        dec sel
        bpl NotLeft
        lda #5
        sta sel
NotLeft:
        lda INPT4
        bmi JoyFireUp
        lda joyPrevFire
        bne InputDone
        inc joyPrevFire
        ldx sel
        lda SelectList,x
        jmp Cast
JoyFireUp:
        lda #0
        sta joyPrevFire
InputDone:
        rts

; Cast spell A.
Cast:
        sta lastCast
        ldx #60
        stx castShow
        ldx state
        cpx #ST_INCOMING
        bne InputDone           ; nothing is coming, so nothing happens

        cmp #SP_HEAL
        bne NotHeal
        lda heals
        beq Fizzle
        lda hp
        cmp #MAX_HP
        bcs Fizzle
        inc hp
        dec heals
        lda #SFX_HEAL
        jmp StartSfx
NotHeal:
        cmp #SP_MIRROR
        bne NotMirror
        lda mirrors
        beq Fizzle
        dec mirrors
        jmp Countered
NotMirror:
        ldx enemySpell
        cmp CounterFor,x
        bne WrongSpell
        jmp Countered
WrongSpell:
        lda timerSeg            ; the wrong spell costs time
        sec
        sbc #WRONG_COST
        bcc OutOfTime
        beq OutOfTime
        sta timerSeg
Fizzle:
        lda #SFX_FIZZLE
        jmp StartSfx
OutOfTime:
        jmp TakeHit

; A different number each call, 1 to 255.
Random:
        lda rng
        lsr
        bcc NoFeedback
        eor #$B4
NoFeedback:
        sta rng
        rts

; ===========================================================================
; Sound. One effect at a time on channel 0, and the timer's tick on channel 1.
; ===========================================================================
StartSfx:
        sta sfx
        tax
        lda SfxLength,x
        sta sfxTimer
        rts

Sound:
        lda sfxTimer
        beq SfxSilent
        dec sfxTimer
        ldx sfx
        lda SfxControl,x
        sta AUDC0
        lda sfxTimer
        lsr
        sta tmp
        lda SfxFalls,x
        bne SfxFalling
        lda SfxPitch,x          ; pitch climbs as the effect runs
        clc
        adc tmp
        jmp SfxSetPitch
SfxFalling:
        lda SfxPitch,x          ; pitch drops as the effect runs
        sec
        sbc tmp
SfxSetPitch:
        sta AUDF0
        lda sfxTimer
        cmp #10
        bcc SfxVolume
        lda #10
SfxVolume:
        sta AUDV0
        jmp TickSound
SfxSilent:
        sta AUDV0               ; A is 0
TickSound:
        lda tickBlip
        beq TickSilent
        dec tickBlip
        lda #4
        sta AUDC1
        lda #9
        sta AUDF1
        lda #6
TickSilent:
        sta AUDV1
        rts

; ===========================================================================
; Prepare: decide what every part of the picture shows this frame.
; ===========================================================================
Prepare:
        lda #0
        sta bgCol
        sta timerDraw

        ; ---- hearts and charges ----
        ldx hp
        lda LeftBlocks,x
        sta pipsL1
        ldx enemyHp
        lda RightBlocksPF1,x
        sta pipsR1
        lda RightBlocksPF2,x
        sta pipsR2
        ldx mirrors
        lda LeftBlocks,x
        sta pipsL1+1
        ldx heals
        lda RightBlocksPF2,x
        sta pipsR2+1
        lda #0
        sta pipsL2
        sta pipsL2+1
        sta pipsR1+1

        ; ---- the wizards: standing, in their own colours ----
        lda #COL_PLAYER
        sta pWizCol
        lda #COL_ENEMY
        sta eWizCol
        ldx #0
        ldy #0                  ; X = your pose, Y = the enemy's. 0 standing, 1 casting.

        lda castShow
        cmp #46
        bcc PlayerStanding
        inx                     ; arms up for a moment after a cast
PlayerStanding:

        ; ---- the enemy's rune ----
        lda #SP_NONE
        sta tmp                 ; which rune the enemy shows
        lda state
        cmp #ST_INCOMING
        bne NotIncoming
        lda enemySpell
        sta tmp
        lda timerSeg
        sta timerDraw
        bne EnemyDecided
NotIncoming:
        cmp #ST_WINDUP
        bne NotWindup
        iny                     ; gathering the spell
        bne EnemyDecided
NotWindup:
        cmp #ST_HIT
        bne NotHit
        lda enemySpell
        sta tmp                 ; the spell that got through stays on screen
        iny
        lda frame               ; you flash
        asl
        asl
        ora #$0A
        sta pWizCol
        lda stateTimer
        cmp #43
        bcc EnemyDecided
        lda #COL_FLASH
        sta bgCol
        bne EnemyDecided
NotHit:
        cmp #ST_REFLECT
        bne NotReflect
        ldx #1                  ; arms up: you did that
        lda frame               ; the enemy flashes
        asl
        asl
        ora #$0A
        sta eWizCol
        bne EnemyDecided
NotReflect:
        cmp #ST_VICTORY
        bne NotVictory
        ldx #1
        lda wins
        sta timerDraw           ; the bar counts the wizards you have beaten
        bne EnemyDecided
NotVictory:
        cmp #ST_DEFEAT
        bne EnemyDecided
        iny                     ; the enemy gloats
        lda wins
        sta timerDraw
EnemyDecided:
        lda WizardLo,x
        sta pWizPtr
        lda WizardHi,x
        sta pWizPtr+1
        lda WizardLo,y
        sta eWizPtr
        lda WizardHi,y
        sta eWizPtr+1

        ldx tmp
        lda RuneLo,x
        sta eRunePtr
        lda RuneHi,x
        sta eRunePtr+1
        lda SpellColour,x
        sta eRuneCol

        ; ---- your rune: what was heard, or what the joystick has chosen ----
        ldx #SP_NONE
        lda voiceMode
        beq ShowChosen
        lda castShow
        beq RuneChosen
        ldx lastCast
        bpl RuneChosen
ShowChosen:
        ldy sel
        ldx SelectList,y
RuneChosen:
        lda RuneLo,x
        sta pRunePtr
        lda RuneHi,x
        sta pRunePtr+1
        lda SpellColour,x
        sta pRuneCol
        cpx #SP_MIRROR
        bne NotSpentMirror
        lda mirrors
        beq RuneSpent
NotSpentMirror:
        cpx #SP_HEAL
        bne RuneColoured
        lda heals
        bne RuneColoured
RuneSpent:
        lda #COL_SPENT
        sta pRuneCol
RuneColoured:

        ; ---- the timer bar turns yellow, then red ----
        lda #COL_OK
        ldx timerSeg
        cpx #9
        bcs TimerColoured
        lda #COL_WARN
        cpx #5
        bcs TimerColoured
        lda #COL_DANGER
TimerColoured:
        sta timerCol

        ; ---- the words on the text screens ----
        lda #WORD_NOTHING
        sta wordB
        sta wordPrompt
        lda #COL_TITLE
        sta wordColA
        lda state
        bne NotTitleWords
        lda #WORD_SPELL
        sta wordA
        lda #WORD_CASTER
        sta wordB
        lda frame               ; the second word shimmers
        lsr
        and #$F0
        ora #$0C
        sta wordColB
        bne ChoosePrompt
NotTitleWords:
        cmp #ST_VICTORY
        bne NotVictoryWords
        lda #WORD_VICTORY
        sta wordA
        rts
NotVictoryWords:
        lda #WORD_DEFEATED
        sta wordA
        lda #COL_DANGER
        sta wordColA
        lda stateTimer
        bne PrepareDone         ; no prompt until a restart is allowed
ChoosePrompt:
        lda #WORD_SAYSTART      ; swap between the two ways to start
        bit frame
        bvc PromptChosen
        lda #WORD_HOLDFIRE
PromptChosen:
        sta wordPrompt
PrepareDone:
        rts

; ===========================================================================
; Tables
; ===========================================================================

; What the enemy can cast, and what beats each. Indexed by spell.
EnemySpells:
        .byte SP_EMBER, SP_FROST, SP_THUNDER, SP_SHADOW
CounterFor:
        .byte SP_FROST          ; ember
        .byte SP_EMBER          ; frost
        .byte SP_SHIELD         ; thunder
        .byte $FF, $FF          ; shield and mirror are never cast at you
        .byte SP_BANISH         ; shadow
        .byte $FF, $FF, $FF

; The order the joystick steps through your spells.
SelectList:
        .byte SP_EMBER, SP_FROST, SP_SHIELD, SP_BANISH, SP_MIRROR, SP_HEAL

SpellColour:
        .byte COL_EMBER, COL_FROST, COL_THUNDER, COL_SHIELD
        .byte COL_MIRROR, COL_SHADOW, COL_HEAL, COL_BANISH, 0

; Blocks two columns wide with a gap. Left ones fill from the left edge,
; right ones from the right edge.
LeftBlocks:
        .byte %00000000, %11000000, %11011000, %11011011
RightBlocksPF1:
        .byte 0, 0, 0, 0, %00000110, %00110110
RightBlocksPF2:
        .byte %00000000, %11000000, %11011000, %11011011, %11011011, %11011011

; A bar that grows from the middle of the screen. Index is its length, 0 to 16.
; The playfield is mirrored, so PF2 bit 7 is the middle and PF1 bit 0 is next out.
BarPF2:
        .byte %00000000, %10000000, %11000000, %11100000, %11110000
        .byte %11111000, %11111100, %11111110, %11111111
        .byte $FF, $FF, $FF, $FF, $FF, $FF, $FF, $FF
BarPF1:
        .byte 0, 0, 0, 0, 0, 0, 0, 0, 0
        .byte %00000001, %00000011, %00000111, %00001111
        .byte %00011111, %00111111, %01111111, %11111111

; Sounds, indexed by SFX number. Length in frames, the TIA voice, the pitch it
; ends on, and whether it falls instead of climbing.
SfxLength:
        .byte 0, 45, 24, 30, 10, 20, 60, 60
SfxControl:
        .byte 0, 12,  4,  8,  6, 12,  4,  6
SfxPitch:
        .byte 0,  8,  4,  8, 24,  6,  1, 31
SfxFalls:
        .byte 0,  0,  0,  0,  0,  0,  0,  1

        include "gfx.asm"

        org $FFFC
        .word Reset
        .word Reset
