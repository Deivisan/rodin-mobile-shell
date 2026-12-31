/* SPDX-License-Identifier: Apache-2.0 */
#include <assert.h>
#include <errno.h>
#include <string.h>
#include <linux/stat.h>
#include <linux/fcntl.h>
static int err,pid=1,forwarded,miss;
static unsigned uid;
static struct statx fake;
static unsigned lastmode;static unsigned long lastdev;
int fake_statx(int dir,const char *path,int flags,unsigned mask,struct statx *out) {
   (void)dir;(void)path;(void)mask;
   assert(flags==AT_SYMLINK_NOFOLLOW);
   if(miss){err=ENOENT;return -1;}
   *out=fake;return 0;
}
int fake_mknodat(int dir,const char *path,unsigned mode,unsigned long dev) {
   (void)dir;(void)path;forwarded++;lastmode=mode;lastdev=dev;err=EPERM;return -1;
}
int *fake_errno(void){return &err;}
int fake_pid(void){return pid;}
unsigned fake_uid(void){return uid;}
int rodin_mknod_test(const char*,unsigned,unsigned long);
#define CHECK(path,mode,dev) rodin_mknod_test(path,mode,dev)
int main(void) {
  fake.stx_mask=STATX_TYPE|STATX_MODE|STATX_UID|STATX_GID|STATX_NLINK;
  fake.stx_mode=0010600;fake.stx_nlink=1;
  assert(CHECK("/dev/kmsg",0020600,0x10b)==0);
  assert(CHECK("/dev/kmsg_debug",0020622,0x10b)==0);
  assert(CHECK("/dev/kmsg",0020600,0x108)==-1 && err==EPERM);
  fake.stx_mode=0020600;fake.stx_rdev_major=1;fake.stx_rdev_minor=11;
  assert(CHECK("/dev/kmsg",0020600,0x10b)==-1 && err==EINVAL);
  fake.stx_mode=0100600;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1);
  fake.stx_mode=0120600;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1);
  fake.stx_mode=0010666;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1);
  fake.stx_mode=0010600;fake.stx_uid=123;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1);
  fake.stx_uid=0;fake.stx_gid=8;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1);
  fake.stx_gid=0;fake.stx_nlink=2;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1);
  fake.stx_nlink=1;miss=1;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1 && err==ENOENT);miss=0;
  fake.stx_mode=0020666;fake.stx_rdev_minor=8;
  assert(CHECK("/dev/random",0020666,0x108)==0);
  assert(CHECK("/dev/urandom",0020666,0x109)==-1);
  fake.stx_rdev_minor=9;assert(CHECK("/dev/urandom",0020666,0x109)==0);
  fake.stx_rdev_major=7;assert(CHECK("/dev/urandom",0020666,0x109)==-1);
  fake.stx_rdev_major=1;fake.stx_mask=STATX_TYPE;assert(CHECK("/dev/urandom",0020666,0x109)==-1);
  assert(CHECK("/tmp/foreign",0020600,0x108)==-1 && forwarded==1 && lastmode==0020600 && lastdev==0x108);
  assert(CHECK("/dev/random",0100600,0x108)==-1 && forwarded==2);
  pid=55;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1 && forwarded==3);
  pid=1;uid=1000;assert(CHECK("/dev/kmsg",0020600,0x10b)==-1 && forwarded==4);
  return 0;
}
