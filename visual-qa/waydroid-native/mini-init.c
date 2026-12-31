#include <fcntl.h>
#include <unistd.h>
#include <string.h>
int main(void) {
    if(getpid()!=1 || getuid()!=0) return 3;
    if(access("/dev/mali0",F_OK)==0 || access("/dev/input",F_OK)==0) return 4;
    int f=open("/proof",O_WRONLY|O_CREAT|O_EXCL,0600);
    const char msg[]="pid1=PASS uid0=native-namespace private-root=PASS\n";
    if(f<0 || write(f,msg,sizeof(msg)-1)!=(ssize_t)sizeof(msg)-1) return 5;
    return close(f)!=0;
}
