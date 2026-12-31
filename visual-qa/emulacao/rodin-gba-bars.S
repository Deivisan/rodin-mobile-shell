/* SPDX-License-Identifier: MIT */
/* Original ROM canary. No assets, BIOS code, logo or reused game content. */
.syntax unified
.cpu arm7tdmi
.arm
.section .text
.global _start
_start:
    b boot
    .space 0xbc
boot:
    ldr r0, =0x04000000
    ldr r1, =0x0403
    strh r1, [r0]
    ldr r0, =0x06000000
    ldr r2, =12800
    ldr r3, =0x001f
red:
    strh r3, [r0], #2
    subs r2, r2, #1
    bne red
    ldr r2, =12800
    ldr r3, =0x03e0
green:
    strh r3, [r0], #2
    subs r2, r2, #1
    bne green
    ldr r2, =12800
    ldr r3, =0x7c00
blue:
    strh r3, [r0], #2
    subs r2, r2, #1
    bne blue
idle:
    b idle
.ltorg
