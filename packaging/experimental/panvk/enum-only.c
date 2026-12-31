/* SPDX-License-Identifier: MIT */
/* Instance + physical-device properties only. No device, queue, shader, surface or command buffer. */
#define _GNU_SOURCE
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan_core.h>
#include <dlfcn.h>
#include <errno.h>
#include <link.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#include <unistd.h>
#define DENY(nr) BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,nr,0,1),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM)
static int filter(void) {
    struct sock_filter ins[] = {
        BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
        BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,AUDIT_ARCH_AARCH64,1,0),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
        BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
        DENY(__NR_execve),DENY(__NR_execveat),DENY(__NR_socket),DENY(__NR_socketpair),DENY(__NR_connect),
        DENY(__NR_mount),DENY(__NR_umount2),DENY(__NR_ptrace),DENY(__NR_bpf),DENY(__NR_io_uring_setup),
        BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW),
    };
    struct sock_fprog prog = {(unsigned short)(sizeof(ins)/sizeof(ins[0])),ins};
    return prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0) || prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&prog);
}
static int readonly(const char *p) {
    struct statvfs v;
    return !statvfs(p,&v) && (v.f_flag & ST_RDONLY);
}
struct libs { unsigned desired,other; };
static int modules(struct dl_phdr_info *i,size_t size,void *data) {
    (void)size;
    struct libs *a=data;
    if (!strcmp(i->dlpi_name,"/candidate/lib/libvulkan_panfrost.so") ||
        !strcmp(i->dlpi_name,"/candidate/./lib/libvulkan_panfrost.so")) a->desired++;
    else if(strstr(i->dlpi_name,"libvulkan_") || strstr(i->dlpi_name,"powerd")) a->other++;
    return 0;
}
int main(int argc,char **argv) {
    setbuf(stdout,NULL);
    if(geteuid()==0 || !readonly("/sys") || !readonly("/proc") || !readonly("/usr") ||
       !readonly("/candidate") || access("/dev/dri/card0",F_OK)==0 || filter()) {
        puts("sandbox_preflight=FAIL"); return 2;
    }
    puts("sandbox_preflight=PASS");
    if(argc==2 && !strcmp(argv[1],"--sandbox-only")) return 0;
    if(argc!=1) return 3;
    void *lib=dlopen("libvulkan.so.1",RTLD_NOW|RTLD_LOCAL);
    if(!lib) { puts("loader_open=FAIL"); return 4; }
    PFN_vkGetInstanceProcAddr get=(PFN_vkGetInstanceProcAddr)dlsym(lib,"vkGetInstanceProcAddr");
    if(!get) return 5;
    PFN_vkCreateInstance create=(PFN_vkCreateInstance)get(NULL,"vkCreateInstance");
    if(!create) return 6;
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="rodin-enum-only",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VkInstance inst=VK_NULL_HANDLE; VkResult rc=create(&ci,NULL,&inst);
    printf("create_instance=%d\n",rc);
    if(rc!=VK_SUCCESS) return 7;
    struct libs libs={0}; dl_iterate_phdr(modules,&libs);
    printf("candidate_mapped=%u other_icds=%u\n",libs.desired,libs.other);
    if(libs.desired!=1 || libs.other!=0) return 8;
    PFN_vkEnumeratePhysicalDevices enumerate=(PFN_vkEnumeratePhysicalDevices)get(inst,"vkEnumeratePhysicalDevices");
    PFN_vkGetPhysicalDeviceProperties2 props=(PFN_vkGetPhysicalDeviceProperties2)get(inst,"vkGetPhysicalDeviceProperties2");
    PFN_vkDestroyInstance destroy=(PFN_vkDestroyInstance)get(inst,"vkDestroyInstance");
    if(!enumerate || !props || !destroy) return 9;
    VkPhysicalDevice pd[2]; uint32_t num=2;
    rc=enumerate(inst,&num,pd); printf("enumerate_physical=%d count=%u\n",rc,num);
    if(rc!=VK_SUCCESS || num!=1){destroy(inst,NULL);return 10;}
    VkPhysicalDeviceDriverProperties drv={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES};
    VkPhysicalDeviceProperties2 mainp={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,.pNext=&drv};
    props(pd[0],&mainp);
    VkPhysicalDeviceProperties p=mainp.properties;
    printf("device=%s vendor=%04x api=%u.%u.%u driver=%s conformance=%u.%u.%u.%u\n",
            p.deviceName,p.vendorID,VK_API_VERSION_MAJOR(p.apiVersion),VK_API_VERSION_MINOR(p.apiVersion),VK_API_VERSION_PATCH(p.apiVersion),
            drv.driverName,drv.conformanceVersion.major,drv.conformanceVersion.minor,drv.conformanceVersion.subminor,drv.conformanceVersion.patch);
    destroy(inst,NULL);
    if (p.vendorID!=0x13b5 || !strstr(p.deviceName,"G720")) return 11;
    puts("PASS_ENUM_ONLY logical_device=0 submissions=0 surfaces=0 frames=0");
    return 0;
}
