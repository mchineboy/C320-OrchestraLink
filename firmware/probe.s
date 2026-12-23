; SPDX-License-Identifier: GPL-3.0-only
; NTSC C64. SYS 4096. Reset to exit. PB is always outbound.
; RASTER is a VICE framing test. Default waits for active-low FLAG2.
.setcpu "6502"
.segment "HEADER"
.word $1000
.segment "CODE"
    sei
    cld
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda #0
    sta $dd0e             ; stop timers, disable timer overrides on PB6/7
    sta $dd0f
    sta packet+2
    sta packet+3
    sta $d015
    sta $d020
    sta $d021
    ldx #24
clear_sid:
    sta $d400,x
    dex
    bpl clear_sid
    lda #$07              ; VIC bank 0, PA2 idle high
    sta $dd00
    sta $dd02
    lda #$ff
    sta $dd03
    lda #$0f
    sta $d418
    lda #$32              ; approximately 440 Hz on NTSC
    sta $d400
    lda #$1c
    sta $d401
    lda #$00
    sta $d405
    lda #$91
    sta $d406
    ldx #0
screen:
    lda #32
    .repeat 4, i
    sta $0400+256*i,x
    .endrepeat
    lda #3
    .repeat 4, i
    sta $d800+256*i,x
    .endrepeat
    inx
    bne screen
    ldx #31
bar:
    lda #$40
    sta $0400+40*3+4,x
    sta $0400+40*21+4,x
    lda #14
    sta $d800+40*3+4,x
    sta $d800+40*21+4,x
    dex
    bpl bar
    ldx #title_end-title-1
copy:
    lda title,x
    sta $0400+40*2+7,x
    dex
    bpl copy
    ldx #caption_end-caption-1
label:
    lda caption,x
    sta $0400+40*16+7,x
    dex
    bpl label
    lda $dd0d             ; discard stale CIA flags
.ifdef RASTER
next:
    bit $d011
    bpl next
:   bit $d011
    bmi :-
.else
    ; Wait indefinitely and silently for the first edge.
:   lda $dd0d
    and #$10
    beq :-
    jmp accepted
next:
    ; Reject a second edge before ~14 ms. Expire at ~20 ms.
    ; One ICR reader, timer expiration takes precedence over FLAG.
    lda $dd0d
    lsr
    bcc :+
    jmp fault
:
    and #$08
    beq next
    lda $dd05
    cmp #24
    bcc :+
    jmp fault
:
accepted:
    lda #$00
    sta $dd04
    lda #$50
    sta $dd05
    lda #$19              ; force load, one shot, start
    sta $dd0e
.endif
    lda packet+2
    and #$08
    lsr
    lsr
    lsr
    ora #$10              ; alternating eight ticks off / eight on
    sta $d404
    ldx #0
send:
    lda packet,x
    sta $dd01
    lda #3
    sta $dd00
    lda #7
    sta $dd00
    inx
    cpx #64
    bne send
    lda packet+2
    and #$0f
    sta $d020
    tax
    lda #$a0
    sta $0400+40*19+12,x
    inx
    txa
    and #15
    tax
    lda #32
    sta $0400+40*19+12,x
    ; Paint the actual transmitted buffer as eight rows of eight hex bytes.
    ldx #0
    ldy #0
draw:
    lda packet,x
    lsr
    lsr
    lsr
    lsr
    jsr digit
    lda packet,x
    and #15
    jsr digit
    iny
    inx
    txa
    and #7
    bne draw
    tya
    clc
    adc #16
    tay
    cpx #32
    bne :+
    ldy #0
:   cpx #64
    bne draw
    inc packet+2
    bne :+
    inc packet+3
:   jmp next
fault:
    lda #0
    sta $d418
    sta $d404
    sta $dd03
    lda #2
    sta $d020
:   jmp :-
digit:
    stx saved
    tax
    lda hex,x
    ldx saved
    cpx #32
    bcs bottom
    sta $0400+40*6+8,y
    iny
    rts
bottom:
    sta $0400+40*10+8,y
    iny
    rts
saved: .byte 0
hex: .byte "0123456789",1,2,3,4,5,6
caption:
    .byte 3,9,1,50,32,32,47,32,32,54,52,32,2,25,20,5,19,32,32,47,32,32,20,24
caption_end:
title:
    .byte 3,51,50,48,32,15,18,3,8,5,19,20,18,1,12,9,14,11,32,32
.ifdef RASTER
    .byte 22,9,3,5
.else
    .byte 6,12,1,7
.endif
    .byte 32,48+DESK
title_end:
packet:
    .byte $bc, DESK
    .word 0
    .repeat 59, i
    .byte (i * 73 + DESK) & 255
    .endrepeat
    .byte $a5             ; prove byte 63 survives the capture path
.assert * - packet = 64, error, "probe length"
