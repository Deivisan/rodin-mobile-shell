/* SPDX-License-Identifier: Apache-2.0
 * Narrow, opt-in first-stage compatibility adapter for the ORIGINAL Waydroid
 * A13 init. Not a privilege escalation shim; no other filesystem changes.
 * Uses Linux statx UAPI and known Bionic libc ABI (verified against the image).
 */
#define _GNU_SOURCE
#include <linux/stat.h>
#include <linux/fcntl.h>
#include <linux/types.h>
#define M_IFMT 0170000U
#define M_IFIFO 0010000U
#define M_IFCHR 0020000U
#define EINVAL_ 22
#define EPERM_ 1
extern int statx(int,const char*,int,unsigned,struct statx*);
extern int mknodat(int,const char*,unsigned, unsigned long);
extern int *__errno(void);
extern int getpid(void);
extern unsigned getuid(void);
static int eq(const char *a,const char *b) {
    if (!a || !b) return 0;
    while (*a && *a == *b) { ++a; ++b; }
    return *a == *b;
}
static int verify(const char* path, unsigned minor_num, int is_log) {
    struct statx st;
    const unsigned mask=STATX_TYPE|STATX_MODE|STATX_UID|STATX_GID|STATX_NLINK;
    if (statx(AT_FDCWD,path,AT_SYMLINK_NOFOLLOW,mask,&st) != 0) return -1;
    if ((st.stx_mask&mask)!=mask) goto reject;
    if (is_log) {
        if ((st.stx_mode&(M_IFMT|07777))!=(M_IFIFO|0600) ||
            st.stx_uid || st.stx_gid || st.stx_nlink!=1) goto reject;
    } else if ((st.stx_mode&M_IFMT)!=M_IFCHR ||
               st.stx_rdev_major!=1 || st.stx_rdev_minor!=minor_num)
        goto reject;
    return 0;
reject:
    *__errno()=EINVAL_; return -1;
}
/* Installed via LD_PRELOAD only for Android's private /init, not host or
 * second stage; original first-stage init clears its environment before exec.
 * All other mknod calls are forwarded normally and fail if kernel denies.
 */
__attribute__((visibility("default")))
int mknod(const char *path,unsigned mode,unsigned long dev){
    if(getpid()!=1 || getuid()!=0) return mknodat(AT_FDCWD,path,mode,dev);
    if((mode&M_IFMT)!=M_IFCHR) return mknodat(AT_FDCWD,path,mode,dev);
    if(eq(path,"/dev/kmsg") || eq(path,"/dev/kmsg_debug")){
        if(dev!=0x10bUL){*__errno()=EPERM_;return -1;}
        return verify(path,11,1);
    }
    if(eq(path,"/dev/random")){
        if(dev!=0x108UL){*__errno()=EPERM_;return -1;}
        return verify(path,8,0);
    }
    if(eq(path,"/dev/urandom")){
        if(dev!=0x109UL){*__errno()=EPERM_;return -1;}
        return verify(path,9,0);
    }
    return mknodat(AT_FDCWD,path,mode,dev);
}
