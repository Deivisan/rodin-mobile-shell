// SPDX-License-Identifier: Apache-2.0
// Optional Waydroid first stage; intended only for the mapped-UID Rodin capsule.
#pragma once
#include <cerrno>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
namespace rodin_private_dev {
inline bool appropriate(const struct stat& st, unsigned minor_num, bool log) {
    if (log) {
        // Never accept the kernel ring buffer, an ordinary file or a symlink.
        return S_ISFIFO(st.st_mode) && (st.st_mode & 07777) == 0600 &&
               st.st_uid == 0 && st.st_gid == 0 && st.st_nlink == 1;
    }
    return (minor_num == 8 || minor_num == 9) && S_ISCHR(st.st_mode) &&
           st.st_rdev == makedev(1, minor_num);
}
inline int require(const char* path, unsigned minor_num, bool log) {
    struct stat st {};
    // /dev and the file bindings are provided by the private, trusted launcher.
    if (lstat(path, &st) == -1) return -1;
    if (appropriate(st, minor_num, log)) return 0;
    errno = EINVAL;
    return -1;
}
} // namespace rodin_private_dev
