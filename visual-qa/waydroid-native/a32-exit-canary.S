/* SPDX-License-Identifier: 0BSD */
/* A32 EL0 proof: no files or memory accesses, just EABI exit(73). */
.syntax unified
.arm
.global _start
.type _start,%function
_start:
    mov r0,#73
    mov r7,#1
    svc #0
