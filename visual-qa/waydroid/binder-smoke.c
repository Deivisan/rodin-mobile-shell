#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/android/binder.h>
#include <linux/android/binderfs.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

/* Functional UAPI probe, run only in the throwaway ARM64 guest. */
static int probe_node(int control, const char *role)
{
    char path[128];
    struct binderfs_device node = {0};
    struct binder_version version = {0};
    snprintf(node.name, sizeof(node.name), "%s", role);
    if (ioctl(control, BINDER_CTL_ADD, &node) < 0) {
        perror("BINDER_CTL_ADD");
        return -1;
    }
    snprintf(path, sizeof(path), "/binder/%s", role);
    int fd = open(path, O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        perror("open binder node");
        return -1;
    }
    int rc = ioctl(fd, BINDER_VERSION, &version);
    close(fd);
    if (rc < 0 || version.protocol_version != BINDER_CURRENT_PROTOCOL_VERSION) {
        fprintf(stderr, "%s: rc=%d protocol=%d expected=%d\n", role, rc,
                version.protocol_version, BINDER_CURRENT_PROTOCOL_VERSION);
        return -1;
    }
    printf("waydroid-guest %s PASS protocol=%d\n", role, version.protocol_version);
    return 0;
}

int main(void)
{
    int control = open("/binder/binder-control", O_RDONLY | O_CLOEXEC);
    if (control < 0) {
        perror("binder-control");
        return 1;
    }
    const char *roles[] = {"binder", "hwbinder", "vndbinder"};
    for (unsigned i = 0; i < sizeof(roles) / sizeof(*roles); ++i)
        if (probe_node(control, roles[i]) < 0) {
            close(control);
            return 1;
        }
    close(control);

    int fd = memfd_create("waydroid-guest-smoke", MFD_CLOEXEC | MFD_ALLOW_SEALING);
    if (fd < 0) {
        perror("memfd_create");
        return 1;
    }
    const char message[] = "android-shared-memory";
    int rc = 1;
    if (write(fd, message, sizeof(message)) != (ssize_t)sizeof(message) ||
        fcntl(fd, F_ADD_SEALS, F_SEAL_GROW | F_SEAL_SHRINK | F_SEAL_WRITE) < 0)
        perror("memfd write/seal");
    else {
        void *map = mmap(NULL, sizeof(message), PROT_READ, MAP_SHARED, fd, 0);
        if (map == MAP_FAILED)
            perror("memfd mmap");
        else {
            rc = memcmp(map, message, sizeof(message)) != 0;
            munmap(map, sizeof(message));
        }
    }
    close(fd);
    if (!rc)
        puts("waydroid-guest memfd PASS write+seal+mmap");
    return rc;
}
