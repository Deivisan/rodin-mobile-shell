#include <initializer_list>
#include "rodin_private_dev.h"
#include <cassert>
int main() {
  using namespace rodin_private_dev;
  struct stat st{}; st.st_mode = S_IFIFO | 0600; st.st_nlink = 1;
  assert(appropriate(st, 11, true));
  st.st_uid = 1; assert(!appropriate(st, 11, true)); st.st_uid = 0;
  st.st_mode |= 0002; assert(!appropriate(st, 11, true)); st.st_mode = S_IFIFO | 0600;
  st.st_nlink = 2; assert(!appropriate(st, 11, true)); st.st_nlink = 1;
  for (mode_t type : {S_IFREG, S_IFCHR, S_IFLNK}) {
    st.st_mode = type|0600; st.st_rdev = makedev(1, 11); assert(!appropriate(st, 11, true));
  }
  st.st_mode = S_IFCHR|0666; st.st_rdev=makedev(1,8);
  assert(appropriate(st,8,false)); assert(!appropriate(st,9,false)); assert(!appropriate(st,11,false));
  st.st_rdev=makedev(1,9); assert(appropriate(st,9,false));
  st.st_rdev=makedev(2,9); assert(!appropriate(st,9,false));
  assert(require("/dev/zero",8,false)==-1);
  assert(require("/dev/random",8,false)==0);
  assert(require("/dev/urandom",9,false)==0);
  assert(require("/dev/null",11,true)==-1);
  return 0;
}
